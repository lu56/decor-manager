"""
services/task_service.py - 任务状态机 + 前置条件校验 + 施工日志
职责：任务6态状态机（not_started→in_progress→paused/pending_inspection→completed/in_rework）、前置校验、施工日志
所属层：服务层
依据：02_API接口设计.md 第三章
"""

import json
import uuid
from datetime import date, datetime

import asyncpg

from config import settings
from database import get_pool

# D13.7: 任务关联知识（多维推荐，含推荐原因）
async def _get_task_related_knowledge_enhanced(task_name: str, knowledge_ids: list,
                                                stage_instance_id: str = None,
                                                task_instance_id: str = None) -> list:
    """
    获取任务关联知识（D13.7 增强版：多维匹配 + 推荐原因）。
    需要异步查询数据库获取阶段名和材料名，调用 recommend_knowledge_for_task。
    """
    try:
        from services.knowledge_service import recommend_knowledge_for_task

        stage_name = ""
        material_names = []

        if stage_instance_id or task_instance_id:
            pool = get_pool()
            async with pool.acquire() as conn:
                # 查阶段名
                if stage_instance_id:
                    row = await conn.fetchrow(f"""
                        SELECT name FROM {_P}.stage_instances WHERE id = $1
                    """, uuid.UUID(stage_instance_id))
                    if row:
                        stage_name = row["name"]

                # 查当前任务关联的材料名称
                if task_instance_id:
                    mat_rows = await conn.fetch(f"""
                        SELECT DISTINCT mr.name
                        FROM {_P}.material_records mr
                        JOIN {_P}.events e ON mr.event_id = e.id
                        WHERE e.task_id = $1
                    """, uuid.UUID(task_instance_id))
                    material_names = [r["name"] for r in mat_rows if r["name"]]

        return recommend_knowledge_for_task(
            task_name=task_name,
            stage_name=stage_name,
            material_names=material_names if material_names else None,
            knowledge_ids=knowledge_ids,
        )
    except Exception:
        return []

# D8.12: 任务完成检查清单
def _get_task_completion_checklist(task_name: str, knowledge_ids: list) -> list:
    """获取任务完成检查清单（同步调用 knowledge_service）"""
    try:
        from services.knowledge_service import get_task_checklist
        result = get_task_checklist(task_name, knowledge_ids)
        return result.get("checklist", [])
    except Exception:
        return []
from models.common import ErrorCode

_S = settings.DB_TEMPLATE_SCHEMA
_P = settings.DB_PROJECT_SCHEMA


def _parse_date(val):
    if not val:
        return None
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        return datetime.strptime(val.strip(), "%Y-%m-%d").date()
    return None


class TaskError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ================================================================== #
#  任务查询
# ================================================================== #

async def get_task_detail(task_instance_id: str) -> dict | None:
    """查询任务详情（含前置条件状态、检查项数量、日志数量、关联Issue数量）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT ti.id, ti.project_id, ti.stage_instance_id, ti.template_id,
                   ti.name, ti.status, ti.execution_content, ti.acceptance_criteria,
                   ti.checklist_template_ids, ti.knowledge_ids, ti.prerequisites,
                   ti.risk_level, ti.importance, ti.is_milestone, ti.is_skip,
                   ti.skip_reason, ti.pause_reason, ti.responsible_person,
                   ti.planned_start, ti.planned_end, ti.actual_start, ti.actual_end,
                   ti.created_at, ti.updated_at
            FROM {_P}.task_instances ti
            WHERE ti.id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            return None

        # 检查项数量
        cl_count = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_S}.checklist_templates ct
            WHERE ct.task_template_id = $1
        """, t["template_id"])

        # 日志数量
        log_count = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.task_logs WHERE task_instance_id = $1
        """, uuid.UUID(task_instance_id))

        # 关联 Issue 数量
        issue_count = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.issues WHERE task_instance_id = $1
        """, uuid.UUID(task_instance_id))

        # D8.11: 关联图片数量
        image_count = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.image_assets WHERE task_id = $1
        """, uuid.UUID(task_instance_id))

        # D8.11: 关联事件数量
        event_count = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.events WHERE task_id = $1
        """, uuid.UUID(task_instance_id))

        # D8.11: 关联费用总额
        expense_amount = await conn.fetchval(f"""
            SELECT COALESCE(SUM(ei.paid_amount - ei.refund_amount), 0) FROM {_P}.expense_items ei
            JOIN {_P}.events e ON ei.event_id = e.id
            WHERE e.task_id = $1
        """, uuid.UUID(task_instance_id)) or 0

        # D8.11: 执行记录（事件+图片+日志 按时间线聚合）
        execution_events = await conn.fetch(f"""
            SELECT e.id, e.title, e.event_type, e.event_time,
                   (SELECT COUNT(*) FROM {_P}.image_assets ia WHERE ia.event_id = e.id) AS img_count,
                   (SELECT COALESCE(SUM(ei.paid_amount - ei.refund_amount), 0) FROM {_P}.expense_items ei WHERE ei.event_id = e.id) AS exp_amount
            FROM {_P}.events e
            WHERE e.task_id = $1
            ORDER BY e.event_time DESC
            LIMIT 20
        """, uuid.UUID(task_instance_id))

        execution_records = [
            {
                "type": "event",
                "id": str(r["id"]),
                "title": r["title"],
                "event_type": r["event_type"],
                "event_time": r["event_time"].isoformat() if r["event_time"] else None,
                "img_count": r["img_count"],
                "exp_amount": float(r["exp_amount"] or 0),
            }
            for r in execution_events
        ]

        # 前置条件状态
        prereq_list = []
        prereq_ids = t["prerequisites"]
        if isinstance(prereq_ids, str):
            prereq_ids = json.loads(prereq_ids)
        if prereq_ids and isinstance(prereq_ids, list) and len(prereq_ids) > 0:
            prereq_rows = await conn.fetch(f"""
                SELECT ti.id, ti.name, ti.status
                FROM {_P}.task_instances ti
                WHERE ti.id = ANY($1::uuid[])
            """, [uuid.UUID(pid) for pid in prereq_ids if pid])
            prereq_list = [
                {"id": str(r["id"]), "name": r["name"], "status": r["status"]}
                for r in prereq_rows
            ]

        # 检查项模板列表
        cl_templates = await conn.fetch(f"""
            SELECT ct.id, ct.check_name, ct.check_method, ct.acceptance_standard
            FROM {_S}.checklist_templates ct
            WHERE ct.task_template_id = $1
            ORDER BY ct.id
        """, t["template_id"])

        checklist_list = [
            {
                "id": r["id"],
                "check_name": r["check_name"],
                "check_method": r["check_method"],
                "acceptance_standard": r["acceptance_standard"],
            }
            for r in cl_templates
        ]

    # asyncpg 返回 JSONB 字段为 str，需解析
    cl_ids = t["checklist_template_ids"]
    if isinstance(cl_ids, str):
        cl_ids = json.loads(cl_ids)
    kn_ids = t["knowledge_ids"]
    if isinstance(kn_ids, str):
        kn_ids = json.loads(kn_ids)

    return {
        "id": str(t["id"]),
        "project_id": str(t["project_id"]),
        "stage_instance_id": str(t["stage_instance_id"]),
        "template_id": t["template_id"],
        "name": t["name"],
        "status": t["status"],
        "execution_content": t["execution_content"],
        "acceptance_criteria": t["acceptance_criteria"],
        "checklist_template_ids": cl_ids,
        "knowledge_ids": kn_ids,
        "prerequisites": prereq_ids if isinstance(prereq_ids, list) else json.loads(prereq_ids or "[]"),
        "risk_level": t["risk_level"],
        "importance": t["importance"],
        "is_milestone": t["is_milestone"],
        "is_skip": t["is_skip"],
        "skip_reason": t["skip_reason"],
        "pause_reason": t["pause_reason"],
        "responsible_person": t["responsible_person"],
        "planned_start": str(t["planned_start"]) if t["planned_start"] else None,
        "planned_end": str(t["planned_end"]) if t["planned_end"] else None,
        "actual_start": str(t["actual_start"]) if t["actual_start"] else None,
        "actual_end": str(t["actual_end"]) if t["actual_end"] else None,
        "created_at": t["created_at"].isoformat() if t["created_at"] else None,
        "updated_at": t["updated_at"].isoformat() if t["updated_at"] else None,
        "checklist_count": cl_count,
        "log_count": log_count,
        "issue_count": issue_count,
        "prerequisite_details": prereq_list,
        "checklist_templates": checklist_list,
        # D13.7: 关联知识推荐（多维匹配 + 推荐原因）
        "related_knowledge": await _get_task_related_knowledge_enhanced(
            t["name"], kn_ids, str(t["stage_instance_id"]), task_instance_id
        ),
        # D8.11: 执行闭环统计
        "image_count": image_count,
        "event_count": event_count,
        "expense_amount": float(expense_amount),
        "execution_records": execution_records,
        # D8.12: 任务完成检查清单（复用 knowledge_service.get_task_checklist）
        "completion_checklist": _get_task_completion_checklist(t["name"], kn_ids),
    }


async def get_stage_tasks(stage_instance_id: str) -> list:
    """查询阶段下的任务列表（含资源统计：image_count/event_count/material_count）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT ti.id, ti.template_id, ti.name, ti.status, ti.risk_level,
                   ti.importance, ti.is_milestone, ti.is_skip, ti.responsible_person,
                   ti.planned_start, ti.planned_end, ti.actual_start, ti.actual_end,
                   (SELECT count(*) FROM {_P}.image_assets ia WHERE ia.task_id = ti.id) AS image_count,
                   (SELECT count(*) FROM {_P}.events e WHERE e.task_id = ti.id) AS event_count,
           (SELECT count(*) FROM {_P}.material_records mr
                     JOIN {_P}.events e ON mr.event_id = e.id
                     WHERE e.task_id = ti.id) AS material_count,
                    (SELECT COALESCE(SUM(ei.paid_amount - ei.refund_amount), 0) FROM {_P}.expense_items ei
                      JOIN {_P}.events e ON ei.event_id = e.id
                      WHERE e.task_id = ti.id) AS expense_amount
            FROM {_P}.task_instances ti
            WHERE ti.stage_instance_id = $1
            ORDER BY ti.template_id
        """, uuid.UUID(stage_instance_id))

    return [
        {
            "id": str(r["id"]),
            "template_id": r["template_id"],
            "name": r["name"],
            "status": r["status"],
            "risk_level": r["risk_level"],
            "importance": r["importance"],
            "is_milestone": r["is_milestone"],
            "is_skip": r["is_skip"],
            "responsible_person": r["responsible_person"],
            "planned_start": str(r["planned_start"]) if r["planned_start"] else None,
            "planned_end": str(r["planned_end"]) if r["planned_end"] else None,
            "actual_start": str(r["actual_start"]) if r["actual_start"] else None,
            "actual_end": str(r["actual_end"]) if r["actual_end"] else None,
            "image_count": r["image_count"],
            "event_count": r["event_count"],
            "material_count": r["material_count"],
            "expense_amount": float(r["expense_amount"] or 0),
        }
        for r in rows
    ]


async def get_task_logs(task_instance_id: str) -> list:
    """查询任务施工日志"""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT id, action, from_status, to_status, content,
                   photo_refs, operator, created_at
            FROM {_P}.task_logs
            WHERE task_instance_id = $1
            ORDER BY created_at
        """, uuid.UUID(task_instance_id))

    return [
        {
            "id": str(r["id"]),
            "action": r["action"],
            "from_status": r["from_status"],
            "to_status": r["to_status"],
            "content": r["content"],
            "photo_refs": r["photo_refs"],
            "operator": r["operator"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]


# ================================================================== #
#  内部工具：写 task_log
# ================================================================== #

async def _insert_task_log(conn, task_instance_id: str, action: str,
                           from_status: str | None, to_status: str | None,
                           content: str | None = None,
                           photo_refs: list | None = None,
                           operator: str | None = None):
    """插入 task_logs 记录（追加型）"""
    pr_json = json.dumps(photo_refs or [], ensure_ascii=False)
    await conn.execute(f"""
        INSERT INTO {_P}.task_logs
            (id, task_instance_id, action, from_status, to_status,
             content, photo_refs, operator)
        VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8)
    """, uuid.uuid4(), uuid.UUID(task_instance_id), action,
          from_status, to_status, content, pr_json, operator)


# ================================================================== #
#  任务状态机
# ================================================================== #

async def start_task(task_instance_id: str, req: dict) -> dict:
    """启动任务: not_started → in_progress"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id, status, prerequisites FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        if t["status"] != "not_started":
            raise TaskError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"任务状态非法（当前={t['status']}，仅 not_started 可启动）")

        # 前置条件校验
        prereq_ids = t["prerequisites"]
        if isinstance(prereq_ids, str):
            prereq_ids = json.loads(prereq_ids)

        if prereq_ids and isinstance(prereq_ids, list) and len(prereq_ids) > 0:
            unfinished = await conn.fetchval(f"""
                SELECT COUNT(*) FROM {_P}.task_instances
                WHERE id = ANY($1::uuid[])
                  AND status != 'completed'
            """, [uuid.UUID(pid) for pid in prereq_ids if pid])

            if unfinished > 0:
                raise TaskError(ErrorCode.TASK_PREREQUISITE_NOT_MET,
                                f"前置任务有 {unfinished} 个未完成")

        responsible = req.get("responsible_person")
        planned_start = _parse_date(req.get("planned_start"))

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET status = 'in_progress',
                    actual_start = COALESCE($2, CURRENT_DATE),
                    responsible_person = COALESCE($3, responsible_person),
                    updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id), planned_start, responsible)

            await _insert_task_log(conn, task_instance_id,
                                  action="started", from_status="not_started",
                                  to_status="in_progress",
                                  content=req.get("remark"),
                                  operator=responsible)

    return await get_task_detail(task_instance_id)


async def pause_task(task_instance_id: str, req: dict) -> dict:
    """暂停任务: in_progress → paused"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        if t["status"] != "in_progress":
            raise TaskError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"任务状态非法（当前={t['status']}，仅 in_progress 可暂停）")

        pause_reason = req.get("pause_reason", "")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET status = 'paused', pause_reason = $2, updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id), pause_reason)

            await _insert_task_log(conn, task_instance_id,
                                  action="paused", from_status="in_progress",
                                  to_status="paused",
                                  content=f"暂停原因: {pause_reason}")

    return await get_task_detail(task_instance_id)


async def resume_task(task_instance_id: str, req: dict) -> dict:
    """恢复任务: paused → in_progress"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        if t["status"] != "paused":
            raise TaskError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"任务状态非法（当前={t['status']}，仅 paused 可恢复）")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET status = 'in_progress', updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id))

            await _insert_task_log(conn, task_instance_id,
                                  action="resumed", from_status="paused",
                                  to_status="in_progress",
                                  content=req.get("remark"))

    return await get_task_detail(task_instance_id)


async def submit_task(task_instance_id: str, req: dict) -> dict:
    """提交验收: in_progress → pending_inspection"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        if t["status"] != "in_progress":
            raise TaskError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"任务状态非法（当前={t['status']}，仅 in_progress 可提交验收）")

        summary = req.get("execution_summary", "")
        photo_refs = req.get("photo_refs", [])

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET status = 'pending_inspection', updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id))

            await _insert_task_log(conn, task_instance_id,
                                  action="submitted", from_status="in_progress",
                                  to_status="pending_inspection",
                                  content=summary,
                                  photo_refs=photo_refs)

    return await get_task_detail(task_instance_id)


async def resubmit_task(task_instance_id: str, req: dict) -> dict:
    """整改后重新提交: in_rework → pending_inspection（需Issue全关闭）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        if t["status"] != "in_rework":
            raise TaskError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"任务状态非法（当前={t['status']}，仅 in_rework 可重新提交）")

        # 校验关联 Issue 全部关闭
        open_issues = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.issues
            WHERE task_instance_id = $1 AND status != 'closed'
        """, uuid.UUID(task_instance_id))

        if open_issues > 0:
            raise TaskError(ErrorCode.ISSUE_NOT_ALL_CLOSED,
                            f"关联 Issue 有 {open_issues} 个未关闭，不可重新提交验收")

        summary = req.get("execution_summary", "")
        photo_refs = req.get("photo_refs", [])

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET status = 'pending_inspection', updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id))

            await _insert_task_log(conn, task_instance_id,
                                  action="resubmitted", from_status="in_rework",
                                  to_status="pending_inspection",
                                  content=summary,
                                  photo_refs=photo_refs)

    return await get_task_detail(task_instance_id)


async def complete_task(task_instance_id: str) -> dict:
    """完成任务: pending_inspection → completed（由 checklist_service 验收通过时调用）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET status = 'completed', actual_end = CURRENT_DATE, updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id))

            await _insert_task_log(conn, task_instance_id,
                                  action="completed", from_status="pending_inspection",
                                  to_status="completed",
                                  content="验收通过，任务完成")

    return await get_task_detail(task_instance_id)


async def rework_task(task_instance_id: str, fail_details: str) -> dict:
    """整改任务: pending_inspection → in_rework（由 checklist_service 验收失败时调用）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET status = 'in_rework', updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id))

            await _insert_task_log(conn, task_instance_id,
                                  action="rework_started", from_status="pending_inspection",
                                  to_status="in_rework",
                                  content=fail_details)

    return await get_task_detail(task_instance_id)


# ================================================================== #
#  施工日志追加
# ================================================================== #

async def add_task_log(task_instance_id: str, req: dict) -> dict:
    """追加施工日志（追加型：只 INSERT）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        content = req.get("content", "")
        photo_refs = req.get("photo_refs", [])
        operator = req.get("operator", "")

        pr_json = json.dumps(photo_refs, ensure_ascii=False)

        await conn.execute(f"""
            INSERT INTO {_P}.task_logs
                (id, task_instance_id, action, from_status, to_status,
                 content, photo_refs, operator)
            VALUES ($1, $2, 'record_added', NULL, NULL, $3, $4::jsonb, $5)
        """, uuid.uuid4(), uuid.UUID(task_instance_id),
              content, pr_json, operator)

    return await get_task_detail(task_instance_id)


# ================================================================== #
#  标记不适用
# ================================================================== #

async def skip_task(task_instance_id: str, req: dict) -> dict:
    """标记任务不适用: is_skip=true + skip_reason"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        skip_reason = req.get("skip_reason", "")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.task_instances
                SET is_skip = true, skip_reason = $2, updated_at = now()
                WHERE id = $1
            """, uuid.UUID(task_instance_id), skip_reason)

            await _insert_task_log(conn, task_instance_id,
                                  action="skipped", from_status=t["status"],
                                  to_status=t["status"],
                                  content=f"标记不适用: {skip_reason}")

    return await get_task_detail(task_instance_id)


# ================================================================== #
#  更新任务信息
# ================================================================== #

async def update_task(task_instance_id: str, req: dict) -> dict:
    """更新任务基本信息"""
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow(f"""
            SELECT id FROM {_P}.task_instances WHERE id = $1
        """, uuid.UUID(task_instance_id))

        if t is None:
            raise TaskError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")

        updates = []
        params = []
        idx = 1

        for field, col in [
            ("name", "name"),
            ("execution_content", "execution_content"),
            ("acceptance_criteria", "acceptance_criteria"),
            ("responsible_person", "responsible_person"),
        ]:
            if field in req and req[field] is not None:
                updates.append(f"{col} = ${idx}")
                params.append(req[field])
                idx += 1

        for field, col in [
            ("planned_start", "planned_start"),
            ("planned_end", "planned_end"),
        ]:
            if field in req and req[field] is not None:
                updates.append(f"{col} = ${idx}")
                params.append(_parse_date(req[field]))
                idx += 1

        if not updates:
            return await get_task_detail(task_instance_id)

        updates.append(f"updated_at = now()")
        params.append(uuid.UUID(task_instance_id))

        await conn.execute(f"""
            UPDATE {_P}.task_instances SET {', '.join(updates)} WHERE id = ${idx}
        """, *params)

    return await get_task_detail(task_instance_id)
