"""
services/event_service.py - 装修事件档案管理
职责：事件 CRUD、事件与图片关联
所属层：服务层
依据：D8 开发任务 — 装修事件档案模块
"""

import logging
import uuid
from datetime import datetime

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

_P = settings.DB_PROJECT_SCHEMA

# 允许的事件类型
EVENT_TYPES = {
    "施工记录", "材料购买", "材料收货",
    "验收记录", "问题记录", "费用记录",
}


class EventError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


async def create_event(project_id: str, stage_id: str | None, task_id: str | None,
                       event_type: str, title: str, description: str | None,
                       event_time: str | None) -> dict:
    """创建装修事件"""
    if event_type not in EVENT_TYPES:
        raise EventError(ErrorCode.PARAM_ENUM_INVALID,
                         f"无效事件类型: {event_type}，可选: {', '.join(EVENT_TYPES)}")

    pool = get_pool()
    async with pool.acquire() as conn:
        # 校验 project_id 存在
        exists = await conn.fetchval(
            f"SELECT id FROM {_P}.projects WHERE id = $1", uuid.UUID(project_id))
        if not exists:
            raise EventError(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")

        # 校验 stage_id 存在且属于当前项目（如果传了）
        if stage_id:
            stage_row = await conn.fetchrow(
                f"SELECT id, project_id FROM {_P}.stage_instances WHERE id = $1",
                uuid.UUID(stage_id))
            if not stage_row:
                raise EventError(ErrorCode.RECORD_NOT_FOUND, f"阶段不存在: {stage_id}")
            if str(stage_row["project_id"]) != project_id:
                raise EventError(ErrorCode.PARAM_ENUM_INVALID, "资源不属于当前项目")

        # 校验 task_id 存在且属于当前项目（如果传了）
        if task_id:
            task_row = await conn.fetchrow(
                f"SELECT id, project_id FROM {_P}.task_instances WHERE id = $1",
                uuid.UUID(task_id))
            if not task_row:
                raise EventError(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_id}")
            if str(task_row["project_id"]) != project_id:
                raise EventError(ErrorCode.PARAM_ENUM_INVALID, "资源不属于当前项目")

        # 解析 event_time
        parsed_time = None
        if event_time:
            try:
                parsed_time = datetime.fromisoformat(event_time.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                parsed_time = None

        row = await conn.fetchrow(f"""
            INSERT INTO {_P}.events
                (project_id, stage_id, task_id, event_type, title, description, event_time)
            VALUES ($1, $2, $3, $4, $5, $6, COALESCE($7, now()))
            RETURNING id, project_id, stage_id, task_id, event_type, title,
                      description, event_time, created_at, source, ref_id
        """,
            uuid.UUID(project_id),
            uuid.UUID(stage_id) if stage_id else None,
            uuid.UUID(task_id) if task_id else None,
            event_type, title, description, parsed_time,
        )

    return _row_to_dict(row)


async def get_events(project_id: str,
                     event_type: str | None = None,
                     stage_id: str | None = None,
                     task_id: str | None = None,
                     page: int = 1,
                     page_size: int = 50) -> dict:
    """查询项目事件列表（分页）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        conditions = [f"project_id = $1"]
        params = [uuid.UUID(project_id)]
        idx = 2

        if event_type:
            conditions.append(f"event_type = ${idx}")
            params.append(event_type)
            idx += 1
        if stage_id:
            conditions.append(f"stage_id = ${idx}")
            params.append(uuid.UUID(stage_id))
            idx += 1
        if task_id:
            conditions.append(f"task_id = ${idx}")
            params.append(uuid.UUID(task_id))
            idx += 1

        where = " AND ".join(conditions)

        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM {_P}.events WHERE {where}", *params)

        offset = (page - 1) * page_size
        rows = await conn.fetch(f"""
            SELECT e.id, e.project_id, e.stage_id, e.task_id, e.event_type,
                   e.title, e.description, e.event_time, e.created_at,
                   e.source, e.ref_id,
                    (SELECT count(*) FROM {_P}.image_assets ia WHERE ia.event_id = e.id) AS image_count,
                    (SELECT count(*) FROM {_P}.material_records mr WHERE mr.event_id = e.id) AS material_count,
                    (SELECT count(*) FROM {_P}.expense_records er WHERE er.event_id = e.id) AS expense_count
            FROM {_P}.events e
            WHERE {where}
            ORDER BY e.event_time DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """, *params, page_size, offset)

    items = [_row_to_dict(r) for r in rows]
    return {"list": items, "total": total, "page": page, "page_size": page_size}


async def get_event_detail(event_id: str) -> dict | None:
    """获取事件详情（含关联图片列表）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(f"""
            SELECT e.id, e.project_id, e.stage_id, e.task_id, e.event_type,
                   e.title, e.description, e.event_time, e.created_at,
                   e.source, e.ref_id,
                    (SELECT count(*) FROM {_P}.image_assets ia WHERE ia.event_id = e.id) AS image_count,
                    (SELECT count(*) FROM {_P}.material_records mr WHERE mr.event_id = e.id) AS material_count,
                    (SELECT count(*) FROM {_P}.expense_records er WHERE er.event_id = e.id) AS expense_count
            FROM {_P}.events e
            WHERE e.id = $1
        """, uuid.UUID(event_id))

        if not row:
            return None

        event = _row_to_dict(row)

        # 获取关联图片列表
        img_rows = await conn.fetch(f"""
            SELECT id, file_name, file_path, file_size, mime_type,
                   category, sub_category, description, taken_time, created_at
            FROM {_P}.image_assets
            WHERE event_id = $1
            ORDER BY created_at DESC
        """, uuid.UUID(event_id))

        event["images"] = [_img_row_to_dict(r) for r in img_rows]
        return event


async def update_event(event_id: str, updates: dict) -> dict:
    """更新事件"""
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchval(
            f"SELECT id FROM {_P}.events WHERE id = $1", uuid.UUID(event_id))
        if not existing:
            raise EventError(ErrorCode.RECORD_NOT_FOUND, f"事件不存在: {event_id}")

        set_parts = []
        params = []
        idx = 1

        field_map = {
            "event_type": "event_type",
            "title": "title",
            "description": "description",
        }
        for py_key, db_col in field_map.items():
            if py_key in updates and updates[py_key] is not None:
                if py_key == "event_type" and updates[py_key] not in EVENT_TYPES:
                    raise EventError(ErrorCode.PARAM_ENUM_INVALID,
                                     f"无效事件类型: {updates[py_key]}")
                set_parts.append(f"{db_col} = ${idx}")
                params.append(updates[py_key])
                idx += 1

        if "stage_id" in updates:
            set_parts.append(f"stage_id = ${idx}")
            params.append(uuid.UUID(updates["stage_id"]) if updates["stage_id"] else None)
            idx += 1

        if "task_id" in updates:
            set_parts.append(f"task_id = ${idx}")
            params.append(uuid.UUID(updates["task_id"]) if updates["task_id"] else None)
            idx += 1

        if "event_time" in updates and updates["event_time"]:
            try:
                parsed = datetime.fromisoformat(updates["event_time"].replace("Z", "+00:00"))
                set_parts.append(f"event_time = ${idx}")
                params.append(parsed)
                idx += 1
            except (ValueError, TypeError):
                pass

        if not set_parts:
            row = await conn.fetchrow(
                f"SELECT * FROM {_P}.events WHERE id = $1", uuid.UUID(event_id))
            return _row_to_dict(row)

        params.append(uuid.UUID(event_id))
        query = f"""
            UPDATE {_P}.events
            SET {', '.join(set_parts)}
            WHERE id = ${idx}
            RETURNING id, project_id, stage_id, task_id, event_type, title,
                      description, event_time, created_at, source, ref_id
        """
        row = await conn.fetchrow(query, *params)

    return _row_to_dict(row)


async def delete_event(event_id: str) -> dict:
    """删除事件（关联图片 event_id 置空，不删图片）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchval(
            f"SELECT id FROM {_P}.events WHERE id = $1", uuid.UUID(event_id))
        if not existing:
            raise EventError(ErrorCode.RECORD_NOT_FOUND, f"事件不存在: {event_id}")

        # 解除图片关联（event_id 置空）
        await conn.execute(
            f"UPDATE {_P}.image_assets SET event_id = NULL WHERE event_id = $1",
            uuid.UUID(event_id))

        # 解除材料关联（event_id 置空）
        await conn.execute(
            f"UPDATE {_P}.material_records SET event_id = NULL WHERE event_id = $1",
            uuid.UUID(event_id))

        # 解除费用关联（event_id 置空）
        await conn.execute(
            f"UPDATE {_P}.expense_records SET event_id = NULL WHERE event_id = $1",
            uuid.UUID(event_id))

        await conn.execute(
            f"DELETE FROM {_P}.events WHERE id = $1", uuid.UUID(event_id))

    return {"id": event_id, "deleted": True}


async def get_event_stats(project_id: str) -> dict:
    """获取项目事件统计（按类型汇总 + 按月统计）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        # 按类型统计
        type_rows = await conn.fetch(f"""
            SELECT event_type, COUNT(*) as count
            FROM {_P}.events
            WHERE project_id = $1
            GROUP BY event_type
            ORDER BY count DESC
        """, uuid.UUID(project_id))

        by_type = {r["event_type"]: r["count"] for r in type_rows}
        total = sum(by_type.values())

        # 总图片关联数
        linked_images = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.image_assets ia
            JOIN {_P}.events e ON ia.event_id = e.id
            WHERE e.project_id = $1
        """, uuid.UUID(project_id))

        # 按月统计（最近12个月）
        month_rows = await conn.fetch(f"""
            SELECT to_char(event_time, 'YYYY-MM') as month, COUNT(*) as count
            FROM {_P}.events
            WHERE project_id = $1
              AND event_time >= NOW() - INTERVAL '12 months'
            GROUP BY month
            ORDER BY month DESC
        """, uuid.UUID(project_id))

        by_month = {r["month"]: r["count"] for r in month_rows}

    return {
        "total": total,
        "by_type": by_type,
        "linked_images": linked_images,
        "by_month": by_month,
    }


# ================================================================== #
#  D8.5.1 内部函数：自动事件生成（幂等）
#  供 checklist_service / issue_service 在主事务完成后调用
#  失败只记录 warning，不抛异常，不影响主业务
# ================================================================== #

logger = logging.getLogger(__name__)


async def create_auto_event(
    project_id: str,
    stage_id: str | None,
    task_id: str | None,
    event_type: str,
    title: str,
    description: str | None,
    source: str,
    ref_id: str,
) -> str | None:
    """
    自动事件生成（幂等）。

    使用 INSERT ... ON CONFLICT DO NOTHING 防止重复。
    部分唯一索引 idx_events_auto_checklist_ref / idx_events_auto_issue_ref
    保证同一 (source, ref_id) 只生成一条事件。

    返回：新插入事件的 ID（字符串），如果因冲突跳过则返回 None。
    异常：捕获所有异常并记录 warning，永不抛出。
    """
    try:
        pool = get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(f"""
                INSERT INTO {_P}.events
                    (project_id, stage_id, task_id, event_type, title,
                     description, source, ref_id)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT DO NOTHING
                RETURNING id
            """,
                uuid.UUID(project_id),
                uuid.UUID(stage_id) if stage_id else None,
                uuid.UUID(task_id) if task_id else None,
                event_type, title, description,
                source, uuid.UUID(ref_id),
            )
            if row:
                return str(row["id"])
            return None
    except Exception as e:
        logger.warning(
            "create_auto_event 失败: source=%s ref_id=%s error=%s",
            source, ref_id, e
        )
        return None


# ================================================================== #
#  内部工具
# ================================================================== #

def _row_to_dict(row) -> dict:
    if row is None:
        return None
    d = dict(row)
    for k in ("id", "project_id", "stage_id", "task_id", "ref_id"):
        if d.get(k) is not None:
            d[k] = str(d[k])
    for k in ("event_time", "created_at"):
        if d.get(k) is not None:
            d[k] = d[k].isoformat()
    return d


def _img_row_to_dict(row) -> dict:
    if row is None:
        return None
    d = dict(row)
    if d.get("id") is not None:
        d["id"] = str(d["id"])
    for k in ("taken_time", "created_at"):
        if d.get(k) is not None:
            d[k] = d[k].isoformat()
    return d
