"""
services/expense_service.py - 费用档案管理
职责：费用 CRUD、费用统计、费用与事件/材料关联
所属层：服务层
依据：D8 开发任务 — 费用档案模块（D8.4）
"""

import uuid
from datetime import date

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

_P = settings.DB_PROJECT_SCHEMA

# 允许的费用分类
EXPENSE_CATEGORIES = {
    "材料费", "人工费", "设计费", "家具费", "家电费", "其他费用",
}

# 允许的状态
EXPENSE_STATUSES = {
    "待支付", "已支付",
}

# 允许的支付方式
PAYMENT_METHODS = {
    "现金", "微信", "支付宝", "银行卡", "其他",
}


class ExpenseError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


async def create_expense(project_id: str, data: dict) -> dict:
    """创建费用记录"""
    category = data.get("category", "")
    if category not in EXPENSE_CATEGORIES:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"无效费用分类: {category}，可选: {', '.join(sorted(EXPENSE_CATEGORIES))}")

    status = data.get("status", "待支付")
    if status not in EXPENSE_STATUSES:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"无效费用状态: {status}，可选: {', '.join(sorted(EXPENSE_STATUSES))}")

    # 金额校验
    amount = data.get("amount")
    if amount is None or float(amount) < 0:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"金额必须 >= 0")

    # 支付方式校验（可选）
    payment_method = data.get("payment_method")
    if payment_method and payment_method not in PAYMENT_METHODS:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"无效支付方式: {payment_method}，可选: {', '.join(sorted(PAYMENT_METHODS))}")

    pool = get_pool()
    async with pool.acquire() as conn:
        # 校验 project_id 存在
        exists = await conn.fetchval(
            f"SELECT id FROM {_P}.projects WHERE id = $1", uuid.UUID(project_id))
        if not exists:
            raise ExpenseError(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")

        # 校验 event_id 存在且属于当前项目
        event_id = data.get("event_id")
        if event_id:
            ev_exists = await conn.fetchval(
                f"SELECT id FROM {_P}.events WHERE id = $1 AND project_id = $2",
                uuid.UUID(event_id), uuid.UUID(project_id))
            if not ev_exists:
                raise ExpenseError(ErrorCode.RECORD_NOT_FOUND,
                                   f"事件不存在或不属于当前项目: {event_id}")

        # 校验 material_id 存在且属于当前项目
        material_id = data.get("material_id")
        if material_id:
            mat_exists = await conn.fetchval(
                f"SELECT id FROM {_P}.material_records WHERE id = $1 AND project_id = $2",
                uuid.UUID(material_id), uuid.UUID(project_id))
            if not mat_exists:
                raise ExpenseError(ErrorCode.RECORD_NOT_FOUND,
                                   f"材料不存在或不属于当前项目: {material_id}")

        # 解析 payment_date
        parsed_date = None
        if data.get("payment_date"):
            try:
                parsed_date = date.fromisoformat(data["payment_date"])
            except (ValueError, TypeError):
                parsed_date = None

        row = await conn.fetchrow(f"""
            INSERT INTO {_P}.expense_records
                (project_id, event_id, material_id, category, name, amount,
                 payment_date, payee, payment_method, status, remark)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING id, project_id, event_id, material_id, category, name,
                      amount, payment_date, payee, payment_method, status,
                      remark, created_at, updated_at
        """,
            uuid.UUID(project_id),
            uuid.UUID(event_id) if event_id else None,
            uuid.UUID(material_id) if material_id else None,
            category,
            data["name"],
            float(amount),
            parsed_date,
            data.get("payee"),
            payment_method,
            status,
            data.get("remark"),
        )

    # D12.2: 未指定 event_id 时自动创建"费用记录"事件并回填关联
    result = _row_to_dict(row)
    if not event_id:
        from services.event_service import create_event
        try:
            event_title = f"【费用记录】{data['name']}"
            parts = [f"金额: ¥{float(amount):.2f}", f"分类: {category}"]
            if data.get("payee"):
                parts.append(f"付款对象: {data['payee']}")
            if payment_method:
                parts.append(f"支付方式: {payment_method}")
            event_desc = ", ".join(parts)

            new_event = await create_event(
                project_id=project_id,
                stage_id=None,
                task_id=None,
                event_type="费用记录",
                title=event_title,
                description=event_desc,
                event_time=parsed_date.isoformat() if parsed_date else None,
            )
            # 回填 event_id 到费用记录
            if new_event and new_event.get("id"):
                await _link_event_to_expense(str(row["id"]), new_event["id"])
                result["event_id"] = new_event["id"]
        except Exception:
            # 自动事件创建失败不影响主业务
            pass

    return result


async def get_expenses(project_id: str,
                       category: str | None = None,
                       status: str | None = None,
                       event_id: str | None = None,
                       material_id: str | None = None,
                       keyword: str | None = None,
                       page: int = 1,
                       page_size: int = 50) -> dict:
    """查询项目费用列表（分页 + 筛选）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        conditions = ["project_id = $1"]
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
        if material_id:
            conditions.append(f"material_id = ${idx}")
            params.append(uuid.UUID(material_id))
            idx += 1
        if keyword:
            conditions.append(f"(name ILIKE ${idx} OR payee ILIKE ${idx})")
            params.append(f"%{keyword}%")
            idx += 1

        where = " AND ".join(conditions)

        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM {_P}.expense_records WHERE {where}", *params)

        offset = (page - 1) * page_size
        rows = await conn.fetch(f"""
            SELECT id, project_id, event_id, material_id, category, name,
                   amount, payment_date, payee, payment_method, status,
                   remark, created_at, updated_at
            FROM {_P}.expense_records
            WHERE {where}
            ORDER BY payment_date DESC NULLS LAST, created_at DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """, *params, page_size, offset)

    items = [_row_to_dict(r) for r in rows]
    return {"list": items, "total": total, "page": page, "page_size": page_size}


async def get_expense_detail(expense_id: str) -> dict | None:
    """获取费用详情"""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(f"""
            SELECT id, project_id, event_id, material_id, category, name,
                   amount, payment_date, payee, payment_method, status,
                   remark, created_at, updated_at
            FROM {_P}.expense_records
            WHERE id = $1
        """, uuid.UUID(expense_id))

        if not row:
            return None

        return _row_to_dict(row)


async def update_expense(expense_id: str, updates: dict) -> dict:
    """更新费用记录"""
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchrow(
            f"SELECT id, project_id FROM {_P}.expense_records WHERE id = $1",
            uuid.UUID(expense_id))
        if not existing:
            raise ExpenseError(ErrorCode.RECORD_NOT_FOUND, f"费用记录不存在: {expense_id}")

        project_id = existing["project_id"]

        set_parts = []
        params = []
        idx = 1

        # 校验枚举字段
        if "category" in updates and updates["category"] is not None:
            if updates["category"] not in EXPENSE_CATEGORIES:
                raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                   f"无效费用分类: {updates['category']}")
            set_parts.append(f"category = ${idx}")
            params.append(updates["category"])
            idx += 1

        if "status" in updates and updates["status"] is not None:
            if updates["status"] not in EXPENSE_STATUSES:
                raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                   f"无效费用状态: {updates['status']}")
            set_parts.append(f"status = ${idx}")
            params.append(updates["status"])
            idx += 1

        # 支付方式校验
        if "payment_method" in updates and updates["payment_method"] is not None:
            if updates["payment_method"] not in PAYMENT_METHODS:
                raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                   f"无效支付方式: {updates['payment_method']}")
            set_parts.append(f"payment_method = ${idx}")
            params.append(updates["payment_method"])
            idx += 1

        # 金额校验
        if "amount" in updates and updates["amount"] is not None:
            if float(updates["amount"]) < 0:
                raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                   f"金额必须 >= 0")
            set_parts.append(f"amount = ${idx}")
            params.append(float(updates["amount"]))
            idx += 1

        # 文本字段
        text_fields = ["name", "payee", "remark"]
        for field in text_fields:
            if field in updates and updates[field] is not None:
                set_parts.append(f"{field} = ${idx}")
                params.append(updates[field])
                idx += 1

        # event_id（允许设为 null）
        if "event_id" in updates:
            eid = updates["event_id"]
            if eid:
                ev_exists = await conn.fetchval(
                    f"SELECT id FROM {_P}.events WHERE id = $1 AND project_id = $2",
                    uuid.UUID(eid), project_id)
                if not ev_exists:
                    raise ExpenseError(ErrorCode.RECORD_NOT_FOUND,
                                       f"事件不存在或不属于当前项目: {eid}")
                set_parts.append(f"event_id = ${idx}")
                params.append(uuid.UUID(eid))
            else:
                set_parts.append(f"event_id = ${idx}")
                params.append(None)
            idx += 1

        # material_id（允许设为 null）
        if "material_id" in updates:
            mid = updates["material_id"]
            if mid:
                mat_exists = await conn.fetchval(
                    f"SELECT id FROM {_P}.material_records WHERE id = $1 AND project_id = $2",
                    uuid.UUID(mid), project_id)
                if not mat_exists:
                    raise ExpenseError(ErrorCode.RECORD_NOT_FOUND,
                                       f"材料不存在或不属于当前项目: {mid}")
                set_parts.append(f"material_id = ${idx}")
                params.append(uuid.UUID(mid))
            else:
                set_parts.append(f"material_id = ${idx}")
                params.append(None)
            idx += 1

        # payment_date
        if "payment_date" in updates and updates["payment_date"]:
            try:
                parsed = date.fromisoformat(updates["payment_date"])
                set_parts.append(f"payment_date = ${idx}")
                params.append(parsed)
                idx += 1
            except (ValueError, TypeError):
                pass

        if not set_parts:
            row = await conn.fetchrow(
                f"SELECT * FROM {_P}.expense_records WHERE id = $1", uuid.UUID(expense_id))
            return _row_to_dict(row)

        set_parts.append("updated_at = now()")
        params.append(uuid.UUID(expense_id))
        query = f"""
            UPDATE {_P}.expense_records
            SET {', '.join(set_parts)}
            WHERE id = ${idx}
            RETURNING id, project_id, event_id, material_id, category, name,
                      amount, payment_date, payee, payment_method, status,
                      remark, created_at, updated_at
        """
        row = await conn.fetchrow(query, *params)

    return _row_to_dict(row)


async def delete_expense(expense_id: str) -> dict:
    """删除费用记录"""
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchval(
            f"SELECT id FROM {_P}.expense_records WHERE id = $1", uuid.UUID(expense_id))
        if not existing:
            raise ExpenseError(ErrorCode.RECORD_NOT_FOUND, f"费用记录不存在: {expense_id}")

        await conn.execute(
            f"DELETE FROM {_P}.expense_records WHERE id = $1", uuid.UUID(expense_id))

    return {"id": expense_id, "deleted": True}


async def get_expense_stats(project_id: str) -> dict:
    """获取项目费用统计（按分类汇总 + 按状态汇总 + 已支付/待支付金额）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        # 按分类统计（数量 + 金额）
        cat_rows = await conn.fetch(f"""
            SELECT category,
                   COUNT(*) as count,
                   COALESCE(SUM(amount), 0) as total_amount
            FROM {_P}.expense_records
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
            SELECT status, COUNT(*) as count, COALESCE(SUM(amount), 0) as amount
            FROM {_P}.expense_records
            WHERE project_id = $1
            GROUP BY status
        """, uuid.UUID(project_id))

        by_status = {}
        paid_amount = 0.0
        unpaid_amount = 0.0
        for r in status_rows:
            by_status[r["status"]] = r["count"]
            if r["status"] == "已支付":
                paid_amount = float(r["amount"])
            elif r["status"] == "待支付":
                unpaid_amount = float(r["amount"])

        # 汇总
        total = sum(item["count"] for item in by_category)
        total_amount = sum(item["total_amount"] for item in by_category)

    return {
        "total": total,
        "total_amount": round(total_amount, 2),
        "by_category": by_category,
        "by_status": by_status,
        "paid_amount": round(paid_amount, 2),
        "unpaid_amount": round(unpaid_amount, 2),
    }


# ============ 工具函数 ============

async def _link_event_to_expense(expense_id: str, event_id: str):
    """回填 event_id 到费用记录"""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"UPDATE {_P}.expense_records SET event_id = $1 WHERE id = $2",
            uuid.UUID(event_id), uuid.UUID(expense_id),
        )


def _row_to_dict(row) -> dict | None:
    if row is None:
        return None
    d = dict(row)
    for k in ("id", "project_id", "event_id", "material_id"):
        if d.get(k) is not None:
            d[k] = str(d[k])
    for k in ("amount",):
        if d.get(k) is not None:
            d[k] = float(d[k])
    for k in ("created_at", "updated_at"):
        if d.get(k) is not None:
            d[k] = d[k].isoformat()
    if d.get("payment_date") is not None:
        d["payment_date"] = d["payment_date"].isoformat()
    return d
