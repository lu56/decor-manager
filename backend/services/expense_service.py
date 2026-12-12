"""
services/expense_service.py - 费用档案管理（V2.4.1 双表模型）
职责：费用项目 CRUD、付款流水管理、费用统计、事件关联
所属层：服务层
依据：V2.4.1 费用档案升级 — expense_items + expense_payments 双表模型
迁移说明：
  - 旧表 expense_records 已废弃，全部操作改为 expense_items / expense_payments
  - 所有写操作使用 async with conn.transaction() 保证事务一致性
  - 事件创建内联到事务中，不再调用 create_event / create_auto_event
  - paid_amount / refund_amount 为缓存字段，由 _recalc_paid_amount 全量重算
"""

import logging
import uuid
from datetime import date

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

logger = logging.getLogger(__name__)
_P = settings.DB_PROJECT_SCHEMA

# 允许的费用分类
EXPENSE_CATEGORIES = {
    "材料费", "人工费", "设计费", "家具费", "家电费", "其他费用",
}

# 允许的费用状态（V2.4.1 四态生命周期）
EXPENSE_STATUSES = {
    "预算中", "已确认", "已完成", "已取消",
}

# 允许的支付方式
PAYMENT_METHODS = {
    "现金", "微信", "支付宝", "银行卡", "其他",
}

# 允许的付款阶段
PAYMENT_PHASES = {
    "定金", "进度款", "尾款", "全款", "历史付款",
}

# 旧状态 → 新状态 映射（入参兼容）
_STATUS_FORWARD = {
    "待支付": "预算中",
    "已支付": "已完成",
}


class ExpenseError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ================================================================== #
#  费用项目 CRUD
# ================================================================== #

async def create_expense(project_id: str, data: dict, operator: str | None = None) -> dict:
    """
    创建费用项目（expense_items）。
    事务内完成：INSERT expense_items → 内联创建 events → 回填 event_id。
    V2.5.0：operator 留痕（未传时 NULL，兼容旧调用）
    """
    category = data.get("category", "")
    if category not in EXPENSE_CATEGORIES:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"无效费用分类: {category}，可选: {', '.join(sorted(EXPENSE_CATEGORIES))}")

    # 状态兼容映射：旧值 → 新值
    raw_status = data.get("status", "预算中")
    status = _STATUS_FORWARD.get(raw_status, raw_status)
    if status not in EXPENSE_STATUSES:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"无效费用状态: {status}，可选: {', '.join(sorted(EXPENSE_STATUSES))}")

    # 预算金额校验
    budget_amount = data.get("budget_amount")
    if budget_amount is None:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, "缺少 budget_amount")
    budget_amount = float(budget_amount)
    if budget_amount < 0:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, "预算金额必须 >= 0")

    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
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

            # 1. INSERT expense_items
            row = await conn.fetchrow(f"""
                INSERT INTO {_P}.expense_items
                    (project_id, event_id, material_id, name, category,
                     budget_amount, paid_amount, refund_amount, status, remark, operator)
                VALUES ($1, $2, $3, $4, $5, $6, 0, 0, $7, $8, $9)
                RETURNING id, project_id, event_id, material_id, name, category,
                          budget_amount, paid_amount, refund_amount, status, remark, operator,
                          created_at, updated_at
            """,
                uuid.UUID(project_id),
                uuid.UUID(event_id) if event_id else None,
                uuid.UUID(material_id) if material_id else None,
                data.get("name"),
                category,
                budget_amount,
                status,
                data.get("remark"),
                operator,
            )

            expense_item_id = str(row["id"])

            # 2. 同事务创建 events（内联 SQL，不调用 create_event）
            event_title = f"【费用】{data.get('name', '')} ¥{budget_amount:.2f}"
            event_parts = [f"金额: ¥{budget_amount:.2f}", f"分类: {category}"]
            if data.get("payee"):
                event_parts.append(f"付款对象: {data['payee']}")
            event_desc = ", ".join(event_parts)

            event_row = await conn.fetchrow(f"""
                INSERT INTO {_P}.events
                    (project_id, event_type, title, description, event_time, source, ref_id, operator)
                VALUES ($1, $2, $3, $4, now(), $5, $6, $7)
                RETURNING id
            """,
                uuid.UUID(project_id), "费用", event_title, event_desc,
                "expense", uuid.UUID(expense_item_id), operator,
            )

            # 3. 若未指定 event_id，回填自动创建的事件
            linked_event_id = event_id
            if not linked_event_id and event_row:
                await conn.execute(
                    f"UPDATE {_P}.expense_items SET event_id = $1 WHERE id = $2",
                    event_row["id"], uuid.UUID(expense_item_id))
                linked_event_id = str(event_row["id"])

            result = _row_to_dict(row)
            result["event_id"] = linked_event_id
            return result


async def get_expenses(project_id: str,
                       category: str | None = None,
                       status: str | None = None,
                       event_id: str | None = None,
                       material_id: str | None = None,
                       keyword: str | None = None,
                       page: int = 1,
                       page_size: int = 50) -> dict:
    """查询项目费用列表（分页 + 筛选），返回 expense_items 兼容字段。"""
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
            # 兼容旧状态值
            mapped = _STATUS_FORWARD.get(status, status)
            conditions.append(f"status = ${idx}")
            params.append(mapped)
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
            conditions.append(f"(name ILIKE ${idx} OR remark ILIKE ${idx})")
            params.append(f"%{keyword}%")
            idx += 1

        where = " AND ".join(conditions)

        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM {_P}.expense_items WHERE {where}", *params)

        offset = (page - 1) * page_size
        rows = await conn.fetch(f"""
            SELECT e.id, e.project_id, e.event_id, e.material_id, e.name, e.category,
                   e.budget_amount, e.paid_amount, e.refund_amount, e.status, e.remark,
                   e.created_at, e.updated_at, e.operator,
                   COALESCE(NULLIF(u.display_name, ''), e.operator) AS operator_display
            FROM {_P}.expense_items e
            LEFT JOIN {_P}.users u ON u.username = e.operator
            WHERE {where}
            ORDER BY e.updated_at DESC, e.created_at DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """, *params, page_size, offset)

    items = [_row_to_dict(r) for r in rows]
    return {"list": items, "total": total, "page": page, "page_size": page_size}


async def get_expense_detail(expense_id: str) -> dict | None:
    """获取费用详情（含付款流水列表）。"""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(f"""
            SELECT e.id, e.project_id, e.event_id, e.material_id, e.name, e.category,
                   e.budget_amount, e.paid_amount, e.refund_amount, e.status, e.remark,
                   e.created_at, e.updated_at, e.operator,
                   COALESCE(NULLIF(u.display_name, ''), e.operator) AS operator_display
            FROM {_P}.expense_items e
            LEFT JOIN {_P}.users u ON u.username = e.operator
            WHERE e.id = $1
        """, uuid.UUID(expense_id))

        if not row:
            return None

        result = _row_to_dict(row)

        # 查询付款流水
        pay_rows = await conn.fetch(f"""
            SELECT p.id, p.amount, p.payment_phase, p.payment_date, p.payment_method,
                   p.is_refund, p.remark, p.created_at, p.updated_at, p.operator,
                   COALESCE(NULLIF(u.display_name, ''), p.operator) AS operator_display
            FROM {_P}.expense_payments p
            LEFT JOIN {_P}.users u ON u.username = p.operator
            WHERE p.expense_item_id = $1
            ORDER BY p.payment_date DESC, p.created_at DESC
        """, uuid.UUID(expense_id))

        result["payments"] = [_payment_to_dict(r) for r in pay_rows]
        return result


async def update_expense(expense_id: str, updates: dict) -> dict:
    """更新费用项目（expense_items），事务包裹。"""
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            existing = await conn.fetchrow(
                f"SELECT id, project_id FROM {_P}.expense_items WHERE id = $1",
                uuid.UUID(expense_id))
            if not existing:
                raise ExpenseError(ErrorCode.RECORD_NOT_FOUND, f"费用记录不存在: {expense_id}")

            project_id = existing["project_id"]

            set_parts = []
            params = []
            idx = 1

            # category 校验
            if "category" in updates and updates["category"] is not None:
                if updates["category"] not in EXPENSE_CATEGORIES:
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                       f"无效费用分类: {updates['category']}")
                set_parts.append(f"category = ${idx}")
                params.append(updates["category"])
                idx += 1

            # status 兼容映射
            if "status" in updates and updates["status"] is not None:
                raw = updates["status"]
                mapped = _STATUS_FORWARD.get(raw, raw)
                if mapped not in EXPENSE_STATUSES:
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                       f"无效费用状态: {raw}")
                set_parts.append(f"status = ${idx}")
                params.append(mapped)
                idx += 1

            # budget_amount 校验
            if "budget_amount" in updates and updates["budget_amount"] is not None:
                val = float(updates["budget_amount"])
                if val < 0:
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, "预算金额必须 >= 0")
                set_parts.append(f"budget_amount = ${idx}")
                params.append(val)
                idx += 1

            # 文本字段（name / remark）
            for field in ("name", "remark"):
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

            if not set_parts:
                row = await conn.fetchrow(
                    f"""SELECT id, project_id, event_id, material_id, name, category,
                              budget_amount, paid_amount, refund_amount, status, remark,
                              created_at, updated_at
                       FROM {_P}.expense_items WHERE id = $1""",
                    uuid.UUID(expense_id))
                return _row_to_dict(row)

            set_parts.append("updated_at = now()")
            params.append(uuid.UUID(expense_id))
            row = await conn.fetchrow(f"""
                UPDATE {_P}.expense_items
                SET {', '.join(set_parts)}
                WHERE id = ${idx}
                RETURNING id, project_id, event_id, material_id, name, category,
                          budget_amount, paid_amount, refund_amount, status, remark,
                          created_at, updated_at
            """, *params)

    return _row_to_dict(row)


async def delete_expense(expense_id: str) -> dict:
    """
    删除费用项目（级联删除付款流水 + 关联事件），事务包裹。
    删除顺序：付款事件 → 付款流水 → 费用事件 → 费用项目。
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            existing = await conn.fetchval(
                f"SELECT id FROM {_P}.expense_items WHERE id = $1",
                uuid.UUID(expense_id))
            if not existing:
                raise ExpenseError(ErrorCode.RECORD_NOT_FOUND, f"费用记录不存在: {expense_id}")

            # 1. 查询关联的付款流水 ID
            payment_rows = await conn.fetch(
                f"SELECT id FROM {_P}.expense_payments WHERE expense_item_id = $1",
                uuid.UUID(expense_id))
            payment_ids = [r["id"] for r in payment_rows]

            # 2. 删除付款事件
            if payment_ids:
                await conn.execute(f"""
                    DELETE FROM {_P}.events
                    WHERE source = 'expense_payment' AND ref_id = ANY($1::uuid[])
                """, payment_ids)

            # 3. 删除付款流水
            await conn.execute(
                f"DELETE FROM {_P}.expense_payments WHERE expense_item_id = $1",
                uuid.UUID(expense_id))

            # 4. 删除费用事件
            await conn.execute(
                f"DELETE FROM {_P}.events WHERE source = 'expense' AND ref_id = $1",
                uuid.UUID(expense_id))

            # 5. 删除费用项目
            await conn.execute(
                f"DELETE FROM {_P}.expense_items WHERE id = $1",
                uuid.UUID(expense_id))

    return {"id": expense_id, "deleted": True}


# ================================================================== #
#  费用统计
# ================================================================== #

async def get_expense_stats(project_id: str) -> dict:
    """
    获取项目费用统计。
    金额口径修正（P0-3）：
      - budget_amount = SUM(budget_amount)        预算总额
      - actual_amount = SUM(paid_amount - refund_amount)  实际支出
      - total_amount（兼容）= actual_amount
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        # 按分类统计（预算 + 实际支出）
        cat_rows = await conn.fetch(f"""
            SELECT category,
                   COUNT(*) as count,
                   COALESCE(SUM(budget_amount), 0) as budget_amount,
                   COALESCE(SUM(paid_amount - refund_amount), 0) as actual_amount
            FROM {_P}.expense_items
            WHERE project_id = $1
            GROUP BY category
            ORDER BY actual_amount DESC
        """, uuid.UUID(project_id))

        by_category = [
            {
                "category": r["category"],
                "count": r["count"],
                "budget_amount": float(r["budget_amount"]),
                "actual_amount": float(r["actual_amount"]),
                "total_amount": float(r["actual_amount"]),
            }
            for r in cat_rows
        ]

        # 按状态统计
        status_rows = await conn.fetch(f"""
            SELECT status, COUNT(*) as count
            FROM {_P}.expense_items
            WHERE project_id = $1
            GROUP BY status
        """, uuid.UUID(project_id))

        by_status = {r["status"]: r["count"] for r in status_rows}

        # 汇总
        summary = await conn.fetchrow(f"""
            SELECT
                COUNT(*) as total,
                COALESCE(SUM(budget_amount), 0) as total_budget,
                COALESCE(SUM(paid_amount - refund_amount), 0) as total_actual,
                COALESCE(SUM(paid_amount), 0) as total_paid,
                COALESCE(SUM(refund_amount), 0) as total_refund
            FROM {_P}.expense_items
            WHERE project_id = $1
        """, uuid.UUID(project_id))

        total = summary["total"]
        total_budget = float(summary["total_budget"])
        total_actual = float(summary["total_actual"])
        total_paid = float(summary["total_paid"])
        total_refund = float(summary["total_refund"])

        # V2.4.2：读取项目总预算 projects.budget_total
        # 注意区分：
        #   total_budget       = SUM(expense_items.budget_amount)  费用项预算之和
        #   budget_total       = projects.budget_total             项目级总预算（可为 NULL）
        proj_row = await conn.fetchrow(
            f"SELECT budget_total FROM {_P}.projects WHERE id = $1",
            uuid.UUID(project_id),
        )
        budget_total = proj_row["budget_total"] if proj_row else None
        budget_total = float(budget_total) if budget_total is not None else None

    # 基于项目总预算的派生字段（budget_total 为 NULL 时返回 None，前端做兜底）
    if budget_total is None:
        remaining_budget = None
        budget_usage_rate = None
        budget_status = None
    else:
        remaining_budget = round(budget_total - total_paid, 2)
        budget_usage_rate = round(total_paid / budget_total * 100, 1) if budget_total > 0 else 0.0
        # 三态：<80% 正常 / 80%-100% 接近 / >=100% 超出
        if budget_usage_rate >= 100:
            budget_status = "over"
        elif budget_usage_rate >= 80:
            budget_status = "approaching"
        else:
            budget_status = "normal"

    return {
        "total": total,
        "total_amount": round(total_actual, 2),
        "total_budget": round(total_budget, 2),
        "total_paid": round(total_paid, 2),
        "total_refund": round(total_refund, 2),
        "by_category": by_category,
        "by_status": by_status,
        "paid_amount": round(total_paid, 2),
        "unpaid_amount": round(max(total_budget - total_paid, 0), 2),
        # V2.4.2 新增（项目总预算维度）
        "budget_total": budget_total,
        "remaining_budget": remaining_budget,
        "budget_usage_rate": budget_usage_rate,
        "budget_status": budget_status,
    }


# ================================================================== #
#  付款流水 CRUD
# ================================================================== #

async def create_payment(expense_item_id: str, data: dict, operator: str | None = None) -> dict:
    """
    创建付款流水（expense_payments），事务包裹。
    事务内完成：INSERT expense_payments → 内联创建 events → _recalc_paid_amount。
    V2.5.0：operator 留痕
    """
    amount = data.get("amount")
    if amount is None:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, "缺少 amount")
    amount = float(amount)
    if amount <= 0:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, "付款金额必须 > 0")

    payment_phase = data.get("payment_phase", "")
    if payment_phase not in PAYMENT_PHASES:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"无效付款阶段: {payment_phase}，可选: {', '.join(sorted(PAYMENT_PHASES))}")

    payment_date_str = data.get("payment_date")
    if not payment_date_str:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, "payment_date 为必填")
    try:
        parsed_date = date.fromisoformat(payment_date_str)
    except (ValueError, TypeError):
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, f"payment_date 格式无效: {payment_date_str}")

    payment_method = data.get("payment_method")
    if payment_method and payment_method not in PAYMENT_METHODS:
        raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                           f"无效支付方式: {payment_method}，可选: {', '.join(sorted(PAYMENT_METHODS))}")

    is_refund = data.get("is_refund", False)

    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            # 查询费用项目信息
            ei = await conn.fetchrow(
                f"SELECT id, project_id, name, paid_amount, refund_amount FROM {_P}.expense_items WHERE id = $1",
                uuid.UUID(expense_item_id))
            if not ei:
                raise ExpenseError(ErrorCode.RECORD_NOT_FOUND,
                                   f"费用项目不存在: {expense_item_id}")

            proj_id = ei["project_id"]
            expense_name = ei["name"] or ""

            # 退款预检：退款金额不能超过净支出（已付 - 已退款）
            if is_refund:
                current_paid = float(ei["paid_amount"])
                current_refund = float(ei["refund_amount"])
                net_paid = current_paid - current_refund
                if net_paid < amount:
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                       f"退款金额 ¥{amount:.2f} 超过可退金额 ¥{net_paid:.2f}（已付¥{current_paid:.2f} - 已退¥{current_refund:.2f}）")

            # 1. INSERT expense_payments
            row = await conn.fetchrow(f"""
                INSERT INTO {_P}.expense_payments
                    (project_id, expense_item_id, amount, payment_phase,
                     payment_date, payment_method, is_refund, remark, operator)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                RETURNING id, project_id, expense_item_id, amount, payment_phase,
                          payment_date, payment_method, is_refund, remark, operator,
                          created_at, updated_at
            """,
                proj_id,
                uuid.UUID(expense_item_id),
                amount,
                payment_phase,
                parsed_date,
                payment_method,
                is_refund,
                data.get("remark"),
                operator,
            )

            payment_id = str(row["id"])

            # 2. 同事务创建 events（内联 SQL）
            event_type = "退款" if is_refund else "付款"
            event_title = f"【{event_type}】{expense_name} - {payment_phase} ¥{amount:.2f}"

            await conn.fetchrow(f"""
                INSERT INTO {_P}.events
                    (project_id, event_type, title, description, event_time, source, ref_id, operator)
                    VALUES ($1, $2, $3, $4, now(), $5, $6, $7)
                    ON CONFLICT DO NOTHING
                    RETURNING id
            """,
                proj_id, event_type, event_title, None,
                "expense_payment", uuid.UUID(payment_id), operator,
            )

            # 3. 全量重算 paid_amount / refund_amount
            await _recalc_paid_amount(conn, expense_item_id)

            # 获取更新后的缓存值
            updated = await conn.fetchrow(
                f"SELECT paid_amount, refund_amount FROM {_P}.expense_items WHERE id = $1",
                uuid.UUID(expense_item_id))

            result = _payment_to_dict(row)
            result["paid_amount"] = float(updated["paid_amount"])
            result["refund_amount"] = float(updated["refund_amount"])
            return result


async def update_payment(payment_id: str, data: dict) -> dict:
    """
    更新付款流水，同步事件标题，事务包裹。
    事务内完成：UPDATE expense_payments → 同步 events.title → _recalc_paid_amount。
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            existing = await conn.fetchrow(
                f"""SELECT id, project_id, expense_item_id, amount, payment_phase,
                          payment_date, payment_method, is_refund, remark
                   FROM {_P}.expense_payments WHERE id = $1""",
                uuid.UUID(payment_id))
            if not existing:
                raise ExpenseError(ErrorCode.RECORD_NOT_FOUND, f"付款流水不存在: {payment_id}")

            expense_item_id = str(existing["expense_item_id"])
            proj_id = existing["project_id"]
            is_refund = existing["is_refund"]

            set_parts = []
            params = []
            idx = 1

            # amount
            if "amount" in data and data["amount"] is not None:
                val = float(data["amount"])
                if val <= 0:
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID, "付款金额必须 > 0")
                set_parts.append(f"amount = ${idx}")
                params.append(val)
                idx += 1

            # payment_phase
            if "payment_phase" in data and data["payment_phase"] is not None:
                if data["payment_phase"] not in PAYMENT_PHASES:
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                       f"无效付款阶段: {data['payment_phase']}")
                set_parts.append(f"payment_phase = ${idx}")
                params.append(data["payment_phase"])
                idx += 1

            # payment_date
            if "payment_date" in data and data["payment_date"] is not None:
                try:
                    parsed = date.fromisoformat(data["payment_date"])
                except (ValueError, TypeError):
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                       f"payment_date 格式无效: {data['payment_date']}")
                set_parts.append(f"payment_date = ${idx}")
                params.append(parsed)
                idx += 1

            # payment_method
            if "payment_method" in data and data["payment_method"] is not None:
                if data["payment_method"] not in PAYMENT_METHODS:
                    raise ExpenseError(ErrorCode.PARAM_ENUM_INVALID,
                                       f"无效支付方式: {data['payment_method']}")
                set_parts.append(f"payment_method = ${idx}")
                params.append(data["payment_method"])
                idx += 1

            # is_refund
            if "is_refund" in data and data["is_refund"] is not None:
                is_refund = data["is_refund"]
                set_parts.append(f"is_refund = ${idx}")
                params.append(is_refund)
                idx += 1

            # remark
            if "remark" in data and data["remark"] is not None:
                set_parts.append(f"remark = ${idx}")
                params.append(data["remark"])
                idx += 1

            if not set_parts:
                return _payment_to_dict(existing)

            set_parts.append("updated_at = now()")
            params.append(uuid.UUID(payment_id))
            row = await conn.fetchrow(f"""
                UPDATE {_P}.expense_payments
                SET {', '.join(set_parts)}
                WHERE id = ${idx}
                RETURNING id, project_id, expense_item_id, amount, payment_phase,
                          payment_date, payment_method, is_refund, remark,
                          created_at, updated_at
            """, *params)

            # 同步事件标题
            expense_name = await conn.fetchval(
                f"SELECT name FROM {_P}.expense_items WHERE id = $1",
                existing["expense_item_id"])

            event_type = "退款" if is_refund else "付款"
            new_title = f"【{event_type}】{expense_name or ''} - {row['payment_phase']} ¥{float(row['amount']):.2f}"

            await conn.execute(f"""
                UPDATE {_P}.events
                SET title = $1
                WHERE source = 'expense_payment' AND ref_id = $2
            """, new_title, uuid.UUID(payment_id))

            # 全量重算
            await _recalc_paid_amount(conn, expense_item_id)

            updated = await conn.fetchrow(
                f"SELECT paid_amount, refund_amount FROM {_P}.expense_items WHERE id = $1",
                uuid.UUID(expense_item_id))

            result = _payment_to_dict(row)
            result["paid_amount"] = float(updated["paid_amount"])
            result["refund_amount"] = float(updated["refund_amount"])
            return result


async def delete_payment(payment_id: str) -> dict:
    """
    删除付款流水，事务包裹。
    事务内完成：删除事件 → 删除流水 → _recalc_paid_amount。
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            existing = await conn.fetchrow(
                f"SELECT id, expense_item_id FROM {_P}.expense_payments WHERE id = $1",
                uuid.UUID(payment_id))
            if not existing:
                raise ExpenseError(ErrorCode.RECORD_NOT_FOUND, f"付款流水不存在: {payment_id}")

            expense_item_id = str(existing["expense_item_id"])

            # 1. 删除付款事件
            await conn.execute(
                f"DELETE FROM {_P}.events WHERE source = 'expense_payment' AND ref_id = $1",
                uuid.UUID(payment_id))

            # 2. 删除付款流水
            await conn.execute(
                f"DELETE FROM {_P}.expense_payments WHERE id = $1",
                uuid.UUID(payment_id))

            # 3. 全量重算
            await _recalc_paid_amount(conn, expense_item_id)

            updated = await conn.fetchrow(
                f"SELECT paid_amount, refund_amount FROM {_P}.expense_items WHERE id = $1",
                uuid.UUID(expense_item_id))

    return {
        "id": payment_id,
        "deleted": True,
        "paid_amount": float(updated["paid_amount"]),
        "refund_amount": float(updated["refund_amount"]),
    }


async def get_payments(expense_item_id: str) -> dict:
    """查询付款流水列表。"""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT p.id, p.project_id, p.expense_item_id, p.amount, p.payment_phase,
                   p.payment_date, p.payment_method, p.is_refund, p.remark,
                   p.created_at, p.updated_at, p.operator,
                   COALESCE(NULLIF(u.display_name, ''), p.operator) AS operator_display
            FROM {_P}.expense_payments p
            LEFT JOIN {_P}.users u ON u.username = p.operator
            WHERE p.expense_item_id = $1
            ORDER BY p.payment_date DESC, p.created_at DESC
        """, uuid.UUID(expense_item_id))

    items = [_payment_to_dict(r) for r in rows]
    return {"items": items, "total": len(items)}


# ================================================================== #
#  内部工具函数
# ================================================================== #

async def _recalc_paid_amount(conn, expense_item_id: str):
    """
    全量重算 expense_items.paid_amount / refund_amount 缓存字段。

    规则（禁止增量扣减）：
      paid_amount   = SUM(amount) WHERE is_refund = false
      refund_amount = SUM(amount) WHERE is_refund = true

    使用同一 conn 执行，确保在事务内。
    """
    await conn.execute(f"""
        UPDATE {_P}.expense_items
        SET paid_amount = COALESCE(
                (SELECT SUM(amount) FROM {_P}.expense_payments
                 WHERE expense_item_id = $1 AND is_refund = false), 0),
            refund_amount = COALESCE(
                (SELECT SUM(amount) FROM {_P}.expense_payments
                 WHERE expense_item_id = $1 AND is_refund = true), 0),
            updated_at = now()
        WHERE id = $1
    """, uuid.UUID(expense_item_id))


def _row_to_dict(row) -> dict | None:
    """expense_items 行转 dict，附加兼容字段 amount + payment_status。"""
    if row is None:
        return None
    d = dict(row)
    # UUID → str
    for k in ("id", "project_id", "event_id", "material_id"):
        if d.get(k) is not None:
            d[k] = str(d[k])
    # Decimal → float
    for k in ("budget_amount", "paid_amount", "refund_amount"):
        if d.get(k) is not None:
            d[k] = float(d[k])
    # datetime → iso str
    for k in ("created_at", "updated_at"):
        if d.get(k) is not None:
            d[k] = d[k].isoformat()

    # 兼容字段：amount = budget_amount
    d["amount"] = d.get("budget_amount", 0.0)

    # 实际支出 = paid_amount - refund_amount
    d["actual_amount"] = d.get("paid_amount", 0.0) - d.get("refund_amount", 0.0)

    # 计算付款状态（不落库，系统计算）
    paid = d.get("paid_amount", 0.0)
    refund = d.get("refund_amount", 0.0)
    budget = d.get("budget_amount", 0.0)
    if paid == 0:
        ps = "未支付"
    elif paid < budget:
        ps = "部分支付"
    else:
        ps = "已支付"
    if refund > 0:
        ps += "（有退款）"
    d["payment_status"] = ps

    return d


def _payment_to_dict(row) -> dict | None:
    """expense_payments 行转 dict。"""
    if row is None:
        return None
    d = dict(row)
    for k in ("id", "project_id", "expense_item_id"):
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
