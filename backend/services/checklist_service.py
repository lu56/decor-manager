"""
services/checklist_service.py - 验收检查 + Round管理 + Issue联动
职责：检查项查询、提交判定（pass/fail联动Task+自动创建Issue）
所属层：服务层
依据：02_API接口设计.md 第四章
"""

import json
import uuid
from datetime import date, datetime

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

_S = settings.DB_TEMPLATE_SCHEMA
_P = settings.DB_PROJECT_SCHEMA


class ChecklistError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ================================================================== #
#  查询检查项列表
# ================================================================== #

async def get_checklist_items(task_instance_id: str) -> dict:
    """查询任务的检查项列表（含最新轮次结果 + next_check_round）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        # 检查任务存在
        t = await conn.fetchrow(f"""
            SELECT id, template_id, status, checklist_template_ids
            FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise ChecklistError(ErrorCode.RECORD_NOT_FOUND,
                                 f"任务不存在: {task_instance_id}")

        # 获取检查项模板
        templates = await conn.fetch(f"""
            SELECT ct.id, ct.check_name, ct.check_method,
                   ct.acceptance_standard, ct.common_problems,
                   ct.rectification_method, ct.knowledge_id
            FROM {_S}.checklist_templates ct
            WHERE ct.task_template_id = $1
            ORDER BY ct.id
        """, t["template_id"])

        # 最大轮次
        max_round = await conn.fetchval(f"""
            SELECT COALESCE(MAX(check_round), 0)
            FROM {_P}.checklist_results
            WHERE task_instance_id = $1
        """, uuid.UUID(task_instance_id))

        # 最新轮次结果
        latest_results = {}
        if max_round > 0:
            rows = await conn.fetch(f"""
                SELECT cr.checklist_template_id, cr.result, cr.remark,
                       cr.checked_by, cr.checked_at
                FROM {_P}.checklist_results cr
                WHERE cr.task_instance_id = $1 AND cr.check_round = $2
            """, uuid.UUID(task_instance_id), max_round)

            for r in rows:
                latest_results[r["checklist_template_id"]] = {
                    "result": r["result"],
                    "remark": r["remark"],
                    "checked_by": r["checked_by"],
                    "checked_at": r["checked_at"].isoformat() if r["checked_at"] else None,
                }

        items = []
        for tp in templates:
            tpl_id = tp["id"]
            latest = latest_results.get(tpl_id)
            items.append({
                "checklist_template_id": tpl_id,
                "check_name": tp["check_name"],
                "check_method": tp["check_method"],
                "acceptance_standard": tp["acceptance_standard"],
                "common_problems": tp["common_problems"],
                "rectification_method": tp["rectification_method"],
                "knowledge_id": tp["knowledge_id"],
                "latest_result": latest,
            })

        # D13(新): 对有 knowledge_id 的检查项附加 risk 字段
        from services.knowledge_service import get_knowledge_detail
        for item in items:
            kn_id = item.get("knowledge_id")
            if kn_id:
                kn = get_knowledge_detail(kn_id)
                if kn:
                    item["risk"] = kn.get("risk", "")
                else:
                    item["risk"] = ""
            else:
                item["risk"] = ""

    return {
        "task_instance_id": task_instance_id,
        "task_status": t["status"],
        "check_round": max_round,
        "next_check_round": max_round + 1,
        "items": items,
        "total": len(items),
    }


# ================================================================== #
#  查询检查历史
# ================================================================== #

async def get_checklist_history(task_instance_id: str,
                                 checklist_template_id: str | None = None) -> list:
    """查询检查历史（按轮次分组）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        if checklist_template_id:
            rows = await conn.fetch(f"""
                SELECT cr.id, cr.checklist_template_id, cr.check_round,
                       cr.result, cr.remark, cr.photo_refs,
                       cr.checked_by, cr.checked_at,
                       ct.check_name
                FROM {_P}.checklist_results cr
                LEFT JOIN {_S}.checklist_templates ct ON ct.id = cr.checklist_template_id
                WHERE cr.task_instance_id = $1
                  AND cr.checklist_template_id = $2
                ORDER BY cr.check_round, cr.checklist_template_id
            """, uuid.UUID(task_instance_id), checklist_template_id)
        else:
            rows = await conn.fetch(f"""
                SELECT cr.id, cr.checklist_template_id, cr.check_round,
                       cr.result, cr.remark, cr.photo_refs,
                       cr.checked_by, cr.checked_at,
                       ct.check_name
                FROM {_P}.checklist_results cr
                LEFT JOIN {_S}.checklist_templates ct ON ct.id = cr.checklist_template_id
                WHERE cr.task_instance_id = $1
                ORDER BY cr.check_round, cr.checklist_template_id
            """, uuid.UUID(task_instance_id))

    return [
        {
            "id": str(r["id"]),
            "checklist_template_id": r["checklist_template_id"],
            "check_name": r["check_name"],
            "check_round": r["check_round"],
            "result": r["result"],
            "remark": r["remark"],
            "photo_refs": r["photo_refs"],
            "checked_by": r["checked_by"],
            "checked_at": r["checked_at"].isoformat() if r["checked_at"] else None,
        }
        for r in rows
    ]


# ================================================================== #
#  提交验收检查 — 核心业务逻辑（5步骤）
# ================================================================== #

async def submit_checklists(task_instance_id: str, req: dict) -> dict:
    """
    提交验收检查（5步骤单事务）：
    1. 查询 max(check_round) → 新轮次
    2. 批量 INSERT checklist_results
    3. 自动判定 pass/fail
    4. 联动任务状态
    5. fail 自动创建 Issue
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        # --- 前置检查 ---
        t = await conn.fetchrow(f"""
            SELECT id, project_id, stage_instance_id, template_id, name,
                   status, risk_level, checklist_template_ids
            FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise ChecklistError(ErrorCode.RECORD_NOT_FOUND,
                                 f"任务不存在: {task_instance_id}")

        if t["status"] != "pending_inspection":
            raise ChecklistError(ErrorCode.STATUS_TRANSITION_INVALID,
                                 f"任务状态非法（当前={t['status']}，仅 pending_inspection 可提交验收）")

        checked_by = req.get("checked_by", "")
        results = req.get("results", [])

        if not checked_by:
            raise ChecklistError(ErrorCode.PARAM_MISSING, "检查人不能为空")

        # --- 步骤1: 计算新轮次 ---
        max_round = await conn.fetchval(f"""
            SELECT COALESCE(MAX(check_round), 0)
            FROM {_P}.checklist_results
            WHERE task_instance_id = $1
        """, uuid.UUID(task_instance_id))
        new_round = max_round + 1

        # --- 步骤2+3: 批量INSERT + 自动判定 ---
        has_fail = False
        fail_items = []
        first_result_id = None  # D8.5.1: 记录第一个 result id，用于自动事件 ref_id

        # D12.0: 无检查项时直接通过验收
        if not results:
            async with conn.transaction():
                await _complete_task_internal(conn, task_instance_id)
        else:
            async with conn.transaction():
                for item in results:
                    cl_template_id = item.get("checklist_template_id", "")
                    result = item.get("result", "")
                    remark = item.get("remark", "")
                    photo_refs = item.get("photo_refs", [])

                    pr_json = json.dumps(photo_refs, ensure_ascii=False)

                    result_id = uuid.uuid4()
                    if first_result_id is None:
                        first_result_id = result_id

                    await conn.execute(f"""
                        INSERT INTO {_P}.checklist_results
                            (id, task_instance_id, checklist_template_id,
                             check_round, result, remark, photo_refs, checked_by)
                        VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8)
                    """, result_id, uuid.UUID(task_instance_id),
                          cl_template_id, new_round, result, remark,
                          pr_json, checked_by)

                    if result == "fail":
                        has_fail = True
                        fail_items.append({
                            "checklist_template_id": cl_template_id,
                            "remark": remark,
                        })

                # --- 步骤4: 联动任务状态 ---
                if not has_fail:
                    # 全部 pass / not_applicable → 任务完成
                    await _complete_task_internal(conn, task_instance_id)
                else:
                    # 有 fail → 任务整改
                    fail_details = json.dumps(fail_items, ensure_ascii=False)
                    await _rework_task_internal(conn, task_instance_id, fail_details)

                    # --- 步骤5: fail 自动创建 Issue ---
                    risk_level = t["risk_level"]
                    severity_map = {"high": "severe", "medium": "normal", "low": "minor"}
                    severity = severity_map.get(risk_level, "normal")

                    issue_id = uuid.uuid4()
                    fail_summary = "; ".join(
                        f"{f['checklist_template_id']}: {f['remark'] or '不合格'}"
                        for f in fail_items
                    )
                    issue_title = f"验收不通过: {t['name']}"
                    issue_desc = f"任务 {t['name']} 第 {new_round} 轮验收不通过。\n失败检查项: {fail_summary}"

                    await conn.execute(f"""
                        INSERT INTO {_P}.issues
                            (id, project_id, title, description, issue_type, severity,
                             status, task_instance_id, stage_instance_id,
                             discovered_by)
                        VALUES ($1, $2, $3, $4, 'inspection', $5,
                                'pending', $6, $7, $8)
                    """, issue_id, t["project_id"], issue_title, issue_desc,
                          severity, uuid.UUID(task_instance_id),
                          t["stage_instance_id"], checked_by)

                    # 写 issue_log
                    await conn.execute(f"""
                        INSERT INTO {_P}.issue_logs
                            (id, issue_id, from_status, to_status, action, content, operator)
                        VALUES ($1, $2, NULL, 'pending', 'created', $3, $4)
                    """, uuid.uuid4(), issue_id, issue_desc, checked_by)

                    # D12.3: 验收失败也自动生成事件（ref_id 指向 issue_id）
                    from services.event_service import create_auto_event
                    await create_auto_event(
                        project_id=str(t["project_id"]),
                        stage_id=str(t["stage_instance_id"]) if t["stage_instance_id"] else None,
                        task_id=task_instance_id,
                        event_type="问题记录",
                        title=f"【验收不通过】{t['name']} - 第{new_round}轮验收",
                        description=f"检查人: {checked_by}, 不通过: {len(fail_items)}项, 已自动创建Issue",
                        source="auto_checklist",
                        ref_id=str(issue_id),
                    )

    # ============================================================
    # D8.5.1 + D12.0: 自动事件生成（事务完成后，独立操作）
    # 验收通过时生成；验收失败已在事务内生成（D12.3）
    # 无检查项时 first_result_id 为 None，用 task_instance_id 作为 ref_id
    # 使用 create_auto_event 幂等插入，失败不影响主业务
    # ============================================================
    verification_result = "fail" if has_fail else "pass"
    if verification_result == "pass":
        from services.event_service import create_auto_event

        event_title = f"【验收通过】{t['name']} - 第{new_round}轮验收"
        if results:
            event_desc = (
                f"检查人: {checked_by}, "
                f"通过: {len(results) - len(fail_items)}项, "
                f"不通过: {len(fail_items)}项"
            )
        else:
            event_desc = f"检查人: {checked_by}, 无检查项直接通过"

        # ref_id: 有结果时用第一个 result_id，无结果时用 task_instance_id
        ref_id = str(first_result_id) if first_result_id else task_instance_id
        await create_auto_event(
            project_id=str(t["project_id"]),
            stage_id=str(t["stage_instance_id"]) if t["stage_instance_id"] else None,
            task_id=task_instance_id,
            event_type="验收记录",
            title=event_title,
            description=event_desc,
            source="auto_checklist",
            ref_id=ref_id,
        )

    return {
        "task_instance_id": task_instance_id,
        "check_round": new_round,
        "verification_result": verification_result,
        "fail_count": len(fail_items),
        "pass_count": len(results) - len(fail_items),
        "issue_created": has_fail,
    }


# ================================================================== #
#  内部工具：直接操作 task 状态（在同一事务内）
# ================================================================== #

async def _complete_task_internal(conn, task_instance_id: str):
    """事务内完成任务（pending_inspection → completed）"""
    await conn.execute(f"""
        UPDATE {_P}.task_instances
        SET status = 'completed', actual_end = CURRENT_DATE, updated_at = now()
        WHERE id = $1
    """, uuid.UUID(task_instance_id))

    pr_json = json.dumps([], ensure_ascii=False)
    await conn.execute(f"""
        INSERT INTO {_P}.task_logs
            (id, task_instance_id, action, from_status, to_status,
             content, photo_refs, operator)
        VALUES ($1, $2, 'completed', 'pending_inspection', 'completed',
                $3, $4::jsonb, NULL)
    """, uuid.uuid4(), uuid.UUID(task_instance_id),
          "验收通过，任务完成", pr_json)


async def _rework_task_internal(conn, task_instance_id: str, fail_details: str):
    """事务内整改任务（pending_inspection → in_rework）"""
    await conn.execute(f"""
        UPDATE {_P}.task_instances
        SET status = 'in_rework', updated_at = now()
        WHERE id = $1
    """, uuid.UUID(task_instance_id))

    pr_json = json.dumps([], ensure_ascii=False)
    await conn.execute(f"""
        INSERT INTO {_P}.task_logs
            (id, task_instance_id, action, from_status, to_status,
             content, photo_refs, operator)
        VALUES ($1, $2, 'rework_started', 'pending_inspection', 'in_rework',
                $3, $4::jsonb, NULL)
    """, uuid.uuid4(), uuid.UUID(task_instance_id),
          fail_details, pr_json)
