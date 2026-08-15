"""
services/material_service.py - 材料档案管理
职责：材料 CRUD、材料统计、材料与事件关联
所属层：服务层
依据：D8 开发任务 — 材料档案模块
"""

import uuid
from datetime import datetime, date

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

_P = settings.DB_PROJECT_SCHEMA

# 允许的材料分类
MATERIAL_CATEGORIES = {
    "瓷砖", "地板", "水管", "电线", "五金", "灯具", "家具", "家电",
}

# 允许的状态
MATERIAL_STATUSES = {
    "待购买", "已购买", "已收货", "已安装",
}


class MaterialError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


async def create_material(project_id: str, data: dict) -> dict:
    """创建材料记录"""
    category = data.get("category", "")
    if category not in MATERIAL_CATEGORIES:
        raise MaterialError(ErrorCode.PARAM_ENUM_INVALID,
                            f"无效材料分类: {category}，可选: {', '.join(sorted(MATERIAL_CATEGORIES))}")

    status = data.get("status", "待购买")
    if status not in MATERIAL_STATUSES:
        raise MaterialError(ErrorCode.PARAM_ENUM_INVALID,
                            f"无效材料状态: {status}，可选: {', '.join(sorted(MATERIAL_STATUSES))}")

    pool = get_pool()
    async with pool.acquire() as conn:
        # 校验 project_id 存在
        exists = await conn.fetchval(
            f"SELECT id FROM {_P}.projects WHERE id = $1", uuid.UUID(project_id))
        if not exists:
            raise MaterialError(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")

        # 校验 event_id 存在（如果传了）
        event_id = data.get("event_id")
        if event_id:
            ev_exists = await conn.fetchval(
                f"SELECT id FROM {_P}.events WHERE id = $1", uuid.UUID(event_id))
            if not ev_exists:
                raise MaterialError(ErrorCode.RECORD_NOT_FOUND, f"事件不存在: {event_id}")

        # 解析 purchase_date
        parsed_date = None
        if data.get("purchase_date"):
            try:
                parsed_date = date.fromisoformat(data["purchase_date"])
            except (ValueError, TypeError):
                parsed_date = None

        # 自动计算 total_price（如果未提供但有 unit_price 和 quantity）
        unit_price = data.get("unit_price")
        quantity = data.get("quantity")
        total_price = data.get("total_price")
        if total_price is None and unit_price is not None and quantity is not None:
            total_price = round(unit_price * quantity, 2)

        row = await conn.fetchrow(f"""
            INSERT INTO {_P}.material_records
                (project_id, event_id, category, name, brand, model, specification,
                 supplier, unit_price, quantity, unit, total_price,
                 purchase_date, status, remark)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
            RETURNING id, project_id, event_id, category, name, brand, model,
                      specification, supplier, unit_price, quantity, unit,
                      total_price, purchase_date, status, remark, created_at, updated_at
        """,
            uuid.UUID(project_id),
            uuid.UUID(event_id) if event_id else None,
            category,
            data["name"],
            data.get("brand"),
            data.get("model"),
            data.get("specification"),
            data.get("supplier"),
            unit_price,
            quantity,
            data.get("unit"),
            total_price,
            parsed_date,
            status,
            data.get("remark"),
        )

    # D12.1: 未指定 event_id 时自动创建"材料购买"事件并回填关联
    result = _row_to_dict(row)
    if not event_id:
        from services.event_service import create_event
        try:
            material_name = data["name"]
            brand_str = f" {data.get('brand', '')}" if data.get("brand") else ""
            event_title = f"【材料购买】{material_name}{brand_str}".strip()
            parts = [f"分类: {category}"]
            if data.get("specification"):
                parts.append(f"规格: {data['specification']}")
            if data.get("supplier"):
                parts.append(f"供应商: {data['supplier']}")
            if total_price is not None:
                parts.append(f"总价: ¥{total_price}")
            event_desc = ", ".join(parts)

            new_event = await create_event(
                project_id=project_id,
                stage_id=None,
                task_id=None,
                event_type="材料购买",
                title=event_title,
                description=event_desc,
                event_time=parsed_date.isoformat() if parsed_date else None,
            )
            # 回填 event_id 到材料记录
            if new_event and new_event.get("id"):
                await _link_event_to_material(str(row["id"]), new_event["id"])
                result["event_id"] = new_event["id"]
        except Exception:
            # 自动事件创建失败不影响主业务
            pass

    return result


async def get_materials(project_id: str,
                        category: str | None = None,
                        status: str | None = None,
                        event_id: str | None = None,
                        keyword: str | None = None,
                        page: int = 1,
                        page_size: int = 50) -> dict:
    """查询项目材料列表（分页 + 筛选）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        conditions = [f"project_id = $1"]
        params = [uuid.UUID(project_id)]
        idx = 2

        if category:
            conditions.append(f"category = ${idx}")
            params.append(category)
            idx += 1
        if status:
            conditions.append(f"status = ${idx}")
            params.append(status)
            idx += 1
        if event_id:
            conditions.append(f"event_id = ${idx}")
            params.append(uuid.UUID(event_id))
            idx += 1
        if keyword:
            conditions.append(f"(name ILIKE ${idx} OR brand ILIKE ${idx} OR model ILIKE ${idx})")
            params.append(f"%{keyword}%")
            idx += 1

        where = " AND ".join(conditions)

        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM {_P}.material_records WHERE {where}", *params)

        offset = (page - 1) * page_size
        rows = await conn.fetch(f"""
            SELECT id, project_id, event_id, category, name, brand, model,
                   specification, supplier, unit_price, quantity, unit,
                   total_price, purchase_date, status, remark, created_at, updated_at
            FROM {_P}.material_records
            WHERE {where}
            ORDER BY
                CASE status
                    WHEN '待购买' THEN 1
                    WHEN '已购买' THEN 2
                    WHEN '已收货' THEN 3
                    WHEN '已安装' THEN 4
                    ELSE 5
                END,
                purchase_date DESC NULLS LAST,
                created_at DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """, *params, page_size, offset)

    items = [_row_to_dict(r) for r in rows]
    return {"list": items, "total": total, "page": page, "page_size": page_size}


async def get_material_detail(material_id: str) -> dict | None:
    """获取材料详情"""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(f"""
            SELECT id, project_id, event_id, category, name, brand, model,
                   specification, supplier, unit_price, quantity, unit,
                   total_price, purchase_date, status, remark, created_at, updated_at
            FROM {_P}.material_records
            WHERE id = $1
        """, uuid.UUID(material_id))

        if not row:
            return None

        result = _row_to_dict(row)
        # D8.10: 材料关联知识
        try:
            from services.knowledge_service import match_by_material
            result["related_knowledge"] = match_by_material(row["name"])
        except Exception:
            result["related_knowledge"] = []
        # D8.12: 材料决策辅助（购买关注点 + 验收关注点）
        try:
            from services.knowledge_service import get_material_decision
            result["decision_support"] = get_material_decision(row["name"])
        except Exception:
            result["decision_support"] = {"buy_tips": [], "acceptance_tips": []}
        return result


async def update_material(material_id: str, updates: dict) -> dict:
    """更新材料记录"""
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchval(
            f"SELECT id FROM {_P}.material_records WHERE id = $1", uuid.UUID(material_id))
        if not existing:
            raise MaterialError(ErrorCode.RECORD_NOT_FOUND, f"材料记录不存在: {material_id}")

        set_parts = []
        params = []
        idx = 1

        # 校验枚举字段
        if "category" in updates and updates["category"] is not None:
            if updates["category"] not in MATERIAL_CATEGORIES:
                raise MaterialError(ErrorCode.PARAM_ENUM_INVALID,
                                    f"无效材料分类: {updates['category']}")
            set_parts.append(f"category = ${idx}")
            params.append(updates["category"])
            idx += 1

        if "status" in updates and updates["status"] is not None:
            if updates["status"] not in MATERIAL_STATUSES:
                raise MaterialError(ErrorCode.PARAM_ENUM_INVALID,
                                    f"无效材料状态: {updates['status']}")
            set_parts.append(f"status = ${idx}")
            params.append(updates["status"])
            idx += 1

        # 文本字段
        text_fields = ["name", "brand", "model", "specification", "supplier", "unit", "remark"]
        for field in text_fields:
            if field in updates and updates[field] is not None:
                set_parts.append(f"{field} = ${idx}")
                params.append(updates[field])
                idx += 1

        # 数值字段
        num_fields = ["unit_price", "quantity", "total_price"]
        for field in num_fields:
            if field in updates and updates[field] is not None:
                set_parts.append(f"{field} = ${idx}")
                params.append(float(updates[field]))
                idx += 1

        # event_id（允许设为 null）
        if "event_id" in updates:
            set_parts.append(f"event_id = ${idx}")
            params.append(uuid.UUID(updates["event_id"]) if updates["event_id"] else None)
            idx += 1

        # purchase_date
        if "purchase_date" in updates and updates["purchase_date"]:
            try:
                parsed = date.fromisoformat(updates["purchase_date"])
                set_parts.append(f"purchase_date = ${idx}")
                params.append(parsed)
                idx += 1
            except (ValueError, TypeError):
                pass

        if not set_parts:
            row = await conn.fetchrow(
                f"SELECT * FROM {_P}.material_records WHERE id = $1", uuid.UUID(material_id))
            return _row_to_dict(row)

        # 自动计算 total_price
        set_parts.append(f"updated_at = now()")
        params.append(uuid.UUID(material_id))
        query = f"""
            UPDATE {_P}.material_records
            SET {', '.join(set_parts)}
            WHERE id = ${idx}
            RETURNING id, project_id, event_id, category, name, brand, model,
                      specification, supplier, unit_price, quantity, unit,
                      total_price, purchase_date, status, remark, created_at, updated_at
        """
        row = await conn.fetchrow(query, *params)

    return _row_to_dict(row)


async def delete_material(material_id: str) -> dict:
    """删除材料记录"""
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchval(
            f"SELECT id FROM {_P}.material_records WHERE id = $1", uuid.UUID(material_id))
        if not existing:
            raise MaterialError(ErrorCode.RECORD_NOT_FOUND, f"材料记录不存在: {material_id}")

        await conn.execute(
            f"DELETE FROM {_P}.material_records WHERE id = $1", uuid.UUID(material_id))

    return {"id": material_id, "deleted": True}


async def get_material_stats(project_id: str) -> dict:
    """获取项目材料统计（按分类汇总 + 按状态汇总 + 总金额）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        # 按分类统计（数量 + 金额）
        cat_rows = await conn.fetch(f"""
            SELECT category,
                   COUNT(*) as count,
                   COALESCE(SUM(total_price), 0) as total_amount
            FROM {_P}.material_records
            WHERE project_id = $1
            GROUP BY category
            ORDER BY total_amount DESC
        """, uuid.UUID(project_id))

        by_category = [
            {"category": r["category"], "count": r["count"],
             "total_amount": float(r["total_amount"])}
            for r in cat_rows
        ]

        # 按状态统计
        status_rows = await conn.fetch(f"""
            SELECT status, COUNT(*) as count
            FROM {_P}.material_records
            WHERE project_id = $1
            GROUP BY status
        """, uuid.UUID(project_id))

        by_status = {r["status"]: r["count"] for r in status_rows}

        # 汇总
        total = sum(item["count"] for item in by_category)
        total_amount = sum(item["total_amount"] for item in by_category)

        # 关联事件数
        linked_events = await conn.fetchval(f"""
            SELECT COUNT(DISTINCT event_id) FROM {_P}.material_records
            WHERE project_id = $1 AND event_id IS NOT NULL
        """, uuid.UUID(project_id))

    return {
        "total": total,
        "total_amount": round(total_amount, 2),
        "by_category": by_category,
        "by_status": by_status,
        "linked_events": linked_events,
    }


# ============ 工具函数 ============

async def _link_event_to_material(material_id: str, event_id: str):
    """回填 event_id 到材料记录"""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"UPDATE {_P}.material_records SET event_id = $1 WHERE id = $2",
            uuid.UUID(event_id), uuid.UUID(material_id),
        )


def _row_to_dict(row) -> dict | None:
    if row is None:
        return None
    d = dict(row)
    for k in ("id", "project_id", "event_id"):
        if d.get(k) is not None:
            d[k] = str(d[k])
    for k in ("unit_price", "quantity", "total_price"):
        if d.get(k) is not None:
            d[k] = float(d[k])
    for k in ("created_at", "updated_at"):
        if d.get(k) is not None:
            d[k] = d[k].isoformat()
    if d.get("purchase_date") is not None:
        d["purchase_date"] = d["purchase_date"].isoformat()
    return d
