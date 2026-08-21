"""
services/project_service.py - 项目管理 + 实例化引擎
职责：项目CRUD、模板实例化（单事务）、进度统计、阶段状态流转
所属层：服务层
依据：02_API接口设计.md 第一章、06_开发环境初始化与代码骨架设计.md 6.4
"""

import json
import uuid
import logging
import asyncio
from datetime import date, datetime

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

_S = settings.DB_TEMPLATE_SCHEMA  # 模板 schema
_P = settings.DB_PROJECT_SCHEMA   # 项目实例 schema


def _parse_date(val):
    """将字符串 'YYYY-MM-DD' 转为 date 对象，None/空返回 None"""
    if not val:
        return None
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        return datetime.strptime(val.strip(), "%Y-%m-%d").date()
    return None


class ProjectError(Exception):
    """项目业务异常"""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ------------------------------------------------------------------ #
#  项目预算更新（V2.4.2）
# ------------------------------------------------------------------ #

async def update_project_budget(project_id: str, budget_total) -> dict:
    """
    更新项目总预算 projects.budget_total。
    仅更新预算字段，不触碰其他项目信息。
    budget_total 允许为 None（清空预算）或 >=0 数值。
    """
    if budget_total is not None:
        try:
            budget_total = float(budget_total)
        except (TypeError, ValueError):
            raise ProjectError(ErrorCode.PARAM_ENUM_INVALID, "budget_total 必须是数字")
        if budget_total < 0:
            raise ProjectError(ErrorCode.PARAM_ENUM_INVALID, "budget_total 不能为负数")

    pool = get_pool()
    async with pool.acquire() as conn:
        # 校验项目存在
        exists = await conn.fetchval(
            f"SELECT 1 FROM {_P}.projects WHERE id = $1",
            uuid.UUID(project_id))
        if not exists:
            raise ProjectError(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")

        await conn.execute(
            f"UPDATE {_P}.projects SET budget_total = $1, updated_at = now() WHERE id = $2",
            budget_total, uuid.UUID(project_id))

    return {"id": project_id, "budget_total": budget_total}


# ------------------------------------------------------------------ #
#  项目创建 + 实例化引擎（单事务）
# ------------------------------------------------------------------ #

async def create_project(req: dict) -> dict:
    """
    创建装修项目并自动实例化全套装修计划。

    流程（全部在单一事务中）：
    1. INSERT projects (1 行)
    2. 查询模板阶段 13 条 → INSERT stage_instances (13 行)
    3. 查询模板任务 78 条 → INSERT task_instances (78 行)
       - prerequisites / checklist_template_ids / knowledge_ids 从模板原样复制
    4. 检查项 72 条已内嵌在 task_instances.checklist_template_ids (JSONB) 中
    5. 阶段依赖 11 条是模板级静态数据，查询时 JOIN 即可，不需复制
    6. UPDATE projects SET current_stage_instance_id 指向第一个阶段

    任何一步失败 → ROLLBACK，数据库无残留。
    """
    # --- 参数校验 ---
    name = req.get("name", "").strip()
    if not name:
        raise ProjectError(ErrorCode.PARAM_MISSING, "项目名称不能为空")

    renovation_type = req.get("renovation_type", "")
    valid_types = {"full", "half", "labor_only", "self"}
    if renovation_type not in valid_types:
        raise ProjectError(ErrorCode.PARAM_ENUM_INVALID,
                           f"renovation_type 非法，可选值: {valid_types}")

    house_info = req.get("house_info", {})
    if not isinstance(house_info, dict) or not house_info.get("community"):
        raise ProjectError(ErrorCode.PARAM_MISSING, "house_info.community 不能为空")

    # --- 准备数据 ---
    project_id = str(uuid.uuid4())
    house_info_json = json.dumps(house_info, ensure_ascii=False)
    renovation_goal = req.get("renovation_goal", "")
    budget_total = req.get("budget_total")
    budget_lower = req.get("budget_lower")
    budget_upper = req.get("budget_upper")
    start_date = _parse_date(req.get("start_date"))
    expected_end_date = _parse_date(req.get("expected_end_date"))

    pool = get_pool()
    async with pool.acquire() as conn:
        # 检查模板是否已导入
        tpl_count = await conn.fetchval(f"SELECT COUNT(*) FROM {_S}.stage_templates")
        if tpl_count == 0:
            raise ProjectError(ErrorCode.INTERNAL_ERROR,
                               "模板数据未导入，请先调用 POST /api/init/templates")

        async with conn.transaction():
            # --- 步骤 1: 创建项目 ---
            await conn.execute(f"""
                INSERT INTO {_P}.projects
                    (id, name, house_info, renovation_type, renovation_goal,
                     budget_total, budget_lower, budget_upper, status,
                     start_date, expected_end_date)
                VALUES ($1, $2, $3::jsonb, $4, $5, $6, $7, $8, 'preparing', $9, $10)
            """, uuid.UUID(project_id), name, house_info_json, renovation_type,
                  renovation_goal, budget_total, budget_lower, budget_upper,
                  start_date, expected_end_date)

            # --- 步骤 2: 查询模板阶段，创建阶段实例 ---
            tpl_stages = await conn.fetch(f"""
                SELECT id, name, sort_order
                FROM {_S}.stage_templates
                ORDER BY sort_order
            """)

            stage_id_map = {}  # template_id → instance_uuid
            for s in tpl_stages:
                si_id = str(uuid.uuid4())
                stage_id_map[s["id"]] = si_id
                await conn.execute(f"""
                    INSERT INTO {_P}.stage_instances
                        (id, project_id, template_id, name, status, sort_order)
                    VALUES ($1, $2, $3, $4, 'pending', $5)
                """, uuid.UUID(si_id), uuid.UUID(project_id),
                      s["id"], s["name"], s["sort_order"])

            # --- 步骤 3: 查询模板任务，创建任务实例 ---
            tpl_tasks = await conn.fetch(f"""
                SELECT id, stage_template_id, name, execution_content,
                       acceptance_criteria, prerequisites, checklist_template_ids,
                       knowledge_ids, risk_level, importance, is_milestone, sort_order
                FROM {_S}.task_templates
                ORDER BY sort_order
            """)

            for t in tpl_tasks:
                ti_id = str(uuid.uuid4())
                stage_instance_id = stage_id_map.get(t["stage_template_id"])
                if not stage_instance_id:
                    raise ProjectError(
                        ErrorCode.INTERNAL_ERROR,
                        f"任务 {t['id']} 的阶段 {t['stage_template_id']} 未找到实例映射"
                    )

                # JSONB 字段从模板原样复制
                # asyncpg 返回 JSONB 列为字符串（已经是合法 JSON），直接传入 $N::jsonb 即可
                # 不能再 json.dumps()，否则双重编码变成 JSON 字符串标量
                prereq_json = t["prerequisites"] if t["prerequisites"] else "[]"
                cl_ids_json = t["checklist_template_ids"] if t["checklist_template_ids"] else "[]"
                kn_ids_json = t["knowledge_ids"] if t["knowledge_ids"] else "[]"

                await conn.execute(f"""
                    INSERT INTO {_P}.task_instances
                        (id, project_id, stage_instance_id, template_id, name,
                         status, execution_content, acceptance_criteria,
                         checklist_template_ids, knowledge_ids, prerequisites,
                         risk_level, importance, is_milestone, is_skip)
                    VALUES ($1, $2, $3, $4, $5, 'not_started',
                            $6, $7, $8::jsonb, $9::jsonb, $10::jsonb,
                            $11, $12, $13, false)
                """, uuid.UUID(ti_id), uuid.UUID(project_id),
                      uuid.UUID(stage_instance_id), t["id"], t["name"],
                      t["execution_content"], t["acceptance_criteria"],
                      cl_ids_json, kn_ids_json, prereq_json,
                      t["risk_level"], t["importance"], t["is_milestone"])

            # --- 步骤 4: 检查项已在 task_instances.checklist_template_ids 中 ---
            # 72 个检查项模板 ID 已内嵌在任务实例的 JSONB 字段中

            # --- 步骤 5: 阶段依赖是模板级静态数据，不需复制到实例 ---

            # --- 步骤 6: 设置 current_stage_instance_id 指向第一个阶段 ---
            first_stage_id = stage_id_map.get(tpl_stages[0]["id"])
            if first_stage_id:
                await conn.execute(f"""
                    UPDATE {_P}.projects
                    SET current_stage_instance_id = $1
                    WHERE id = $2
                """, uuid.UUID(first_stage_id), uuid.UUID(project_id))

    # --- 返回创建结果 ---
    # 重新查询获取 created_at
    pool2 = get_pool()
    async with pool2.acquire() as conn:
        created_at = await conn.fetchval(f"""
            SELECT created_at FROM {_P}.projects WHERE id = $1
        """, uuid.UUID(project_id))

    return {
        "id": project_id,
        "name": name,
        "status": "preparing",
        "current_stage_instance_id": first_stage_id,
        "stage_count": len(tpl_stages),
        "task_count": len(tpl_tasks),
        "created_at": created_at.isoformat() if created_at else None,
    }


# ------------------------------------------------------------------ #
#  项目查询
# ------------------------------------------------------------------ #

async def get_project_list() -> list:
    """查询项目列表"""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT p.id, p.name, p.renovation_type, p.status,
                   p.start_date, p.expected_end_date, p.created_at,
                   (SELECT COUNT(*) FROM {_P}.stage_instances si WHERE si.project_id = p.id) AS stage_count,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.project_id = p.id) AS task_count,
                   (SELECT COUNT(*) FROM {_P}.issues iss WHERE iss.project_id = p.id AND iss.status != 'closed') AS pending_issue_count
            FROM {_P}.projects p
            ORDER BY p.created_at DESC
        """)

    return [
        {
            "id": str(r["id"]),
            "name": r["name"],
            "renovation_type": r["renovation_type"],
            "status": r["status"],
            "start_date": str(r["start_date"]) if r["start_date"] else None,
            "expected_end_date": str(r["expected_end_date"]) if r["expected_end_date"] else None,
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            "stage_count": r["stage_count"],
            "task_count": r["task_count"],
            "pending_issue_count": r["pending_issue_count"],
        }
        for r in rows
    ]


async def get_project_detail(project_id: str) -> dict | None:
    """查询项目概览"""
    pool = get_pool()
    async with pool.acquire() as conn:
        p = await conn.fetchrow(f"""
            SELECT id, name, house_info, renovation_type, renovation_goal,
                   budget_total, budget_lower, budget_upper, status,
                   current_stage_instance_id, start_date, expected_end_date,
                   actual_end_date, created_at
            FROM {_P}.projects
            WHERE id = $1
        """, uuid.UUID(project_id))

        if p is None:
            return None

        stage_total = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.stage_instances WHERE project_id = $1
        """, uuid.UUID(project_id))

        stage_completed = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.stage_instances
            WHERE project_id = $1 AND status = 'completed'
        """, uuid.UUID(project_id))

        task_total = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.task_instances WHERE project_id = $1
        """, uuid.UUID(project_id))

        task_completed = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.task_instances
            WHERE project_id = $1 AND status = 'completed'
        """, uuid.UUID(project_id))

        current_stage = None
        if p["current_stage_instance_id"]:
            si = await conn.fetchrow(f"""
                SELECT id, template_id, name, status
                FROM {_P}.stage_instances
                WHERE id = $1
            """, p["current_stage_instance_id"])
            if si:
                current_stage = {
                    "id": str(si["id"]),
                    "template_id": si["template_id"],
                    "name": si["name"],
                    "status": si["status"],
                }

    house_info = p["house_info"]
    if isinstance(house_info, str):
        house_info = json.loads(house_info)

    return {
        "id": str(p["id"]),
        "name": p["name"],
        "house_info": house_info,
        "renovation_type": p["renovation_type"],
        "renovation_goal": p["renovation_goal"],
        "budget_total": float(p["budget_total"]) if p["budget_total"] else None,
        "budget_lower": float(p["budget_lower"]) if p["budget_lower"] else None,
        "budget_upper": float(p["budget_upper"]) if p["budget_upper"] else None,
        "status": p["status"],
        "current_stage": current_stage,
        "start_date": str(p["start_date"]) if p["start_date"] else None,
        "expected_end_date": str(p["expected_end_date"]) if p["expected_end_date"] else None,
        "actual_end_date": str(p["actual_end_date"]) if p["actual_end_date"] else None,
        "created_at": p["created_at"].isoformat() if p["created_at"] else None,
        "progress": {
            "stage_completed": stage_completed,
            "stage_total": stage_total,
            "task_completed": task_completed,
            "task_total": task_total,
        },
    }


# ------------------------------------------------------------------ #
#  阶段实例查询
# ------------------------------------------------------------------ #

async def get_stage_instances(project_id: str) -> list:
    """查询项目的阶段实例列表"""
    pool = get_pool()
    async with pool.acquire() as conn:
        exists = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.projects WHERE id = $1
        """, uuid.UUID(project_id))
        if exists == 0:
            raise ProjectError(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")

        rows = await conn.fetch(f"""
            SELECT si.id, si.project_id, si.template_id, si.name, si.status,
                   si.sort_order, si.planned_start, si.planned_end,
                   si.actual_start, si.actual_end, si.responsible_person,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti
                    WHERE ti.stage_instance_id = si.id) AS task_total,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti
                    WHERE ti.stage_instance_id = si.id AND ti.status = 'completed') AS task_completed,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti
                    WHERE ti.stage_instance_id = si.id AND ti.is_skip = true) AS task_skipped
            FROM {_P}.stage_instances si
            WHERE si.project_id = $1
            ORDER BY si.sort_order
        """, uuid.UUID(project_id))

    return [
        {
            "id": str(r["id"]),
            "project_id": str(r["project_id"]),
            "template_id": r["template_id"],
            "name": r["name"],
            "status": r["status"],
            "sort_order": r["sort_order"],
            "planned_start": str(r["planned_start"]) if r["planned_start"] else None,
            "planned_end": str(r["planned_end"]) if r["planned_end"] else None,
            "actual_start": str(r["actual_start"]) if r["actual_start"] else None,
            "actual_end": str(r["actual_end"]) if r["actual_end"] else None,
            "responsible_person": r["responsible_person"],
            "task_total": r["task_total"],
            "task_completed": r["task_completed"],
            "task_skipped": r["task_skipped"],
        }
        for r in rows
    ]


async def get_stage_detail(stage_instance_id: str) -> dict | None:
    """查询单个阶段实例详情"""
    pool = get_pool()
    async with pool.acquire() as conn:
        si = await conn.fetchrow(f"""
            SELECT id, project_id, template_id, name, status, sort_order,
                   planned_start, planned_end, actual_start, actual_end,
                   responsible_person, stage_outputs, created_at
            FROM {_P}.stage_instances
            WHERE id = $1
        """, uuid.UUID(stage_instance_id))

        if si is None:
            return None

        deps = await conn.fetch(f"""
            SELECT sd.from_stage_id, sd.to_stage_id, sd.dependency_type, sd.description,
                   st_from.name AS from_name,
                   si_from.status AS from_instance_status
            FROM {_S}.stage_dependencies sd
            JOIN {_S}.stage_templates st_from ON st_from.id = sd.from_stage_id
            LEFT JOIN {_P}.stage_instances si_from
                ON si_from.project_id = $1 AND si_from.template_id = sd.from_stage_id
            WHERE sd.to_stage_id = $2
            ORDER BY sd.id
        """, si["project_id"], si["template_id"])

    return {
        "id": str(si["id"]),
        "project_id": str(si["project_id"]),
        "template_id": si["template_id"],
        "name": si["name"],
        "status": si["status"],
        "sort_order": si["sort_order"],
        "planned_start": str(si["planned_start"]) if si["planned_start"] else None,
        "planned_end": str(si["planned_end"]) if si["planned_end"] else None,
        "actual_start": str(si["actual_start"]) if si["actual_start"] else None,
        "actual_end": str(si["actual_end"]) if si["actual_end"] else None,
        "responsible_person": si["responsible_person"],
        "stage_outputs": si["stage_outputs"],
        "created_at": si["created_at"].isoformat() if si["created_at"] else None,
        "dependencies": [
            {
                "from_stage": f"{d['from_stage_id']} {d['from_name']}",
                "dependency_type": d["dependency_type"],
                "satisfied": d["from_instance_status"] == "completed" if d["from_instance_status"] else False,
            }
            for d in deps
        ],
    }


# ------------------------------------------------------------------ #
#  阶段状态流转
# ------------------------------------------------------------------ #

async def start_stage(stage_instance_id: str, req: dict) -> dict:
    """
    启动阶段：pending → in_progress

    校验：
    - 当前状态必须是 pending
    - 强依赖（strong/inspection）的前置阶段必须已完成
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        si = await conn.fetchrow(f"""
            SELECT id, project_id, template_id, name, status
            FROM {_P}.stage_instances
            WHERE id = $1
        """, uuid.UUID(stage_instance_id))

        if si is None:
            raise ProjectError(ErrorCode.RECORD_NOT_FOUND,
                               f"阶段实例不存在: {stage_instance_id}")

        if si["status"] != "pending":
            raise ProjectError(ErrorCode.STATUS_TRANSITION_INVALID,
                               f"阶段状态非法（当前={si['status']}，仅 pending 可启动）")

        # 校验前置依赖
        blocked_deps = await conn.fetch(f"""
            SELECT sd.from_stage_id, st.name AS from_name, sd.dependency_type,
                   si_from.status AS from_instance_status
            FROM {_S}.stage_dependencies sd
            JOIN {_S}.stage_templates st ON st.id = sd.from_stage_id
            LEFT JOIN {_P}.stage_instances si_from
                ON si_from.project_id = $1 AND si_from.template_id = sd.from_stage_id
            WHERE sd.to_stage_id = $2
              AND sd.dependency_type IN ('strong', 'inspection')
        """, si["project_id"], si["template_id"])

        for d in blocked_deps:
            if d["from_instance_status"] != "completed":
                raise ProjectError(
                    ErrorCode.STAGE_PREREQUISITE_NOT_MET,
                    f"前置阶段 {d['from_stage_id']} {d['from_name']} 未完成"
                )

        responsible = req.get("responsible_person")
        planned_start = _parse_date(req.get("planned_start"))

        await conn.execute(f"""
            UPDATE {_P}.stage_instances
            SET status = 'in_progress',
                actual_start = COALESCE($2, actual_start),
                responsible_person = COALESCE($3, responsible_person),
                updated_at = now()
            WHERE id = $1
        """, uuid.UUID(stage_instance_id),
              planned_start, responsible)

        await conn.execute(f"""
            UPDATE {_P}.projects
            SET status = 'in_construction',
                current_stage_instance_id = $2,
                updated_at = now()
            WHERE id = $1
        """, si["project_id"], uuid.UUID(stage_instance_id))

    return await get_stage_detail(stage_instance_id)


async def complete_stage(stage_instance_id: str) -> dict:
    """
    完成阶段：in_progress → completed

    校验：
    - 当前状态必须是 in_progress
    - 阶段内全部任务为 completed 或 is_skip=true

    完成后：
    - 更新 actual_end
    - 更新 project.current_stage_instance_id 指向下一阶段
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        si = await conn.fetchrow(f"""
            SELECT id, project_id, template_id, status, sort_order
            FROM {_P}.stage_instances
            WHERE id = $1
        """, uuid.UUID(stage_instance_id))

        if si is None:
            raise ProjectError(ErrorCode.RECORD_NOT_FOUND,
                               f"阶段实例不存在: {stage_instance_id}")

        if si["status"] != "in_progress":
            raise ProjectError(ErrorCode.STATUS_TRANSITION_INVALID,
                               f"阶段状态非法（当前={si['status']}，仅 in_progress 可完成）")

        unfinished = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.task_instances
            WHERE stage_instance_id = $1
              AND status != 'completed'
              AND is_skip = false
        """, uuid.UUID(stage_instance_id))

        if unfinished > 0:
            raise ProjectError(
                ErrorCode.STAGE_PREREQUISITE_NOT_MET,
                f"阶段内存在 {unfinished} 个未完成的任务"
            )

        await conn.execute(f"""
            UPDATE {_P}.stage_instances
            SET status = 'completed',
                actual_end = CURRENT_DATE,
                updated_at = now()
            WHERE id = $1
        """, uuid.UUID(stage_instance_id))

        next_stage = await conn.fetchrow(f"""
            SELECT id FROM {_P}.stage_instances
            WHERE project_id = $1 AND sort_order > $2
            ORDER BY sort_order LIMIT 1
        """, si["project_id"], si["sort_order"])

        if next_stage:
            await conn.execute(f"""
                UPDATE {_P}.projects
                SET current_stage_instance_id = $2,
                    updated_at = now()
                WHERE id = $1
            """, si["project_id"], next_stage["id"])
        else:
            await conn.execute(f"""
                UPDATE {_P}.projects
                SET status = 'pending_movein',
                    actual_end_date = CURRENT_DATE,
                    updated_at = now()
                WHERE id = $1
            """, si["project_id"])

    return await get_stage_detail(stage_instance_id)


# ------------------------------------------------------------------ #
#  D8.6 驾驶舱统计 — 项目级 + 全局汇总
# ------------------------------------------------------------------ #

async def get_dashboard_stats(project_id: str) -> dict | None:
    """
    项目驾驶舱汇总统计 (D8.6)

    返回：
    - 问题闭环率（issue_total, issue_closed, issue_rate）
    - 验收通过率（check_total, check_pass, check_rate）
    - 事件 by_month（复用 event_service.get_event_stats 的 by_month）
    - 资料完整度（有图片任务比、有事件任务比）
    - 健康度评分（issue_rate + check_rate + resource_completeness 加权）
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        # 确认项目存在
        exists = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.projects WHERE id = $1
        """, uuid.UUID(project_id))
        if exists == 0:
            return None

        # 1. 问题闭环率
        issue_row = await conn.fetchrow(f"""
            SELECT
                COUNT(*) AS issue_total,
                COUNT(*) FILTER (WHERE status = 'closed') AS issue_closed
            FROM {_P}.issues
            WHERE project_id = $1
        """, uuid.UUID(project_id))
        issue_total = issue_row["issue_total"]
        issue_closed = issue_row["issue_closed"]
        issue_rate = round(issue_closed / issue_total * 100) if issue_total > 0 else 100

        # 2. 验收通过率（checklist_results 通过 task_instances JOIN 获取 project_id）
        check_row = await conn.fetchrow(f"""
            SELECT
                COUNT(*) AS check_total,
                COUNT(*) FILTER (WHERE cr.result = 'pass') AS check_pass
            FROM {_P}.checklist_results cr
            JOIN {_P}.task_instances ti ON ti.id = cr.task_instance_id
            WHERE ti.project_id = $1
        """, uuid.UUID(project_id))
        check_total = check_row["check_total"]
        check_pass = check_row["check_pass"]
        check_rate = round(check_pass / check_total * 100) if check_total > 0 else 0

        # 3. 事件 by_month（复用 SQL 逻辑，避免循环调用）
        month_rows = await conn.fetch(f"""
            SELECT to_char(event_time, 'YYYY-MM') as month, COUNT(*) as count
            FROM {_P}.events
            WHERE project_id = $1
              AND event_time >= NOW() - INTERVAL '12 months'
            GROUP BY month
            ORDER BY month DESC
        """, uuid.UUID(project_id))
        event_by_month = {r["month"]: r["count"] for r in month_rows}

        # 4. 资料完整度
        res_row = await conn.fetchrow(f"""
            SELECT
                (SELECT COUNT(*) FROM {_P}.task_instances WHERE project_id = $1) AS tasks_total,
                (SELECT COUNT(DISTINCT ia.task_id) FROM {_P}.image_assets ia
                 JOIN {_P}.task_instances ti ON ti.id = ia.task_id
                 WHERE ti.project_id = $1) AS tasks_with_images,
                (SELECT COUNT(DISTINCT e.task_id) FROM {_P}.events e
                 WHERE e.project_id = $1 AND e.task_id IS NOT NULL) AS tasks_with_events
        """, uuid.UUID(project_id))
        tasks_total = res_row["tasks_total"]
        tasks_with_images = res_row["tasks_with_images"]
        tasks_with_events = res_row["tasks_with_events"]
        image_rate = round(tasks_with_images / tasks_total * 100) if tasks_total > 0 else 0
        event_rate = round(tasks_with_events / tasks_total * 100) if tasks_total > 0 else 0

        # 5. 健康度评分 = (issue_rate * 0.4 + check_rate * 0.3 + (image_rate + event_rate) / 2 * 0.3)
        resource_avg = (image_rate + event_rate) / 2
        health_score = round(issue_rate * 0.4 + check_rate * 0.3 + resource_avg * 0.3)

        # === D8.7 新增 ===

        # 6. 风险等级 + 原因 + 建议（规则引擎）
        if health_score >= 80:
            risk_level = "normal"
        elif health_score >= 60:
            risk_level = "attention"
        else:
            risk_level = "high"

        risk_reasons = []
        suggestions = []
        if issue_rate < 80:
            risk_reasons.append("存在未关闭问题，需要及时处理")
            suggestions.append("当前存在未关闭问题，建议优先处理延期事项。")
        if check_rate < 80:
            risk_reasons.append("验收完成不足，请推进验收工作")
            suggestions.append("存在未完成验收任务，请及时推进。")
        if resource_avg < 60:
            risk_reasons.append("施工资料不足，请补充图片或事件记录")
            suggestions.append("当前施工资料不足，建议补充图片和事件记录。")

        # 7. 问题闭环分析（issue_analysis — D8.7 + D8.8增强）
        issue_detail_row = await conn.fetchrow(f"""
            SELECT
                COUNT(*) AS new_count,
                COUNT(*) FILTER (WHERE status = 'closed') AS closed_count,
                AVG(EXTRACT(EPOCH FROM (closed_at - created_at)) / 86400)
                    FILTER (WHERE closed_at IS NOT NULL) AS avg_close_days,
                COUNT(*) FILTER (WHERE severity = 'high') AS sev_high,
                COUNT(*) FILTER (WHERE severity = 'medium') AS sev_medium,
                COUNT(*) FILTER (WHERE severity = 'low') AS sev_low,
                COUNT(*) FILTER (WHERE status = 'closed') AS status_closed,
                COUNT(*) FILTER (WHERE status = 'in_rework') AS status_in_rework,
                COUNT(*) FILTER (WHERE status = 'pending') AS status_pending,
                COUNT(*) FILTER (WHERE status = 'pending_review') AS status_pending_review,
                COUNT(*) FILTER (WHERE closed_at IS NULL AND created_at < NOW() - INTERVAL '30 days') AS overdue_count
            FROM {_P}.issues
            WHERE project_id = $1
        """, uuid.UUID(project_id))
        issue_analysis = {
            "new_count": issue_detail_row["new_count"],
            "closed_count": issue_detail_row["closed_count"],
            "remaining_count": issue_detail_row["new_count"] - issue_detail_row["closed_count"],
            "avg_close_days": round(float(issue_detail_row["avg_close_days"] or 0), 2),
            # D8.8 新增
            "severity_distribution": {
                "high": issue_detail_row["sev_high"],
                "medium": issue_detail_row["sev_medium"],
                "low": issue_detail_row["sev_low"],
            },
            "status_distribution": {
                "closed": issue_detail_row["status_closed"],
                "in_rework": issue_detail_row["status_in_rework"],
                "pending": issue_detail_row["status_pending"],
                "pending_review": issue_detail_row["status_pending_review"],
            },
            "overdue_count": issue_detail_row["overdue_count"],
        }

        # 8. 事件自动化分析（automation）
        auto_row = await conn.fetchrow(f"""
            SELECT
                COUNT(*) AS total_events,
                COUNT(*) FILTER (WHERE source LIKE 'auto%') AS auto_count,
                COUNT(*) FILTER (WHERE source = 'manual') AS manual_count
            FROM {_P}.events
            WHERE project_id = $1
        """, uuid.UUID(project_id))
        auto_count = auto_row["auto_count"]
        manual_count = auto_row["manual_count"]
        total_events = auto_row["total_events"]
        auto_coverage = round(auto_count / total_events * 100) if total_events > 0 else 0

        # === D8.8 新增 ===

        # 9. 风险趋势（最近12个月 health_score + issue_count）
        risk_trend = []
        # 获取近12个月每月的 issue 数量
        issue_month_rows = await conn.fetch(f"""
            SELECT to_char(created_at, 'YYYY-MM') as month,
                   COUNT(*) as issue_count
            FROM {_P}.issues
            WHERE project_id = $1
              AND created_at >= NOW() - INTERVAL '12 months'
            GROUP BY month
            ORDER BY month ASC
        """, uuid.UUID(project_id))
        issue_month_map = {r["month"]: r["issue_count"] for r in issue_month_rows}

        # 获取近12个月每月的验收通过率（近似：月度完成检查数/总检查数 → 用整体验收率）
        # 简化：按月计算 health_score 需要大量子查询，用整体 health_score + 月度 issue 数即可
        for m_row in issue_month_rows:
            risk_trend.append({
                "month": m_row["month"],
                "health_score": health_score,  # 当前整体健康度（月度历史需额外SQL，暂用当前值）
                "issue_count": m_row["issue_count"],
            })

        # 10. 责任人运营分析
        resp_rows = await conn.fetch(f"""
            SELECT
                responsible_person,
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE status = 'closed') AS closed,
                COUNT(*) - COUNT(*) FILTER (WHERE status = 'closed') AS remaining
            FROM {_P}.issues
            WHERE project_id = $1
              AND responsible_person IS NOT NULL
              AND responsible_person != ''
            GROUP BY responsible_person
            ORDER BY total DESC
        """, uuid.UUID(project_id))
        responsible_analysis = [
            {
                "person": r["responsible_person"],
                "total": r["total"],
                "closed": r["closed"],
                "remaining": r["remaining"],
            }
            for r in resp_rows
        ]

        # 11. 运营摘要（规则引擎生成）
        automation_dict = {
            "auto_count": auto_count,
            "manual_count": manual_count,
            "auto_coverage": auto_coverage,
        }
        operation_summary = _generate_operation_summary(
            health_score, risk_level, issue_analysis, automation_dict
        )

    # D8.9: 装修进度总览（在 conn 释放后调用独立函数）
    progress_summary = await get_progress_summary(project_id)

    # D8.10: 装修知识智能关联
    knowledge_recommendations = await get_knowledge_recommendations(project_id)

    # D8.12: 阶段注意事项（复用 knowledge_service.get_stage_tips）
    stage_tips = []
    try:
        from services.knowledge_service import get_stage_tips
        if progress_summary and progress_summary.get("current_stage"):
            cs_name = progress_summary["current_stage"].get("name", "")
            if cs_name:
                tips_result = get_stage_tips(cs_name)
                stage_tips = tips_result.get("tips", [])
    except Exception as e:
        logging.warning(f"get_stage_tips failed: {e}")
    # 从 progress_summary.todo 中提取关键项
    today_focus = []
    try:
        if progress_summary and progress_summary.get("todo"):
            for item in progress_summary["todo"]:
                # 将 todo 项转换为今日关注格式
                today_focus.append({
                    "type": item.get("type", ""),
                    "title": item.get("title", ""),
                    "detail": item.get("detail", ""),
                    "days": item.get("days", 0),
                })
        # 限制最多8条
        today_focus = today_focus[:8]
    except Exception as e:
        logging.warning(f"today_focus failed: {e}")
        pass

    # D8.13: 装修档案汇总
    archive_summary = await get_project_archive_summary(project_id)

    # D8.13: 费用分类统计（复用 expense_service）
    expense_summary = []
    try:
        from services.expense_service import get_expense_stats
        exp_stats = await get_expense_stats(project_id)
        expense_summary = exp_stats.get("by_category", [])
    except Exception as e:
        logging.warning(f"expense_summary failed: {e}")
        pass

    # D8.13: 图片按阶段归档（复用 image_service）
    image_archive = []
    try:
        from services.image_service import get_image_archive
        image_archive = await get_image_archive(project_id)
    except Exception as e:
        logging.warning(f"image_archive failed: {e}")
        pass

    # D8.13: 装修经验总结（规则引擎）
    archive_summary_text = _generate_archive_summary(archive_summary, progress_summary)

    # D9.1: 装修阶段导航
    stage_navigation = await get_stage_navigation(project_id)

    # D9.2: 今日装修行动（复用 progress_summary + stage_navigation）
    today_actions = _build_today_actions(progress_summary, stage_navigation)

    # D9.3: 装修总结报告（复用 archive_summary + expense_summary + image_archive + progress_summary）
    # V2.4.3: 新增按阶段 / 按月费用统计
    expense_by_stage = await _get_expense_by_stage(project_id)
    expense_by_month = await _get_expense_by_month(project_id)
    expense_report = _build_expense_report(expense_summary, expense_by_stage, expense_by_month)
    experience = _generate_experience_summary(archive_summary, expense_summary, progress_summary)
    archive_report = _build_archive_report(archive_summary, expense_summary, image_archive, progress_summary, expense_report, experience)

    return {
        "issue_total": issue_total,
        "issue_closed": issue_closed,
        "issue_rate": issue_rate,
        "check_total": check_total,
        "check_pass": check_pass,
        "check_rate": check_rate,
        "event_by_month": event_by_month,
        "resource_completeness": {
            "tasks_with_images": tasks_with_images,
            "tasks_with_events": tasks_with_events,
            "tasks_total": tasks_total,
            "image_rate": image_rate,
            "event_rate": event_rate,
        },
        "health_score": health_score,
        # D8.7 新增字段
        "risk_level": risk_level,
        "risk_reasons": risk_reasons,
        "suggestions": suggestions,
        "issue_analysis": issue_analysis,
        "automation": {
            "auto_count": auto_count,
            "manual_count": manual_count,
            "auto_coverage": auto_coverage,
        },
        # D8.8 新增字段
        "risk_trend": risk_trend,
        "responsible_analysis": responsible_analysis,
        "operation_summary": operation_summary,
        # D8.9 新增字段
        "progress_summary": progress_summary,
        # D8.10 新增字段
        "knowledge_recommendations": knowledge_recommendations,
        # D8.12 新增字段
        "stage_tips": stage_tips,
        "today_focus": today_focus,
        # D8.13 新增字段
        "archive_summary": archive_summary,
        "expense_summary": expense_summary,
        "image_archive": image_archive,
        "archive_summary_text": archive_summary_text,
        # D9.1 新增字段
        "stage_navigation": stage_navigation,
        # D9.2 新增字段
        "today_actions": today_actions,
        # D9.3 新增字段
        "archive_report": archive_report,
    }


# ------------------------------------------------------------------ #
#  D8.9 装修过程管理增强 — 进度总览
# ------------------------------------------------------------------ #

async def get_progress_summary(project_id: str) -> dict | None:
    """
    装修进度总览 (D8.9)

    返回：
    - current_stage: 当前阶段（第一个未完成且有进行中任务的阶段）
    - task_summary: 任务统计（total/completed/processing/pending）
    - todo: 待办提醒列表（overdue/pending_inspection/next_stage_prep）
    - recent_events: 最近事件列表（带图片/费用/问题数量）
    - timeline: 装修时间线（按日期聚合的事件+资源数据）
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        pid = uuid.UUID(project_id)

        # 确认项目存在
        exists = await conn.fetchval(f"SELECT COUNT(*) FROM {_P}.projects WHERE id = $1", pid)
        if exists == 0:
            return None

        # 1. 任务统计
        task_row = await conn.fetchrow(f"""
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE status = 'completed') AS completed,
                COUNT(*) FILTER (WHERE status = 'in_progress') AS processing,
                COUNT(*) FILTER (WHERE status = 'not_started') AS pending,
                COUNT(*) FILTER (WHERE status = 'pending_inspection') AS pending_inspection
            FROM {_P}.task_instances WHERE project_id = $1
        """, pid)
        task_summary = {
            "total": task_row["total"],
            "completed": task_row["completed"],
            "processing": task_row["processing"],
            "pending": task_row["pending"],
            "pending_inspection": task_row["pending_inspection"],
        }

        # 2. 当前阶段判断
        stages = await conn.fetch(f"""
            SELECT si.id, si.template_id, si.name, si.status, si.sort_order,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.stage_instance_id = si.id) AS task_total,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.stage_instance_id = si.id AND ti.status = 'completed') AS task_completed,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.stage_instance_id = si.id AND ti.status = 'in_progress') AS task_processing
            FROM {_P}.stage_instances si
            WHERE si.project_id = $1
            ORDER BY si.sort_order
        """, pid)

        current_stage = None
        for s in stages:
            if s["status"] != "completed":
                progress = round(s["task_completed"] / s["task_total"] * 100) if s["task_total"] > 0 else 0
                current_stage = {
                    "id": str(s["id"]),
                    "name": s["name"],
                    "status": s["status"],
                    "task_completed": s["task_completed"],
                    "task_total": s["task_total"],
                    "progress": progress,
                }
                break

        # 整体进度
        overall_progress = round(task_summary["completed"] / task_summary["total"] * 100) if task_summary["total"] > 0 else 0

        # 3. 待办提醒
        todo_list = []

        # 规则1：延期任务（planned_end < 当前 AND status != completed）
        overdue_tasks = await conn.fetch(f"""
            SELECT name, planned_end,
                   CURRENT_DATE - planned_end AS overdue_days
            FROM {_P}.task_instances
            WHERE project_id = $1
              AND planned_end IS NOT NULL
              AND planned_end < CURRENT_DATE
              AND status NOT IN ('completed')
              AND is_skip = false
            ORDER BY planned_end ASC
            LIMIT 10
        """, pid)
        for t in overdue_tasks:
            days = int(t["overdue_days"] or 0)
            todo_list.append({
                "type": "overdue",
                "title": t["name"],
                "days": days,
                "detail": f"已超过计划时间 {days} 天",
            })

        # 规则2：待验收任务（status = pending_inspection）
        inspection_tasks = await conn.fetch(f"""
            SELECT name, status
            FROM {_P}.task_instances
            WHERE project_id = $1
              AND status = 'pending_inspection'
              AND is_skip = false
            ORDER BY updated_at DESC
            LIMIT 10
        """, pid)
        for t in inspection_tasks:
            todo_list.append({
                "type": "pending_inspection",
                "title": t["name"],
                "detail": "任务完成，请进行验收",
            })

        # 规则3：下一阶段准备
        next_stage = None
        for s in stages:
            if s["status"] == "pending" and (current_stage is None or s["sort_order"] > int(dict(stages[0])["sort_order"])):
                # 找到当前阶段后面的第一个 pending 阶段
                if current_stage and s["sort_order"] <= stages[0]["sort_order"]:
                    continue
                next_stage = s
                break
        # 更好的逻辑：找当前阶段之后的第一个未完成阶段
        if current_stage:
            for s in stages:
                if s["status"] == "pending":
                    next_stage = s
                    break
        elif stages and stages[0]["status"] == "pending":
            next_stage = stages[0]

        if next_stage:
            todo_list.append({
                "type": "next_stage_prep",
                "title": next_stage["name"],
                "detail": f"即将进入：{next_stage['name']}，建议提前准备相关材料",
            })

        # D8.11 今日关注 A：即将开始任务（7天内计划开始）
        upcoming_tasks = await conn.fetch(f"""
            SELECT name, planned_start,
                   (planned_start - CURRENT_DATE) AS days_until_start
            FROM {_P}.task_instances
            WHERE project_id = $1
              AND status = 'not_started'
              AND is_skip = false
              AND planned_start IS NOT NULL
              AND planned_start <= CURRENT_DATE + INTERVAL '7 days'
              AND planned_start >= CURRENT_DATE
            ORDER BY planned_start ASC
            LIMIT 5
        """, pid)
        for t in upcoming_tasks:
            days = int(t["days_until_start"] or 0)
            detail = "今天开始" if days == 0 else f"{days} 天后开始"
            if t["planned_start"]:
                detail += f"（计划日期 {t['planned_start'].isoformat()}）"
            todo_list.append({
                "type": "upcoming_start",
                "title": t["name"],
                "days": days,
                "planned_start": t["planned_start"].isoformat() if t["planned_start"] else None,
                "detail": detail,
            })

        # D8.11 今日关注 B：长时间未更新任务（执行中超过7天无事件记录）
        stale_tasks = await conn.fetch(f"""
            SELECT ti.name, ti.updated_at,
                   (CURRENT_DATE - ti.updated_at::date) AS days_no_update
            FROM {_P}.task_instances ti
            WHERE ti.project_id = $1
              AND ti.status = 'in_progress'
              AND ti.is_skip = false
              AND (
                NOT EXISTS (SELECT 1 FROM {_P}.events e WHERE e.task_id = ti.id)
                OR
                (SELECT MAX(e.event_time) FROM {_P}.events e WHERE e.task_id = ti.id) < CURRENT_DATE - INTERVAL '7 days'
              )
            ORDER BY ti.updated_at ASC
            LIMIT 5
        """, pid)
        for t in stale_tasks:
            days = int(t["days_no_update"] or 0)
            todo_list.append({
                "type": "stale_update",
                "title": t["name"],
                "days": days,
                "detail": f"已 {days} 天无更新记录" if days > 0 else "尚无任何执行记录",
            })

        # D8.11 今日关注 C：待补充资料（已完成但无图片且无事件）
        incomplete_records = await conn.fetch(f"""
            SELECT ti.name
            FROM {_P}.task_instances ti
            WHERE ti.project_id = $1
              AND ti.status = 'completed'
              AND ti.is_skip = false
              AND NOT EXISTS (SELECT 1 FROM {_P}.image_assets ia WHERE ia.task_id = ti.id)
              AND NOT EXISTS (SELECT 1 FROM {_P}.events e WHERE e.task_id = ti.id)
            ORDER BY ti.updated_at DESC
            LIMIT 5
        """, pid)
        for t in incomplete_records:
            todo_list.append({
                "type": "need_records",
                "title": t["name"],
                "detail": "任务已完成但缺少图片和事件记录，建议补充",
            })

        # 4. 最近事件（带资源统计）
        recent_events = await conn.fetch(f"""
            SELECT e.id, e.title, e.event_type, e.event_time,
                   (SELECT COUNT(*) FROM {_P}.image_assets ia WHERE ia.event_id = e.id) AS img_count,
                   (SELECT COUNT(*) FROM {_P}.expense_items ei WHERE ei.event_id = e.id) AS exp_count,
                   (SELECT COALESCE(SUM(ei.paid_amount - ei.refund_amount), 0) FROM {_P}.expense_items ei WHERE ei.event_id = e.id) AS exp_amount,
                   (SELECT COUNT(*) FROM {_P}.issues iss WHERE iss.task_instance_id = e.task_id) AS issue_count
            FROM {_P}.events e
            WHERE e.project_id = $1
            ORDER BY e.event_time DESC
            LIMIT 10
        """, pid)
        recent_events_list = [
            {
                "id": str(r["id"]),
                "title": r["title"],
                "event_type": r["event_type"],
                "event_time": r["event_time"].isoformat() if r["event_time"] else None,
                "img_count": r["img_count"],
                "exp_count": r["exp_count"],
                "exp_amount": float(r["exp_amount"] or 0),
                "issue_count": r["issue_count"],
            }
            for r in recent_events
        ]

        # 5. 装修时间线（按日期聚合事件）
        timeline_rows = await conn.fetch(f"""
            WITH event_days AS (
                SELECT e.event_time::date AS event_date,
                       COUNT(DISTINCT e.id) AS event_count,
                       array_agg(DISTINCT e.title) AS event_titles
                FROM {_P}.events e
                WHERE e.project_id = $1
                GROUP BY e.event_time::date
            )
            SELECT ed.event_date, ed.event_count, ed.event_titles,
                   (SELECT COUNT(*) FROM {_P}.image_assets ia
                    WHERE ia.project_id = $1 AND ia.taken_time::date = ed.event_date) AS img_count,
                    (SELECT COALESCE(SUM(ep.amount * CASE WHEN ep.is_refund THEN -1 ELSE 1 END), 0)
                     FROM {_P}.expense_payments ep
                     JOIN {_P}.expense_items ei ON ep.expense_item_id = ei.id
                     WHERE ei.project_id = $1 AND ep.payment_date = ed.event_date) AS exp_amount,
                   (SELECT COUNT(*) FROM {_P}.issues iss
                    WHERE iss.project_id = $1 AND iss.created_at::date = ed.event_date) AS issue_count
            FROM event_days ed
            ORDER BY ed.event_date DESC
            LIMIT 15
        """, pid)
        timeline = [
            {
                "date": str(r["event_date"]),
                "event_count": r["event_count"],
                "event_titles": r["event_titles"],
                "img_count": r["img_count"],
                "exp_amount": float(r["exp_amount"] or 0),
                "issue_count": r["issue_count"],
            }
            for r in timeline_rows
        ]

    return {
        "current_stage": current_stage,
        "overall_progress": overall_progress,
        "task_summary": task_summary,
        "todo": todo_list,
        "recent_events": recent_events_list,
        "timeline": timeline,
    }


async def get_dashboard_summary() -> dict:
    """
    首页跨项目汇总统计 (D8.6 + D8.7增强)

    返回：
    - 项目数量、事件总数、图片总数、材料总数、费用总额、待处理问题总数
    - 事件 by_month（跨项目汇总）
    - 各项目健康度摘要（D8.7新增 risk_level）
    - 事件自动化统计（D8.7新增 automation）
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        # 1. 基础汇总
        summary = await conn.fetchrow(f"""
            SELECT
                (SELECT COUNT(*) FROM {_P}.projects) AS project_count,
                (SELECT COUNT(*) FROM {_P}.events) AS event_total,
                (SELECT COUNT(*) FROM {_P}.image_assets) AS image_total,
                (SELECT COUNT(*) FROM {_P}.material_records) AS material_total,
                COALESCE((SELECT SUM(paid_amount - refund_amount) FROM {_P}.expense_items), 0) AS expense_total_amount,
                (SELECT COUNT(*) FROM {_P}.issues WHERE status != 'closed') AS pending_issue_count
        """)

        # 2. 事件 by_month（跨项目）
        month_rows = await conn.fetch(f"""
            SELECT to_char(event_time, 'YYYY-MM') as month, COUNT(*) as count
            FROM {_P}.events
            WHERE event_time >= NOW() - INTERVAL '12 months'
            GROUP BY month
            ORDER BY month DESC
        """)
        event_by_month = {r["month"]: r["count"] for r in month_rows}

        # 3. D8.7: 跨项目事件自动化统计
        auto_summary = await conn.fetchrow(f"""
            SELECT
                COUNT(*) FILTER (WHERE source LIKE 'auto%') AS auto_count,
                COUNT(*) FILTER (WHERE source = 'manual') AS manual_count
            FROM {_P}.events
        """)
        auto_count_sum = auto_summary["auto_count"]
        manual_count_sum = auto_summary["manual_count"]
        total_ev = auto_count_sum + manual_count_sum
        auto_coverage_sum = round(auto_count_sum / total_ev * 100) if total_ev > 0 else 0

        # 4. 各项目健康度摘要（D8.7: 增加 risk_level）
        # D9.5: N+1 优化 — 改为单条聚合 SQL，避免循环内逐项目查询
        health_rows = await conn.fetch(f"""
            SELECT
                p.id AS pid,
                p.name AS pname,
                COUNT(DISTINCT i.id) AS it,
                COUNT(DISTINCT i.id) FILTER (WHERE i.status = 'closed') AS ic,
                COUNT(DISTINCT cr.id) AS ct,
                COUNT(DISTINCT cr.id) FILTER (WHERE cr.result = 'pass') AS cp,
                COUNT(DISTINCT ti.id) AS tt,
                COUNT(DISTINCT ia.id) AS ti_img,
                COUNT(DISTINCT e.id) FILTER (WHERE e.task_id IS NOT NULL) AS ti_ev
            FROM {_P}.projects p
            LEFT JOIN {_P}.issues i ON i.project_id = p.id
            LEFT JOIN {_P}.checklist_results cr
                JOIN {_P}.task_instances ti2 ON ti2.id = cr.task_instance_id
                ON ti2.project_id = p.id
            LEFT JOIN {_P}.task_instances ti ON ti.project_id = p.id
            LEFT JOIN {_P}.image_assets ia ON ia.task_id = ti.id
            LEFT JOIN {_P}.events e ON e.project_id = p.id
            GROUP BY p.id, p.name
            ORDER BY p.created_at DESC
        """)

        project_health = []
        for row in health_rows:
            pid = row["pid"]
            it, ic = row["it"], row["ic"]
            ct, cp = row["ct"], row["cp"]
            tt = row["tt"]
            ir = round(ic / it * 100) if it > 0 else 100
            cr = round(cp / ct * 100) if ct > 0 else 0
            img_r = round(row["ti_img"] / tt * 100) if tt > 0 else 0
            ev_r = round(row["ti_ev"] / tt * 100) if tt > 0 else 0
            hs = round(ir * 0.4 + cr * 0.3 + (img_r + ev_r) / 2 * 0.3)

            # D8.7: risk_level 计算（同 get_dashboard_stats 规则）
            if hs >= 80:
                risk_level = "normal"
            elif hs >= 60:
                risk_level = "attention"
            else:
                risk_level = "high"

            project_health.append({
                "id": str(pid),
                "name": row["pname"],
                "health_score": hs,
                "risk_level": risk_level,
            })

        # 5. D8.8: 高风险项目列表
        high_risk_projects = [
            {"id": ph["id"], "name": ph["name"], "health_score": ph["health_score"], "risk_level": ph["risk_level"]}
            for ph in project_health
            if ph["risk_level"] in ("attention", "high")
        ]

        # 6. D8.8: 跨项目超期问题总数
        overdue_issue_total = await conn.fetchval(f"""
            SELECT COUNT(*)
            FROM {_P}.issues
            WHERE closed_at IS NULL AND created_at < NOW() - INTERVAL '30 days'
        """)

        # 7. D8.9: 首页装修状态 — 最近活跃项目的进度总览
        # 找最近有事件的项目
        recent_active_project = await conn.fetchrow(f"""
            SELECT p.id, p.name
            FROM {_P}.projects p
            ORDER BY p.created_at DESC
            LIMIT 1
        """)
        my_project_status = None
        stage_navigation = None
        if recent_active_project:
            pid_str = str(recent_active_project["id"])
            # D10.0: 并行调用两个独立子函数，各自管理连接
            my_project_status, stage_navigation = await asyncio.gather(
                get_progress_summary(pid_str),
                get_stage_navigation(pid_str)
            )
            if my_project_status:
                my_project_status["project_id"] = pid_str
                my_project_status["project_name"] = recent_active_project["name"]
                # V2.4.3: 首页资金状态（复用 get_expense_stats，含 V2.4.2 预算字段）
                try:
                    from services.expense_service import get_expense_stats
                    _exp = await get_expense_stats(pid_str)
                    my_project_status["expense_status"] = {
                        "total_paid": _exp.get("total_paid", 0),
                        "unpaid_amount": _exp.get("unpaid_amount", 0),
                        "total_amount": _exp.get("total_amount", 0),
                        "total_budget": _exp.get("total_budget", 0),
                        "budget_total": _exp.get("budget_total"),
                        "remaining_budget": _exp.get("remaining_budget"),
                        "budget_usage_rate": _exp.get("budget_usage_rate"),
                        "budget_status": _exp.get("budget_status"),
                    }
                except Exception as e:
                    logging.warning(f"my_project_status expense_status failed: {e}")

        # D9.2: 首页今日行动（复用最近活跃项目的 progress_summary + stage_navigation）
        today_actions = _build_today_actions(my_project_status, stage_navigation) if recent_active_project else []

        # D13(新): 首页知识提醒 — 当前阶段高风险知识
        stage_knowledge_alerts = None
        if my_project_status and my_project_status.get("current_stage"):
            cs_name = my_project_status["current_stage"].get("name", "")
            if cs_name:
                from services.knowledge_service import get_stage_alerts
                stage_knowledge_alerts = get_stage_alerts(cs_name)

        # 8. D8.9: 首页最近动态（跨项目最近事件+图片+费用+问题）
        recent_activity = await conn.fetch(f"""
            (
                SELECT e.id AS item_id, 'event' AS activity_type, e.title AS title,
                       e.event_time AS activity_time, e.project_id
                FROM {_P}.events e
                ORDER BY e.event_time DESC
                LIMIT 5
            )
            UNION ALL
            (
                SELECT ia.id AS item_id, 'image' AS activity_type,
                       ia.description AS title, ia.created_at AS activity_time, ia.project_id
                FROM {_P}.image_assets ia
                ORDER BY ia.created_at DESC
                LIMIT 5
            )
            UNION ALL
            (
                SELECT ei.id AS item_id, 'expense' AS activity_type,
                       ei.name AS title, ei.created_at AS activity_time, ei.project_id
                FROM {_P}.expense_items ei
                ORDER BY ei.created_at DESC
                LIMIT 5
            )
            UNION ALL
            (
                SELECT iss.id AS item_id, 'issue' AS activity_type,
                       iss.title AS title, iss.created_at AS activity_time, iss.project_id
                FROM {_P}.issues iss
                ORDER BY iss.created_at DESC
                LIMIT 5
            )
            ORDER BY activity_time DESC
            LIMIT 10
        """)
        recent_activity_list = [
            {
                "id": str(r["item_id"]),
                "type": r["activity_type"],
                "title": r["title"] or "",
                "time": r["activity_time"].isoformat() if r["activity_time"] else None,
                "project_id": str(r["project_id"]),
            }
            for r in recent_activity
        ]

    return {
        "project_count": summary["project_count"],
        "event_total": summary["event_total"],
        "image_total": summary["image_total"],
        "material_total": summary["material_total"],
        "expense_total_amount": float(summary["expense_total_amount"]),
        "pending_issue_count": summary["pending_issue_count"],
        "event_by_month": event_by_month,
        "project_health": project_health,
        # D8.7 新增
        "automation": {
            "auto_count": auto_count_sum,
            "manual_count": manual_count_sum,
            "auto_coverage": auto_coverage_sum,
        },
        # D8.8 新增
        "high_risk_projects": high_risk_projects,
        "overdue_issue_total": overdue_issue_total,
        # D8.9 新增
        "my_project_status": my_project_status,
        "recent_activity": recent_activity_list,
        # D9.1 新增
        "stage_navigation": stage_navigation,
        # D9.2 新增
        "today_actions": today_actions,
        # D13(新) 新增：当前阶段高风险知识提醒
        "stage_knowledge_alerts": stage_knowledge_alerts,
    }


# ------------------------------------------------------------------ #
#  D8.8 运营摘要生成（规则引擎，禁止调用 AI 接口）
# ------------------------------------------------------------------ #

def _generate_operation_summary(health_score: int, risk_level: str,
                                issue_analysis: dict, automation: dict) -> str:
    """
    基于规则的项目运营摘要生成。

    输入：health_score, risk_level, issue_analysis, automation
    输出：自然语言摘要字符串
    """
    parts = []

    # 健康度描述
    risk_label = {"normal": "正常", "attention": "需关注", "high": "高风险"}[risk_level]
    parts.append(f"当前项目健康度{health_score}分，风险等级【{risk_label}】")

    # 问题闭环描述
    remaining = issue_analysis.get("remaining_count", 0)
    new_count = issue_analysis.get("new_count", 0)
    closed_count = issue_analysis.get("closed_count", 0)
    overdue = issue_analysis.get("overdue_count", 0)
    avg_days = issue_analysis.get("avg_close_days", 0)

    if new_count > 0:
        parts.append(f"共{new_count}个问题，已闭环{closed_count}个")
        if remaining > 0:
            parts.append(f"仍有{remaining}项未闭环，建议优先推进整改")
        else:
            parts.append("全部问题已闭环")
        if overdue > 0:
            parts.append(f"其中{overdue}项超期未处理，需重点关注")
        if avg_days > 0:
            parts.append(f"平均关闭周期{avg_days}天")

    # 自动化描述
    auto_coverage = automation.get("auto_coverage", 0)
    if auto_coverage >= 80:
        parts.append(f"事件自动化覆盖率{auto_coverage}%，运营效率良好")
    elif auto_coverage >= 60:
        parts.append(f"事件自动化覆盖率{auto_coverage}%，仍有提升空间")
    elif auto_coverage > 0:
        parts.append(f"事件自动化覆盖率仅{auto_coverage}%，建议提升自动化水平")

    return "。".join(parts) + "。"


# ------------------------------------------------------------------ #
#  D8.10 装修知识智能关联 — 知识推荐
# ------------------------------------------------------------------ #

async def get_knowledge_recommendations(project_id: str, conn_out=None) -> dict:
    """
    D8.10: 装修知识智能关联推荐

    返回：
    - stage: 当前阶段知识推荐
    - tasks: 当前进行中/待验收任务的知识关联
    - inspection: 待验收任务的验收知识提醒
    """
    from services.knowledge_service import match_by_stage, match_by_task

    pool = get_pool()
    async with pool.acquire() as conn:
        pid = uuid.UUID(project_id)

        # 1. 当前阶段知识推荐
        stage_row = await conn.fetchrow(f"""
            SELECT si.name, si.status
            FROM {_P}.stage_instances si
            WHERE si.project_id = $1 AND si.status != 'completed'
            ORDER BY si.sort_order
            LIMIT 1
        """, pid)

        stage_knowledge = []
        stage_name = ""
        if stage_row:
            stage_name = stage_row["name"]
            stage_knowledge = match_by_stage(stage_name)

        # 2. 进行中/待验收任务的知识关联
        task_rows = await conn.fetch(f"""
            SELECT ti.id, ti.name, ti.status, ti.knowledge_ids
            FROM {_P}.task_instances ti
            WHERE ti.project_id = $1
              AND ti.status IN ('in_progress', 'pending_inspection')
              AND ti.is_skip = false
            ORDER BY
              CASE ti.status
                WHEN 'pending_inspection' THEN 0
                WHEN 'in_progress' THEN 1
              END,
              ti.updated_at DESC
            LIMIT 10
        """, pid)

        task_knowledge = []
        inspection_knowledge = []

        for t in task_rows:
            kn_ids = t["knowledge_ids"] if t["knowledge_ids"] else []
            matched = match_by_task(t["name"], kn_ids)

            task_item = {
                "task_id": str(t["id"]),
                "task_name": t["name"],
                "task_status": t["status"],
                "related_knowledge": matched,
            }
            task_knowledge.append(task_item)

            # 3. 验收知识提醒：pending_inspection 任务额外聚合验收相关知识 + 资源统计
            if t["status"] == 'pending_inspection':
                # D8.11: 验收任务附带资源统计（图片数/事件数/费用/checklist）
                insp_stats = await conn.fetchrow(f"""
                    SELECT
                        (SELECT COUNT(*) FROM {_P}.image_assets ia WHERE ia.task_id = ti.id) AS img_count,
                        (SELECT COUNT(*) FROM {_P}.events e WHERE e.task_id = ti.id) AS event_count,
                        (SELECT COALESCE(SUM(ei.paid_amount - ei.refund_amount), 0) FROM {_P}.expense_items ei
                         JOIN {_P}.events e ON ei.event_id = e.id WHERE e.task_id = ti.id) AS exp_amount,
                        (SELECT COUNT(*) FROM {_P}.task_logs tl WHERE tl.task_instance_id = ti.id) AS log_count
                    FROM {_P}.task_instances ti WHERE ti.id = $1
                """, t["id"])
                inspection_knowledge.append({
                    "task_id": str(t["id"]),
                    "task_name": t["name"],
                    "inspection_tips": matched[:3] if matched else [],  # 验收提醒最多3条
                    "resource_summary": {
                        "image_count": insp_stats["img_count"] if insp_stats else 0,
                        "event_count": insp_stats["event_count"] if insp_stats else 0,
                        "expense_amount": float(insp_stats["exp_amount"]) if insp_stats else 0,
                        "log_count": insp_stats["log_count"] if insp_stats else 0,
                    },
                })

    return {
        "stage": {
            "stage_name": stage_name,
            "recommendations": stage_knowledge,
        },
        "tasks": task_knowledge,
        "inspection": inspection_knowledge,
    }


# ------------------------------------------------------------------ #
#  D8.13 装修过程数据沉淀与体验优化 — 装修档案汇总 + 经验总结
# ------------------------------------------------------------------ #

async def get_project_archive_summary(project_id: str) -> dict | None:
    """
    D8.13: 装修档案汇总

    返回：
    - duration: {start_date, end_date, days}  装修周期
    - progress: {stage_total, stage_completed, task_total, task_completed}  进度概览
    - resource: {image_count, event_count, expense_count, expense_amount}  资源统计
    - issue: {total, closed}  问题统计
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        pid = uuid.UUID(project_id)

        # 确认项目存在
        exists = await conn.fetchval(f"SELECT COUNT(*) FROM {_P}.projects WHERE id = $1", pid)
        if exists == 0:
            return None

        # 1. 装修周期
        proj_row = await conn.fetchrow(f"""
            SELECT start_date, actual_end_date, status
            FROM {_P}.projects WHERE id = $1
        """, pid)
        start_date = proj_row["start_date"]
        end_date = proj_row["actual_end_date"]
        days = 0
        if start_date and end_date:
            days = (end_date - start_date).days
        elif start_date:
            days = (date.today() - start_date).days

        # 2. 进度概览（阶段 + 任务）
        progress_row = await conn.fetchrow(f"""
            SELECT
                (SELECT COUNT(*) FROM {_P}.stage_instances WHERE project_id = $1) AS stage_total,
                (SELECT COUNT(*) FROM {_P}.stage_instances WHERE project_id = $1 AND status = 'completed') AS stage_completed,
                (SELECT COUNT(*) FROM {_P}.task_instances WHERE project_id = $1 AND is_skip = false) AS task_total,
                (SELECT COUNT(*) FROM {_P}.task_instances WHERE project_id = $1 AND status = 'completed' AND is_skip = false) AS task_completed
        """, pid)

        # 3. 资源统计
        resource_row = await conn.fetchrow(f"""
            SELECT
                (SELECT COUNT(*) FROM {_P}.image_assets WHERE project_id = $1) AS image_count,
                (SELECT COUNT(*) FROM {_P}.events WHERE project_id = $1) AS event_count,
                (SELECT COUNT(*) FROM {_P}.expense_items WHERE project_id = $1) AS expense_count,
                COALESCE((SELECT SUM(paid_amount - refund_amount) FROM {_P}.expense_items WHERE project_id = $1), 0) AS expense_amount
        """, pid)

        # 4. 问题统计
        issue_row = await conn.fetchrow(f"""
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE status = 'closed') AS closed
            FROM {_P}.issues WHERE project_id = $1
        """, pid)

    return {
        "duration": {
            "start_date": str(start_date) if start_date else None,
            "end_date": str(end_date) if end_date else None,
            "days": days,
        },
        "progress": {
            "stage_total": progress_row["stage_total"],
            "stage_completed": progress_row["stage_completed"],
            "task_total": progress_row["task_total"],
            "task_completed": progress_row["task_completed"],
        },
        "resource": {
            "image_count": resource_row["image_count"],
            "event_count": resource_row["event_count"],
            "expense_count": resource_row["expense_count"],
            "expense_amount": float(resource_row["expense_amount"]),
        },
        "issue": {
            "total": issue_row["total"],
            "closed": issue_row["closed"],
        },
    }


def _generate_archive_summary(archive_data: dict | None, progress_summary: dict | None) -> list:
    """
    D8.13: 装修经验总结（规则引擎，禁止调用 AI 接口）

    基于：阶段完成情况、问题数量、超期任务、费用情况、事件数量
    生成经验总结文本列表
    """
    if not archive_data:
        return []

    parts = []
    duration = archive_data.get("duration", {})
    progress = archive_data.get("progress", {})
    resource = archive_data.get("resource", {})
    issue = archive_data.get("issue", {})

    # 1. 装修周期总结
    days = duration.get("days", 0)
    start = duration.get("start_date")
    end = duration.get("end_date")
    if start:
        if end:
            parts.append(f"装修周期：{start} 至 {end}，历时 {days} 天")
        else:
            parts.append(f"装修开始于 {start}，至今已 {days} 天，正在进行中")

    # 2. 进度总结
    stage_total = progress.get("stage_total", 0)
    stage_completed = progress.get("stage_completed", 0)
    task_total = progress.get("task_total", 0)
    task_completed = progress.get("task_completed", 0)
    if stage_total > 0:
        parts.append(f"共 {stage_total} 个阶段，已完成 {stage_completed} 个；{task_total} 个任务中完成 {task_completed} 个")

    # 3. 资源沉淀总结
    img_count = resource.get("image_count", 0)
    event_count = resource.get("event_count", 0)
    exp_count = resource.get("expense_count", 0)
    exp_amount = resource.get("expense_amount", 0)
    parts.append(f"累计记录事件 {event_count} 条、照片 {img_count} 张、费用 {exp_count} 笔合计 {exp_amount:.2f} 元")

    # 4. 问题处理总结
    issue_total = issue.get("total", 0)
    issue_closed = issue.get("closed", 0)
    if issue_total > 0:
        close_rate = round(issue_closed / issue_total * 100)
        parts.append(f"装修过程共发现问题 {issue_total} 个，已解决 {issue_closed} 个，闭环率 {close_rate}%")
    else:
        parts.append("装修过程未记录问题，整体进展顺利")

    # 5. 超期任务总结（从 progress_summary.todo 中统计）
    if progress_summary and progress_summary.get("todo"):
        overdue_count = sum(1 for t in progress_summary["todo"] if t.get("type") == "overdue")
        if overdue_count > 0:
            parts.append(f"有 {overdue_count} 项任务超过计划时间，建议后续装修合理安排工期")

    # 6. 阶段效率总结
    if stage_completed > 0 and stage_total > 0 and days > 0:
        avg_days = round(days / stage_completed)
        parts.append(f"平均每个阶段耗时约 {avg_days} 天")

    return parts


# ------------------------------------------------------------------ #
#  D9.1 装修流程导航与阶段体验优化
# ------------------------------------------------------------------ #

async def get_stage_navigation(project_id: str) -> dict | None:
    """
    D9.1: 装修阶段导航

    返回：
    - current_stage: 当前阶段 {id, name, status, progress, task_completed, task_total}
    - next_stage: 下一阶段 {id, name, prepare_items: [...]}
    - stages: 全部阶段列表 [{id, name, status, sort_order, progress, task_completed, task_total}]
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        pid = uuid.UUID(project_id)

        # 确认项目存在
        exists = await conn.fetchval(f"SELECT COUNT(*) FROM {_P}.projects WHERE id = $1", pid)
        if exists == 0:
            return None

        # 查询全部阶段（按 sort_order 排序）
        stages = await conn.fetch(f"""
            SELECT si.id, si.name, si.status, si.sort_order,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti
                    WHERE ti.stage_instance_id = si.id AND ti.is_skip = false) AS task_total,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti
                    WHERE ti.stage_instance_id = si.id AND ti.status = 'completed' AND ti.is_skip = false) AS task_completed
            FROM {_P}.stage_instances si
            WHERE si.project_id = $1
            ORDER BY si.sort_order
        """, pid)

    # 构建阶段列表
    stages_list = []
    current_stage = None
    next_stage = None

    for s in stages:
        progress = round(s["task_completed"] / s["task_total"] * 100) if s["task_total"] > 0 else 0
        stage_item = {
            "id": str(s["id"]),
            "name": s["name"],
            "status": s["status"],
            "sort_order": s["sort_order"],
            "progress": progress,
            "task_completed": s["task_completed"],
            "task_total": s["task_total"],
        }
        stages_list.append(stage_item)

        # 当前阶段：第一个未完成的阶段
        if current_stage is None and s["status"] != "completed":
            current_stage = stage_item

    # 下一阶段：当前阶段之后的第一个阶段
    if current_stage:
        for s in stages_list:
            if s["sort_order"] > current_stage["sort_order"]:
                next_stage = {"id": s["id"], "name": s["name"], "prepare_items": []}
                break
    elif stages_list:
        # 没有当前阶段（全部完成或全部未开始），下一阶段取第一个
        if stages_list[0]["status"] == "pending":
            next_stage = {"id": stages_list[0]["id"], "name": stages_list[0]["name"], "prepare_items": []}

    # 下一阶段准备事项（复用 knowledge_service）
    if next_stage:
        try:
            from services.knowledge_service import get_next_stage_prepare
            prepare_result = get_next_stage_prepare(next_stage["name"])
            next_stage["prepare_items"] = prepare_result.get("prepare_items", [])
        except Exception:
            next_stage["prepare_items"] = []

    return {
        "current_stage": current_stage,
        "next_stage": next_stage,
        "stages": stages_list,
    }


# ------------------------------------------------------------------ #
#  D9.2 装修执行行动中心 — 今日行动
# ------------------------------------------------------------------ #

def _build_today_actions(progress_summary: dict | None,
                          stage_navigation: dict | None) -> list[dict]:
    """
    D9.2: 构建今日装修行动列表。

    优先级规则：
      P0: 延期任务（overdue）           — 必须立即处理
      P1: 待验收任务（pending_inspection）— 尽快验收
      P2: 7天内开始任务（upcoming_start）— 提前安排
      P3: 下一阶段准备事项（next_stage_prep）— 提前准备

    数据来源：复用 progress_summary.todo + stage_navigation.next_stage
    返回：[{type, priority, title, detail, action, related_id}]
    """
    actions = []

    # 从 todo 中提取 P0~P2
    if progress_summary and progress_summary.get("todo"):
        for item in progress_summary["todo"]:
            todo_type = item.get("type", "")

            if todo_type == "overdue":
                actions.append({
                    "type": "overdue",
                    "priority": "P0",
                    "title": item.get("title", ""),
                    "detail": item.get("detail", ""),
                    "action": "查看并处理",
                    "related_id": "",
                })
            elif todo_type == "pending_inspection":
                actions.append({
                    "type": "pending_inspection",
                    "priority": "P1",
                    "title": item.get("title", ""),
                    "detail": item.get("detail", ""),
                    "action": "前往验收",
                    "related_id": "",
                })
            elif todo_type == "upcoming_start":
                actions.append({
                    "type": "upcoming_start",
                    "priority": "P2",
                    "title": item.get("title", ""),
                    "detail": item.get("detail", ""),
                    "action": "确认准备",
                    "related_id": item.get("planned_start", ""),
                })

    # P3: 下一阶段准备事项（从 stage_navigation.next_stage.prepare_items）
    if stage_navigation and stage_navigation.get("next_stage"):
        next_stage = stage_navigation["next_stage"]
        prepare_items = next_stage.get("prepare_items", [])
        if prepare_items:
            # 汇总各类准备事项为一个行动项
            item_count = sum(len(p.get("items", [])) for p in prepare_items)
            actions.append({
                "type": "next_stage_prep",
                "priority": "P3",
                "title": f"准备：{next_stage.get('name', '')}",
                "detail": f"下一阶段需准备 {item_count} 项（材料/验收/确认）",
                "action": "查看准备清单",
                "related_id": next_stage.get("id", ""),
            })

    return actions


# ------------------------------------------------------------------ #
#  D9.3 装修复盘与成果沉淀
# ------------------------------------------------------------------ #

async def _get_expense_by_stage(project_id: str) -> list:
    """
    V2.4.3: 按阶段统计费用支出。
    关联链路：expense_items.event_id → events.stage_id → stage_instances.name
    口径：actual_amount = paid_amount - refund_amount（缓存字段）
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT si.name AS stage_name,
                   COALESCE(SUM(ei.paid_amount - ei.refund_amount), 0) AS amount,
                   COUNT(ei.id) AS count
            FROM {_P}.expense_items ei
            JOIN {_P}.events e ON e.id = ei.event_id
            JOIN {_P}.stage_instances si ON si.id = e.stage_id
            WHERE ei.project_id = $1
            GROUP BY si.name
            ORDER BY amount DESC
        """, uuid.UUID(project_id))
    return [
        {
            "stage_name": r["stage_name"],
            "amount": round(float(r["amount"]), 2),
            "count": r["count"],
        }
        for r in rows
    ]


async def _get_expense_by_month(project_id: str) -> list:
    """
    V2.4.3: 按月份统计费用支出（真实付款口径，取 expense_payments.payment_date）。
    仅统计非退款付款（is_refund = false）。
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT to_char(ep.payment_date, 'YYYY-MM') AS month,
                   COALESCE(SUM(ep.amount), 0) AS amount,
                   COUNT(ep.id) AS count
            FROM {_P}.expense_payments ep
            JOIN {_P}.expense_items ei ON ei.id = ep.expense_item_id
            WHERE ei.project_id = $1
              AND ep.is_refund = false
            GROUP BY month
            ORDER BY month DESC
        """, uuid.UUID(project_id))
    return [
        {
            "month": r["month"],
            "amount": round(float(r["amount"]), 2),
            "count": r["count"],
        }
        for r in rows
    ]


def _build_expense_report(expense_summary: list, by_stage: list | None = None, by_month: list | None = None) -> dict:
    """
    D9.3: 费用总结增强

    基于 expense_summary（by_category 列表）生成费用报告：
    - total_amount: 实际总支出（兼容字段，= actual_amount）
    - max_category: 最大支出分类 {name, amount}
    - top5: TOP5 费用分类 [{category, amount, percent}]
    - by_stage: 按阶段费用统计（V2.4.3）
    - by_month: 按月份费用统计（V2.4.3）
    """
    if not expense_summary:
        return {
            "total_amount": 0,
            "max_category": None,
            "top5": [],
            "by_stage": by_stage or [],
            "by_month": by_month or [],
        }

    actual_amount = sum(item.get("actual_amount", 0) for item in expense_summary)

    # 最大支出分类
    max_category = None
    if expense_summary:
        top = expense_summary[0]  # by_category 已按金额降序
        max_category = {
            "name": top.get("category", ""),
            "amount": top.get("actual_amount", 0),
        }

    # TOP5 费用分类
    top5 = []
    for item in expense_summary[:5]:
        amt = item.get("actual_amount", 0)
        pct = round(amt / actual_amount * 100) if actual_amount > 0 else 0
        top5.append({
            "category": item.get("category", ""),
            "amount": amt,
            "percent": pct,
        })

    return {
        "total_amount": round(actual_amount, 2),  # 返回字段名保持兼容
        "max_category": max_category,
        "top5": top5,
        "by_stage": by_stage or [],
        "by_month": by_month or [],
    }


def _generate_experience_summary(archive_data: dict | None, expense_summary: list, progress_summary: dict | None) -> list:
    """
    D9.3: 装修经验总结（规则引擎，禁止调用 AI 接口）

    基于：周期、问题、超期任务、阶段耗时、费用分类
    生成经验文本列表
    """
    if not archive_data:
        return []

    parts = []
    duration = archive_data.get("duration", {})
    progress = archive_data.get("progress", {})
    issue = archive_data.get("issue", {})

    days = duration.get("days", 0)
    stage_total = progress.get("stage_total", 0)
    stage_completed = progress.get("stage_completed", 0)
    task_total = progress.get("task_total", 0)
    task_completed = progress.get("task_completed", 0)

    # 1. 周期经验
    if days > 0 and stage_completed > 0:
        avg_days = round(days / stage_completed)
        if avg_days > 30:
            parts.append(f"装修耗时较长，平均每阶段 {avg_days} 天，建议后续项目预留更充足的工期缓冲")
        elif avg_days > 14:
            parts.append(f"装修节奏适中，平均每阶段 {avg_days} 天，节奏合理可参考")
        else:
            parts.append(f"装修进度较快，平均每阶段仅 {avg_days} 天，执行力强")

    # 2. 问题经验
    issue_total = issue.get("total", 0)
    issue_closed = issue.get("closed", 0)
    if issue_total > 5:
        parts.append(f"共遇到 {issue_total} 个问题，建议装修前做好充分调研和预案")
    elif issue_total > 0:
        parts.append(f"共遇到 {issue_total} 个问题，问题可控，处理及时")

    # 3. 超期任务经验
    if progress_summary and progress_summary.get("todo"):
        overdue_count = sum(1 for t in progress_summary["todo"] if t.get("type") == "overdue")
        if overdue_count > 0:
            parts.append(f"有 {overdue_count} 项任务超期，建议合理安排工期，避免前后工序冲突")

    # 4. 费用经验
    if expense_summary:
        total_amount = sum(item.get("actual_amount", 0) for item in expense_summary)
        if total_amount > 0 and len(expense_summary) >= 2:
            top_cat = expense_summary[0].get("category", "")
            top_pct = round(expense_summary[0].get("actual_amount", 0) / total_amount * 100)
            parts.append(f"最大支出为{top_cat}（占比{top_pct}%），建议提前规划大额支出预算")

    # 5. 进度完成度经验
    if task_total > 0:
        completion_rate = round(task_completed / task_total * 100)
        if completion_rate >= 100:
            parts.append("所有任务均已完成，装修执行到位")
        elif completion_rate >= 80:
            parts.append(f"任务完成率{completion_rate}%，大部分工作已落地")
        elif completion_rate >= 50:
            parts.append(f"任务完成率{completion_rate}%，仍需持续推进")

    # 6. 阶段完成度经验
    if stage_total > 0 and stage_completed < stage_total:
        remain = stage_total - stage_completed
        parts.append(f"还有 {remain} 个阶段未完成，建议按顺序推进避免返工")

    return parts


def _build_archive_report(
    archive_summary: dict | None,
    expense_summary: list,
    image_archive: list,
    progress_summary: dict | None,
    expense_report: dict,
    experience: list,
) -> dict:
    """
    D9.3: 装修总结报告

    整合已有数据，生成完整装修总结报告
    """
    # 基础数据（复用 archive_summary）
    duration = archive_summary.get("duration", {}) if archive_summary else {}
    progress = archive_summary.get("progress", {}) if archive_summary else {}
    resource = archive_summary.get("resource", {}) if archive_summary else {}
    issue = archive_summary.get("issue", {}) if archive_summary else {}

    return {
        "duration": duration,
        "progress": progress,
        "resource": resource,
        "issue": issue,
        "expense": expense_report,
        "experience": experience,
        # 便捷统计
        "image_stage_count": len(image_archive) if image_archive else 0,
        "expense_category_count": len(expense_summary) if expense_summary else 0,
    }


# ------------------------------------------------------------------ #
#  D15 装修驾驶舱 — 智能建议（纯规则引擎，禁止调用 AI 接口）
# ------------------------------------------------------------------ #

async def get_smart_suggestions(project_id: str) -> dict | None:
    """
    D15: 装修驾驶舱智能建议。

    基于当前项目状态，生成3类规则建议：
    - rule_1: 当前阶段进行中任务 → 推荐相关知识
    - rule_2: 待验收任务 → 推荐验收标准知识
    - rule_3: 有未解决 Issue → 推荐问题处理知识

    纯规则生成，不依赖大模型。
    返回：{ project_id, current_stage, suggestions: [...] }
    """
    pool = get_pool()
    pid = uuid.UUID(project_id)

    async with pool.acquire() as conn:
        # 确认项目存在
        exists = await conn.fetchval(f"SELECT COUNT(*) FROM {_P}.projects WHERE id = $1", pid)
        if exists == 0:
            return None

        # 获取当前阶段信息
        stages = await conn.fetch(f"""
            SELECT si.id, si.name, si.status, si.sort_order,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.stage_instance_id = si.id AND ti.is_skip = false) AS task_total,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.stage_instance_id = si.id AND ti.status = 'in_progress' AND ti.is_skip = false) AS task_in_progress,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.stage_instance_id = si.id AND ti.status = 'pending_inspection' AND ti.is_skip = false) AS task_pending_inspection,
                   (SELECT COUNT(*) FROM {_P}.task_instances ti WHERE ti.stage_instance_id = si.id AND ti.status = 'completed' AND ti.is_skip = false) AS task_completed
            FROM {_P}.stage_instances si
            WHERE si.project_id = $1
            ORDER BY si.sort_order
        """, pid)

        current_stage = None
        for s in stages:
            if s["status"] != "completed":
                progress = round(s["task_completed"] / s["task_total"] * 100) if s["task_total"] > 0 else 0
                current_stage = {
                    "id": str(s["id"]),
                    "name": s["name"],
                    "status": s["status"],
                    "progress": progress,
                    "task_total": s["task_total"],
                    "task_completed": s["task_completed"],
                    "task_in_progress": s["task_in_progress"],
                    "task_pending_inspection": s["task_pending_inspection"],
                }
                break

        if not current_stage:
            # 全部阶段完成，返回空建议
            return {
                "project_id": project_id,
                "current_stage": None,
                "suggestions": [],
            }

        stage_id = current_stage["id"]
        stage_name = current_stage["name"]

        # 查询当前阶段的进行中任务和待验收任务
        tasks = await conn.fetch(f"""
            SELECT ti.id, ti.name, ti.status, ti.knowledge_ids,
                   ti.risk_level, ti.importance, ti.is_skip, ti.is_milestone,
                   ti.stage_instance_id
            FROM {_P}.task_instances ti
            WHERE ti.stage_instance_id = $1 AND ti.is_skip = false
        """, uuid.UUID(stage_id))

        suggestions = []

        # --- 规则1: 进行中任务 → 推荐相关知识 ---
        in_progress_tasks = [t for t in tasks if t["status"] == "in_progress"]
        for t in in_progress_tasks[:3]:  # 最多取3个进行中任务
            task_name = t["name"]
            knowledge_ids = t["knowledge_ids"] if t["knowledge_ids"] else []
            task_instance_id = str(t["id"])
            stage_instance_id = str(t["stage_instance_id"])

            # 复用推荐函数
            from services.knowledge_service import recommend_knowledge_for_task
            recs = recommend_knowledge_for_task(
                task_name=task_name,
                stage_name=stage_name,
                knowledge_ids=knowledge_ids,
            )

            if recs:
                suggestions.append({
                    "rule": "rule_1",
                    "rule_label": "正在进行任务知识推荐",
                    "priority": "P1",
                    "task_id": task_instance_id,
                    "task_name": task_name,
                    "risk_level": t["risk_level"],
                    "message": f"「{task_name}」正在进行中，建议了解以下知识",
                    "knowledge": [
                        {
                            "id": r.get("id", ""),
                            "title": r.get("title", ""),
                            "category": r.get("category", ""),
                            "risk": r.get("risk", ""),
                            "reason": r.get("reason", ""),
                        }
                        for r in recs[:3]  # 每个任务最多3条知识
                    ],
                })

        # --- 规则2: 待验收任务 → 推荐验收标准知识 ---
        pending_inspection_tasks = [t for t in tasks if t["status"] == "pending_inspection"]
        for t in pending_inspection_tasks[:3]:  # 最多取3个待验收任务
            task_name = t["name"]
            knowledge_ids = t["knowledge_ids"] if t["knowledge_ids"] else []
            task_instance_id = str(t["id"])
            stage_instance_id = str(t["stage_instance_id"])

            from services.knowledge_service import recommend_knowledge_for_task
            recs = recommend_knowledge_for_task(
                task_name=task_name,
                stage_name=stage_name,
                knowledge_ids=knowledge_ids,
            )

            if recs:
                suggestions.append({
                    "rule": "rule_2",
                    "rule_label": "待验收任务验收标准",
                    "priority": "P0",
                    "task_id": task_instance_id,
                    "task_name": task_name,
                    "risk_level": t["risk_level"],
                    "message": f"「{task_name}」待验收，请参考以下验收要点",
                    "knowledge": [
                        {
                            "id": r.get("id", ""),
                            "title": r.get("title", ""),
                            "category": r.get("category", ""),
                            "risk": r.get("risk", ""),
                            "reason": r.get("reason", ""),
                        }
                        for r in recs[:3]
                    ],
                })

        # --- 规则3: 有未解决 Issue → 推荐问题处理知识 ---
        from services.issue_service import get_issues
        open_issues = await get_issues(project_id, status=None)
        active_issues = [i for i in open_issues if i.get("status") not in ("closed", "rejected")]

        if active_issues:
            for issue in active_issues[:2]:  # 最多取2个未解决Issue
                issue_title = issue.get("title", "")
                issue_task_id = issue.get("task_instance_id")
                issue_task = None  # 初始化，避免后续引用未定义变量

                # 如果 Issue 关联了任务，推荐该任务相关知识
                if issue_task_id:
                    # 查询关联任务的信息
                    issue_task = None
                    for t in tasks:
                        if str(t["id"]) == issue_task_id:
                            issue_task = t
                            break

                    if issue_task:
                        task_name = issue_task["name"]
                        knowledge_ids = issue_task["knowledge_ids"] if issue_task["knowledge_ids"] else []
                        from services.knowledge_service import recommend_knowledge_for_task
                        recs = recommend_knowledge_for_task(
                            task_name=task_name,
                            stage_name=stage_name,
                            knowledge_ids=knowledge_ids,
                        )
                    else:
                        recs = []
                else:
                    # Issue 未关联任务，用阶段名推荐
                    from services.knowledge_service import match_by_stage
                    stage_recs = match_by_stage(stage_name)
                    recs = stage_recs[:3] if stage_recs else []

                if recs:
                    suggestions.append({
                        "rule": "rule_3",
                        "rule_label": "问题处理知识推荐",
                        "priority": "P2",
                        "issue_id": issue.get("id", ""),
                        "issue_title": issue_title,
                        "task_id": issue_task_id or "",
                        "task_name": issue_task["name"] if issue_task else "",
                        "risk_level": issue.get("severity", ""),
                        "message": f"问题「{issue_title}」待处理，建议了解相关知识",
                        "knowledge": [
                            {
                                "id": r.get("id", ""),
                                "title": r.get("title", ""),
                                "category": r.get("category", ""),
                                "risk": r.get("risk", ""),
                                "reason": r.get("reason", ""),
                            }
                            for r in recs[:3]
                        ],
                    })

    return {
        "project_id": project_id,
        "current_stage": current_stage,
        "suggestions": suggestions,
    }


# ------------------------------------------------------------------ #
#  D16.2 项目删除（补齐生命周期）
# ------------------------------------------------------------------ #

async def delete_project(project_id: str) -> dict:
    """
    D16.2: 删除项目（先删图片物理文件，再 DB 级联删除）。

    流程：
    1. 查询项目下所有图片的 file_path
    2. 逐个删除物理文件
    3. DELETE FROM projects（ON DELETE CASCADE 级联清理全部子表）
    """
    import os as _os

    pool = get_pool()
    pid = uuid.UUID(project_id)

    async with pool.acquire() as conn:
        # 确认项目存在
        exists = await conn.fetchval(f"SELECT COUNT(*) FROM {_P}.projects WHERE id = $1", pid)
        if exists == 0:
            raise ProjectError(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")

        # 查询所有图片路径
        image_rows = await conn.fetch(f"""
            SELECT file_path FROM {_P}.image_assets WHERE project_id = $1
        """, pid)

        # 删除物理文件
        _data_root = _os.environ.get("DECOR_DATA_ROOT", _os.path.join(
            _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
            "decor-data"
        ))
        deleted_files = 0
        for row in image_rows:
            rel_path = row["file_path"]
            if rel_path:
                abs_path = _os.path.join(_data_root, rel_path)
                if _os.path.exists(abs_path):
                    try:
                        _os.remove(abs_path)
                        deleted_files += 1
                    except Exception:
                        pass  # 文件删除失败不阻断流程

        # 删除项目（CASCADE 级联清理 stage_instances / task_instances / events / image_assets / ...）
        await conn.execute(f"DELETE FROM {_P}.projects WHERE id = $1", pid)

    return {
        "id": project_id,
        "deleted": True,
        "images_cleaned": deleted_files,
    }
