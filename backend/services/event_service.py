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
                       event_time: str | None, operator: str | None = None) -> dict:
    """创建装修事件（V2.5.0 operator 留痕）"""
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
                (project_id, stage_id, task_id, event_type, title, description, event_time, operator)
            VALUES ($1, $2, $3, $4, $5, $6, COALESCE($7, now()), $8)
            RETURNING id, project_id, stage_id, task_id, event_type, title,
                      description, event_time, created_at, source, ref_id, operator
        """,
            uuid.UUID(project_id),
            uuid.UUID(stage_id) if stage_id else None,
            uuid.UUID(task_id) if task_id else None,
            event_type, title, description, parsed_time, operator,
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
                    (SELECT count(*) FROM {_P}.expense_items ei WHERE ei.event_id = e.id) AS expense_count,
                    (SELECT COALESCE(SUM(ei2.paid_amount - ei2.refund_amount), 0) FROM {_P}.expense_items ei2 WHERE ei2.event_id = e.id) AS expense_total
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
                    (SELECT count(*) FROM {_P}.expense_items ei WHERE ei.event_id = e.id) AS expense_count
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
            f"UPDATE {_P}.expense_items SET event_id = NULL WHERE event_id = $1",
            uuid.UUID(event_id))

        await conn.execute(
            f"DELETE FROM {_P}.events WHERE id = $1", uuid.UUID(event_id))

    return {"id": event_id, "deleted": True}


async def get_event_timeline(project_id: str,
                              event_type: str | None = None,
                              source: str | None = None,
                              page: int = 1,
                              page_size: int = 50) -> dict:
    """
    D12.4: 事件时间线聚合查询
    按日期分组返回事件 + 关联资源摘要（图片/材料/费用/阶段名/任务名）
    一条查询拿到所有信息，替代前端逐条查详情
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        conditions = [f"e.project_id = $1"]
        params = [uuid.UUID(project_id)]
        idx = 2

        if event_type:
            conditions.append(f"e.event_type = ${idx}")
            params.append(event_type)
            idx += 1
        if source:
            conditions.append(f"e.source = ${idx}")
            params.append(source)
            idx += 1

        where = " AND ".join(conditions)

        # 总数
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM {_P}.events e WHERE {where}", *params)

        # 统计：图片/材料/费用总数 + 自动/手动事件数
        stats_row = await conn.fetchrow(f"""
            SELECT
                (SELECT COUNT(*) FROM {_P}.image_assets ia
                 JOIN {_P}.events e2 ON ia.event_id = e2.id
                 WHERE e2.project_id = $1) AS images,
                (SELECT COUNT(*) FROM {_P}.material_records mr
                 WHERE mr.project_id = $1 AND mr.event_id IS NOT NULL) AS materials,
                (SELECT COUNT(*) FROM {_P}.expense_items ei
                 WHERE ei.project_id = $1 AND ei.event_id IS NOT NULL) AS expenses,
                (SELECT COUNT(*) FROM {_P}.events WHERE project_id = $1
                 AND source != 'manual') AS auto_count,
                (SELECT COUNT(*) FROM {_P}.events WHERE project_id = $1
                 AND source = 'manual') AS manual_count
        """, uuid.UUID(project_id))

        # 分页查询事件 + 关联资源计数
        offset = (page - 1) * page_size
        rows = await conn.fetch(f"""
            SELECT e.id, e.project_id, e.stage_id, e.task_id, e.event_type,
                   e.title, e.description, e.event_time, e.created_at,
                   e.source, e.ref_id,
                   s.name AS stage_name,
                   tk.name AS task_name,
                   (SELECT count(*) FROM {_P}.image_assets ia WHERE ia.event_id = e.id) AS image_count,
                   (SELECT count(*) FROM {_P}.material_records mr WHERE mr.event_id = e.id) AS material_count,
                    (SELECT count(*) FROM {_P}.expense_items ei WHERE ei.event_id = e.id) AS expense_count,
                    (SELECT COALESCE(SUM(ei.paid_amount - ei.refund_amount), 0) FROM {_P}.expense_items ei
                     WHERE ei.event_id = e.id) AS expense_total,
                   (SELECT COALESCE(SUM(mr.total_price), 0) FROM {_P}.material_records mr
                    WHERE mr.event_id = e.id) AS material_total
            FROM {_P}.events e
            LEFT JOIN {_P}.stage_instances s ON s.id = e.stage_id
            LEFT JOIN {_P}.task_instances tk ON tk.id = e.task_id
            WHERE {where}
            ORDER BY e.event_time DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """, *params, page_size, offset)

        # 获取每条事件的关联资源摘要（图片缩略图 + 材料摘要 + 费用摘要）
        event_ids = [r["id"] for r in rows]

        # 批量查图片摘要（每个事件最多3张）
        image_map = {}
        if event_ids:
            img_rows = await conn.fetch(f"""
                SELECT event_id, id, file_name, file_path
                FROM {_P}.image_assets
                WHERE event_id = ANY($1::uuid[])
                ORDER BY created_at DESC
            """, event_ids)
            for ir in img_rows:
                eid = str(ir["event_id"])
                if eid not in image_map:
                    image_map[eid] = []
                if len(image_map[eid]) < 3:  # 每事件最多3张缩略图
                    image_map[eid].append({
                        "id": str(ir["id"]),
                        "file_name": ir["file_name"],
                        "file_path": ir["file_path"],
                    })

        # 批量查材料摘要
        material_map = {}
        if event_ids:
            mat_rows = await conn.fetch(f"""
                SELECT event_id, name, brand, total_price
                FROM {_P}.material_records
                WHERE event_id = ANY($1::uuid[])
                ORDER BY created_at DESC
            """, event_ids)
            for mr in mat_rows:
                eid = str(mr["event_id"])
                if eid not in material_map:
                    material_map[eid] = []
                if len(material_map[eid]) < 3:
                    material_map[eid].append({
                        "name": mr["name"],
                        "brand": mr["brand"],
                        "total_price": float(mr["total_price"]) if mr["total_price"] else None,
                    })

        # 批量查费用摘要
        expense_map = {}
        if event_ids:
            exp_rows = await conn.fetch(f"""
                SELECT event_id, name, budget_amount, paid_amount, refund_amount, category
                FROM {_P}.expense_items
                WHERE event_id = ANY($1::uuid[])
                ORDER BY created_at DESC
            """, event_ids)
            for er in exp_rows:
                eid = str(er["event_id"])
                if eid not in expense_map:
                    expense_map[eid] = []
                if len(expense_map[eid]) < 3:
                    budget = float(er["budget_amount"]) if er["budget_amount"] else 0
                    paid = float(er["paid_amount"]) if er["paid_amount"] else 0
                    refund = float(er["refund_amount"]) if er["refund_amount"] else 0
                    expense_map[eid].append({
                        "name": er["name"],
                        "amount": budget,
                        "budget_amount": budget,
                        "paid_amount": paid,
                        "refund_amount": refund,
                        "actual_amount": round(paid - refund, 2),
                        "category": er["category"],
                    })

    # 按日期分组
    from collections import OrderedDict
    timeline_groups = OrderedDict()
    for r in rows:
        # 按 event_time 的日期部分分组
        ev_time = r["event_time"]
        date_str = ev_time.strftime("%Y-%m-%d") if ev_time else "未知日期"

        if date_str not in timeline_groups:
            # 计算星期
            import datetime as _dt
            try:
                dt = _dt.datetime.strptime(date_str, "%Y-%m-%d")
                weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
                weekday = weekdays[dt.weekday()]
            except Exception:
                weekday = ""

            timeline_groups[date_str] = {
                "date": date_str,
                "weekday": weekday,
                "events": [],
            }

        eid_str = str(r["id"])
        timeline_groups[date_str]["events"].append({
            "id": eid_str,
            "event_type": r["event_type"],
            "title": r["title"],
            "description": r["description"],
            "event_time": ev_time.isoformat() if ev_time else None,
            "source": r["source"] or "manual",
            "ref_id": str(r["ref_id"]) if r["ref_id"] else None,
            "stage_name": r["stage_name"],
            "task_name": r["task_name"],
            "image_count": r["image_count"],
            "material_count": r["material_count"],
            "expense_count": r["expense_count"],
            "expense_total": float(r["expense_total"]) if r["expense_total"] else 0,
            "material_total": float(r["material_total"]) if r["material_total"] else 0,
            "image_thumbnails": image_map.get(eid_str, []),
            "material_summary": material_map.get(eid_str, []),
            "expense_summary": expense_map.get(eid_str, []),
        })

    return {
        "total": total,
        "stats": {
            "images": stats_row["images"],
            "materials": stats_row["materials"],
            "expenses": stats_row["expenses"],
            "auto_count": stats_row["auto_count"],
            "manual_count": stats_row["manual_count"],
        },
        "timeline": list(timeline_groups.values()),
        "page": page,
        "page_size": page_size,
    }


async def get_event_stats(project_id: str) -> dict:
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
