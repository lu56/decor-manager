"""
services/issue_service.py - Issue创建 + 闭环流转
职责：Issue CRUD、4种状态流转（pending→in_rework→pending_review→closed）、闭环联动
所属层：服务层
依据：02_API接口设计.md 第五章
"""

import json
import uuid
from datetime import date, datetime

import asyncpg

from config import settings
from database import get_pool

# D8.10: 问题关联知识
def _get_issue_related_knowledge(issue_title: str) -> list:
    """获取问题关联知识（同步调用 knowledge_service）"""
    try:
        from services.knowledge_service import match_by_issue
        return match_by_issue(issue_title)
    except Exception:
        return []

# D13.1: 问题知识分析（按分类分组）
def _get_issue_knowledge_analysis(issue_title: str) -> dict:
    """获取问题知识分析（按 category 自然分组）"""
    try:
        from services.knowledge_service import get_issue_analysis
        return get_issue_analysis(issue_title)
    except Exception:
        return {"categories": [], "total": 0}
from models.common import ErrorCode

_S = settings.DB_TEMPLATE_SCHEMA
_P = settings.DB_PROJECT_SCHEMA


class IssueError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ================================================================== #
#  内部工具：写 issue_log
# ================================================================== #

async def _insert_issue_log(conn, issue_id, action: str,
                            from_status: str | None, to_status: str | None,
                            content: str | None = None, operator: str | None = None):
    """插入 issue_logs 记录（追加型）"""
    await conn.execute(f"""
        INSERT INTO {_P}.issue_logs
            (id, issue_id, from_status, to_status, action, content, operator)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
    """, uuid.uuid4(), uuid.UUID(issue_id) if isinstance(issue_id, str) else issue_id,
          from_status, to_status, action, content, operator)


# ================================================================== #
#  Issue 查询
# ================================================================== #

async def get_issues(project_id: str,
                     status: str | None = None,
                     severity: str | None = None,
                     issue_type: str | None = None,
                     task_instance_id: str | None = None) -> list:
    """查询项目下的 Issue 列表"""
    pool = get_pool()
    async with pool.acquire() as conn:
        conditions = [f"i.project_id = $1"]
        params = [uuid.UUID(project_id)]
        idx = 2

        if status:
            conditions.append(f"i.status = ${idx}")
            params.append(status)
            idx += 1
        if severity:
            conditions.append(f"i.severity = ${idx}")
            params.append(severity)
            idx += 1
        if issue_type:
            conditions.append(f"i.issue_type = ${idx}")
            params.append(issue_type)
            idx += 1
        if task_instance_id:
            conditions.append(f"i.task_instance_id = ${idx}")
            params.append(uuid.UUID(task_instance_id))
            idx += 1

        where = " AND ".join(conditions)
        rows = await conn.fetch(f"""
            SELECT i.id, i.title, i.issue_type, i.severity, i.status,
                   i.task_instance_id, i.stage_instance_id,
                   i.responsible_person, i.discovered_by,
                   i.discovered_at, i.closed_at
            FROM {_P}.issues i
            WHERE {where}
            ORDER BY i.discovered_at DESC
        """, *params)

    return [
        {
            "id": str(r["id"]),
            "title": r["title"],
            "issue_type": r["issue_type"],
            "severity": r["severity"],
            "status": r["status"],
            "task_instance_id": str(r["task_instance_id"]) if r["task_instance_id"] else None,
            "stage_instance_id": str(r["stage_instance_id"]) if r["stage_instance_id"] else None,
            "responsible_person": r["responsible_person"],
            "discovered_by": r["discovered_by"],
            "discovered_at": r["discovered_at"].isoformat() if r["discovered_at"] else None,
            "closed_at": r["closed_at"].isoformat() if r["closed_at"] else None,
        }
        for r in rows
    ]


async def get_issue_detail(issue_id: str) -> dict | None:
    """查询 Issue 详情（含 logs 时间线）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        i = await conn.fetchrow(f"""
            SELECT id, project_id, title, description, issue_type, severity,
                   status, close_method, close_note,
                   task_instance_id, stage_instance_id, material_id,
                   rectification_plan, responsible_person,
                   discovered_by, discovered_at, closed_at,
                   photo_refs, created_at, updated_at
            FROM {_P}.issues WHERE id = $1
        """, uuid.UUID(issue_id))

        if i is None:
            return None

        # 查询 logs
        logs = await conn.fetch(f"""
            SELECT id, from_status, to_status, action, content, operator, created_at
            FROM {_P}.issue_logs
            WHERE issue_id = $1
            ORDER BY created_at
        """, uuid.UUID(issue_id))

    photo_refs = i["photo_refs"]
    if isinstance(photo_refs, str):
        photo_refs = json.loads(photo_refs)

    return {
        "id": str(i["id"]),
        "project_id": str(i["project_id"]),
        "title": i["title"],
        "description": i["description"],
        "issue_type": i["issue_type"],
        "severity": i["severity"],
        "status": i["status"],
        "close_method": i["close_method"],
        "close_note": i["close_note"],
        "task_instance_id": str(i["task_instance_id"]) if i["task_instance_id"] else None,
        "stage_instance_id": str(i["stage_instance_id"]) if i["stage_instance_id"] else None,
        "material_id": str(i["material_id"]) if i["material_id"] else None,
        "rectification_plan": i["rectification_plan"],
        "responsible_person": i["responsible_person"],
        "discovered_by": i["discovered_by"],
        "discovered_at": i["discovered_at"].isoformat() if i["discovered_at"] else None,
        "closed_at": i["closed_at"].isoformat() if i["closed_at"] else None,
        "photo_refs": photo_refs,
        "created_at": i["created_at"].isoformat() if i["created_at"] else None,
        "updated_at": i["updated_at"].isoformat() if i["updated_at"] else None,
        "logs": [
            {
                "id": str(l["id"]),
                "from_status": l["from_status"],
                "to_status": l["to_status"],
                "action": l["action"],
                "content": l["content"],
                "operator": l["operator"],
                "created_at": l["created_at"].isoformat() if l["created_at"] else None,
            }
            for l in logs
        ],
        # D8.10: 问题关联知识
        "related_knowledge": _get_issue_related_knowledge(i["title"]),
        # D13.1: 问题知识分析（按分类分组）
        "knowledge_analysis": _get_issue_knowledge_analysis(i["title"]),
    }


# ================================================================== #
#  手动创建 Issue
# ================================================================== #

async def create_issue(project_id: str, req: dict) -> dict:
    """手动创建 Issue"""
    pool = get_pool()
    async with pool.acquire() as conn:
        title = req.get("title", "")
        if not title:
            raise IssueError(ErrorCode.PARAM_MISSING, "Issue 标题不能为空")

        issue_id = uuid.uuid4()
        description = req.get("description", "")
        issue_type = req.get("issue_type", "construction")
        severity = req.get("severity", "normal")
        task_instance_id = req.get("task_instance_id")
        stage_instance_id = req.get("stage_instance_id")
        photo_refs = req.get("photo_refs", [])
        discovered_by = req.get("discovered_by", "")

        pr_json = json.dumps(photo_refs, ensure_ascii=False)

        async with conn.transaction():
            await conn.execute(f"""
                INSERT INTO {_P}.issues
                    (id, project_id, title, description, issue_type, severity,
                     status, task_instance_id, stage_instance_id,
                     photo_refs, discovered_by)
                VALUES ($1, $2, $3, $4, $5, $6, 'pending',
                        $7, $8, $9::jsonb, $10)
            """, issue_id, uuid.UUID(project_id), title, description,
                  issue_type, severity,
                  uuid.UUID(task_instance_id) if task_instance_id else None,
                  uuid.UUID(stage_instance_id) if stage_instance_id else None,
                  pr_json, discovered_by)

            await _insert_issue_log(conn, issue_id,
                                    action="created", from_status=None,
                                    to_status="pending",
                                    content=description, operator=discovered_by)

    return await get_issue_detail(str(issue_id))


# ================================================================== #
#  Issue 状态流转
# ================================================================== #

async def assign_issue(issue_id: str, req: dict) -> dict:
    """指派整改: pending → in_rework"""
    pool = get_pool()
    async with pool.acquire() as conn:
        i = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.issues WHERE id = $1
        """, uuid.UUID(issue_id))

        if i is None:
            raise IssueError(ErrorCode.RECORD_NOT_FOUND, f"Issue 不存在: {issue_id}")

        if i["status"] != "pending":
            raise IssueError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"Issue 状态非法（当前={i['status']}，仅 pending 可指派整改）")

        rectification_plan = req.get("rectification_plan", "")
        responsible_person = req.get("responsible_person", "")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.issues
                SET status = 'in_rework',
                    rectification_plan = $2,
                    responsible_person = $3,
                    updated_at = now()
                WHERE id = $1
            """, uuid.UUID(issue_id), rectification_plan, responsible_person)

            await _insert_issue_log(conn, issue_id,
                                  action="assigned", from_status="pending",
                                  to_status="in_rework",
                                  content=rectification_plan, operator=responsible_person)

    return await get_issue_detail(issue_id)


async def submit_review(issue_id: str, req: dict) -> dict:
    """提交复核: in_rework → pending_review"""
    pool = get_pool()
    async with pool.acquire() as conn:
        i = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.issues WHERE id = $1
        """, uuid.UUID(issue_id))

        if i is None:
            raise IssueError(ErrorCode.RECORD_NOT_FOUND, f"Issue 不存在: {issue_id}")

        if i["status"] != "in_rework":
            raise IssueError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"Issue 状态非法（当前={i['status']}，仅 in_rework 可提交复核）")

        content = req.get("content", "")
        operator = req.get("operator", "")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.issues
                SET status = 'pending_review', updated_at = now()
                WHERE id = $1
            """, uuid.UUID(issue_id))

            await _insert_issue_log(conn, issue_id,
                                  action="submitted_review", from_status="in_rework",
                                  to_status="pending_review",
                                  content=content, operator=operator)

    return await get_issue_detail(issue_id)


async def approve_issue(issue_id: str, req: dict) -> dict:
    """复核关闭: pending_review → closed"""
    pool = get_pool()
    async with pool.acquire() as conn:
        i = await conn.fetchrow(f"""
            SELECT id, status, task_instance_id, project_id, title,
                   issue_type, severity, stage_instance_id
            FROM {_P}.issues WHERE id = $1
        """, uuid.UUID(issue_id))

        if i is None:
            raise IssueError(ErrorCode.RECORD_NOT_FOUND, f"Issue 不存在: {issue_id}")

        if i["status"] != "pending_review":
            raise IssueError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"Issue 状态非法（当前={i['status']}，仅 pending_review 可复核关闭）")

        close_note = req.get("close_note", "")
        operator = req.get("operator", "")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.issues
                SET status = 'closed', close_method = 'resolved',
                    close_note = $2, closed_at = now(), updated_at = now()
                WHERE id = $1
            """, uuid.UUID(issue_id), close_note)

            await _insert_issue_log(conn, issue_id,
                                  action="approved", from_status="pending_review",
                                  to_status="closed",
                                  content=close_note, operator=operator)

        # 闭环联动：检查关联 Task 的所有 Issue 是否全部关闭
        task_id = i["task_instance_id"]
        can_resubmit = False
        if task_id:
            open_count = await conn.fetchval(f"""
                SELECT COUNT(*) FROM {_P}.issues
                WHERE task_instance_id = $1 AND status != 'closed'
            """, task_id)
            if open_count == 0:
                can_resubmit = True

    # ============================================================
    # D8.5.1: 自动事件生成（事务完成后，独立操作）
    # ============================================================
    from services.event_service import create_auto_event

    event_title = f"【问题关闭】{i['title']}"
    event_desc = (
        f"问题类型: {i['issue_type']}, "
        f"严重度: {i['severity']}, "
        f"关闭方式: 审批通过"
    )
    await create_auto_event(
        project_id=str(i["project_id"]),
        stage_id=str(i["stage_instance_id"]) if i["stage_instance_id"] else None,
        task_id=str(i["task_instance_id"]) if i["task_instance_id"] else None,
        event_type="问题记录",
        title=event_title,
        description=event_desc,
        source="auto_issue",
        ref_id=issue_id,
    )

    result = await get_issue_detail(issue_id)
    result["can_resubmit_task"] = can_resubmit
    return result


async def reject_issue(issue_id: str, req: dict) -> dict:
    """复核驳回: pending_review → in_rework"""
    pool = get_pool()
    async with pool.acquire() as conn:
        i = await conn.fetchrow(f"""
            SELECT id, status FROM {_P}.issues WHERE id = $1
        """, uuid.UUID(issue_id))

        if i is None:
            raise IssueError(ErrorCode.RECORD_NOT_FOUND, f"Issue 不存在: {issue_id}")

        if i["status"] != "pending_review":
            raise IssueError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"Issue 状态非法（当前={i['status']}，仅 pending_review 可驳回）")

        content = req.get("content", "")
        operator = req.get("operator", "")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.issues
                SET status = 'in_rework', updated_at = now()
                WHERE id = $1
            """, uuid.UUID(issue_id))

            await _insert_issue_log(conn, issue_id,
                                  action="rejected", from_status="pending_review",
                                  to_status="in_rework",
                                  content=content, operator=operator)

    return await get_issue_detail(issue_id)


async def close_issue(issue_id: str, req: dict) -> dict:
    """直接关闭: pending → closed"""
    pool = get_pool()
    async with pool.acquire() as conn:
        i = await conn.fetchrow(f"""
            SELECT id, status, task_instance_id, project_id, title,
                   issue_type, severity, stage_instance_id
            FROM {_P}.issues WHERE id = $1
        """, uuid.UUID(issue_id))

        if i is None:
            raise IssueError(ErrorCode.RECORD_NOT_FOUND, f"Issue 不存在: {issue_id}")

        if i["status"] != "pending":
            raise IssueError(ErrorCode.STATUS_TRANSITION_INVALID,
                            f"Issue 状态非法（当前={i['status']}，仅 pending 可直接关闭）")

        close_method = req.get("close_method", "unresolvable")
        close_note = req.get("close_note", "")
        operator = req.get("operator", "")

        async with conn.transaction():
            await conn.execute(f"""
                UPDATE {_P}.issues
                SET status = 'closed', close_method = $2,
                    close_note = $3, closed_at = now(), updated_at = now()
                WHERE id = $1
            """, uuid.UUID(issue_id), close_method, close_note)

            await _insert_issue_log(conn, issue_id,
                                  action="closed", from_status="pending",
                                  to_status="closed",
                                  content=close_note, operator=operator)

        # 闭环联动
        task_id = i["task_instance_id"]
        can_resubmit = False
        if task_id:
            open_count = await conn.fetchval(f"""
                SELECT COUNT(*) FROM {_P}.issues
                WHERE task_instance_id = $1 AND status != 'closed'
            """, task_id)
            if open_count == 0:
                can_resubmit = True

    # ============================================================
    # D8.5.1: 自动事件生成（事务完成后，独立操作）
    # ============================================================
    from services.event_service import create_auto_event

    event_title = f"【问题关闭】{i['title']}"
    event_desc = (
        f"问题类型: {i['issue_type']}, "
        f"严重度: {i['severity']}, "
        f"关闭方式: 直接关闭"
    )
    await create_auto_event(
        project_id=str(i["project_id"]),
        stage_id=str(i["stage_instance_id"]) if i["stage_instance_id"] else None,
        task_id=str(i["task_instance_id"]) if i["task_instance_id"] else None,
        event_type="问题记录",
        title=event_title,
        description=event_desc,
        source="auto_issue",
        ref_id=issue_id,
    )

    result = await get_issue_detail(issue_id)
    result["can_resubmit_task"] = can_resubmit
    return result
