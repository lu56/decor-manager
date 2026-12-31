"""
services/payout_v2_service.py — V3.0.0 家庭装修费用管理服务层
模型：stages(阶段) → categories(分类) → expenses(费用/合同)
      payments(多次付款) + refunds(退款/收入，独立记录不改原支出)
隔离：沿用 payout_session Cookie 鉴权与 decor_payout_* 表族（routers/payouts_v2.py 调用）
"""

import io
import os
import uuid
from datetime import date
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from database import get_pool
from config import settings
from services.payout_service import (  # 复用 V2.7.0 图片校验与常量
    PayoutError, _validate_image, MAX_PAYOUT_IMAGE_SIZE, _DATA_ROOT,
)

_S = settings.DB_PROJECT_SCHEMA
PAY_TYPES = ["定金", "预付款", "首付款", "进度款", "中期款", "尾款", "追加款", "其他付款"]
PAY_METHODS = ["微信", "支付宝", "银行转账", "现金", "刷卡", "其他"]


# ================= 阶段 / 分类 =================

async def list_stages(include_inactive: bool = False) -> list[dict]:
    pool = get_pool()
    where = "" if include_inactive else "WHERE s.is_active"
    rows = await pool.fetch(f"""
        SELECT s.id, s.name, s.sort_order, s.is_active, s.remark,
               s.progress_status, s.created_at, s.updated_at
        FROM {_S}.decor_payout_stages s
        {where}
        ORDER BY s.sort_order, s.created_at
    """)
    out = []
    for r in rows:
        d = dict(r)
        d["id"] = str(d["id"])
        for k in ("created_at", "updated_at"):
            if d[k]:
                d[k] = d[k].isoformat()
        cats = await pool.fetch(f"""
            SELECT id, name, sort_order, is_active
            FROM {_S}.decor_payout_categories
            WHERE stage_id = $1 {'AND is_active' if not include_inactive else ''}
            ORDER BY sort_order, created_at""", d["id"])
        d["categories"] = [{"id": str(c["id"]), "name": c["name"],
                            "sort_order": c["sort_order"], "is_active": c["is_active"]} for c in cats]
        out.append(d)
    return out


async def create_stage(name: str, sort_order: int | None, operator: str | None) -> dict:
    pool = get_pool()
    name = (name or "").strip()
    if not name:
        raise PayoutError(3101, "阶段名不能为空")
    if await pool.fetchval(f"SELECT 1 FROM {_S}.decor_payout_stages WHERE name = $1", name):
        raise PayoutError(3102, "阶段名已存在")
    so = sort_order or (await pool.fetchval(
        f"SELECT COALESCE(MAX(sort_order), 0) + 1 FROM {_S}.decor_payout_stages"))
    row = await pool.fetchrow(f"""
        INSERT INTO {_S}.decor_payout_stages (name, sort_order, operator, remark)
        VALUES ($1, $2, $3, NULL) RETURNING id, name, sort_order, is_active""",
        name, so, operator)
    d = dict(row)
    d["id"] = str(d["id"])
    d["categories"] = []
    return d


async def update_stage(stage_id: str, data: dict) -> None:
    pool = get_pool()
    sets, params, idx = [], [], 1
    for col in ("name", "sort_order", "is_active", "remark", "progress_status"):
        if col in data and data[col] is not None:
            sets.append(f"{col} = ${idx}")
            params.append(data[col])
            idx += 1
    if not sets:
        return
    sets.append("updated_at = now()")
    params.append(uuid.UUID(stage_id))
    n = await pool.execute(f"UPDATE {_S}.decor_payout_stages SET {', '.join(sets)} WHERE id = ${idx}", *params)
    if n == "UPDATE 0":
        raise PayoutError(3201, "阶段不存在")


async def delete_stage(stage_id: str) -> None:
    pool = get_pool()
    sid = uuid.UUID(stage_id)
    n_exp = await pool.fetchval(
        f"SELECT count(*) FROM {_S}.decor_payout_expenses WHERE stage_id = $1", sid)
    if n_exp:
        raise PayoutError(3301, f"该阶段下有 {n_exp} 条费用记录，请先移走或改用「停用」")
    n_cat = await pool.fetchval(
        f"SELECT count(*) FROM {_S}.decor_payout_categories WHERE stage_id = $1", sid)
    await pool.execute(f"DELETE FROM {_S}.decor_payout_stages WHERE id = $1", sid)
    print(f"delete stage: {n_cat} categories cascade")


async def create_category(stage_id: str, name: str, sort_order: int | None) -> dict:
    pool = get_pool()
    name = (name or "").strip()
    if not name:
        raise PayoutError(3101, "分类名不能为空")
    sid = uuid.UUID(stage_id)
    if not await pool.fetchval(f"SELECT 1 FROM {_S}.decor_payout_stages WHERE id = $1", sid):
        raise PayoutError(3201, "阶段不存在")
    if await pool.fetchval(
            f"SELECT 1 FROM {_S}.decor_payout_categories WHERE stage_id = $1 AND name = $2", sid, name):
        raise PayoutError(3102, "该阶段下分类名已存在")
    so = sort_order or (await pool.fetchval(
        f"SELECT COALESCE(MAX(sort_order), 0) + 1 FROM {_S}.decor_payout_categories WHERE stage_id = $1", sid))
    row = await pool.fetchrow(f"""
        INSERT INTO {_S}.decor_payout_categories (stage_id, name, sort_order)
        VALUES ($1, $2, $3) RETURNING id, name, sort_order, is_active""",
        sid, name, so)
    d = dict(row)
    d["id"] = str(d["id"])
    return d


async def update_category(cat_id: str, data: dict) -> None:
    pool = get_pool()
    sets, params, idx = [], [], 1
    for col in ("name", "sort_order", "is_active", "stage_id"):
        if col in data and data[col] is not None:
            sets.append(f"{col} = ${idx}")
            params.append(uuid.UUID(data[col]) if col == "stage_id" else data[col])
            idx += 1
    if not sets:
        return
    sets.append("updated_at = now()")
    params.append(uuid.UUID(cat_id))
    n = await pool.execute(f"UPDATE {_S}.decor_payout_categories SET {', '.join(sets)} WHERE id = ${idx}", *params)
    if n == "UPDATE 0":
        raise PayoutError(3202, "分类不存在")


async def delete_category(cat_id: str) -> None:
    pool = get_pool()
    cid = uuid.UUID(cat_id)
    n_exp = await pool.fetchval(
        f"SELECT count(*) FROM {_S}.decor_payout_expenses WHERE category_id = $1", cid)
    if n_exp:
        raise PayoutError(3302, f"该分类下有 {n_exp} 条费用记录，请先移走或改用「停用」")
    await pool.execute(f"DELETE FROM {_S}.decor_payout_categories WHERE id = $1", cid)


# ================= 费用 =================

def _exp_status(paid: float, refund: float, contract: float) -> str:
    if paid <= 0:
        return "未付款"
    if paid >= contract and contract > 0:
        return "已付清" + ("（有退款）" if refund > 0 else "")
    return "部分付款"


def _exp_row(r, cats: dict, stages: dict) -> dict:
    d = dict(r)
    d["id"] = str(d["id"])
    d["stage_id"] = str(d["stage_id"]) if d["stage_id"] else None
    d["category_id"] = str(d["category_id"]) if d["category_id"] else None
    d["stage_name"] = stages.get(d["stage_id"])
    d["category_name"] = cats.get(d["category_id"])
    d["contract_amount"] = float(d["contract_amount"] or 0)
    d["paid"] = float(d.get("paid") or 0)
    d["refund"] = float(d.get("refund") or 0)
    d["refund_display"] = d["refund"]
    d["pending"] = round(max(d["contract_amount"] - d["paid"], 0), 2)
    d["net"] = round(d["paid"] - d["refund"], 2)
    d["photo_count"] = d.get("photo_count") or 0
    d["payment_count"] = d.get("payment_count") or 0
    d["status"] = _exp_status(d["paid"], d["refund"], d["contract_amount"])
    for k in ("expense_date",):
        if d[k]:
            d[k] = d[k].isoformat()
    for k in ("created_at", "updated_at"):
        if d[k]:
            d[k] = d[k].isoformat()
    # 展示名：display_name 为空时回退账号
    d["operator_display"] = d.pop("display_name", None) or d.pop("operator_display", None) or d.get("operator")
    return d


async def list_expenses(filters: dict) -> list[dict]:
    pool = get_pool()
    where, params, idx = ["1=1"], [], 1
    if filters.get("stage_id"):
        where.append(f"e.stage_id = ${idx}")
        params.append(uuid.UUID(filters["stage_id"]))
        idx += 1
    if filters.get("category_id"):
        where.append(f"e.category_id = ${idx}")
        params.append(uuid.UUID(filters["category_id"]))
        idx += 1
    if filters.get("vendor"):
        where.append(f"e.vendor ILIKE ${idx}")
        params.append(f"%{filters['vendor']}%")
        idx += 1
    if filters.get("q"):
        where.append(f"(e.name ILIKE ${idx} OR e.vendor ILIKE ${idx})")
        params.append(f"%{filters['q']}%")
        idx += 1
    if filters.get("date_from"):
        where.append(f"e.expense_date >= ${idx}")
        params.append(filters["date_from"])
        idx += 1
    if filters.get("date_to"):
        where.append(f"e.expense_date <= ${idx}")
        params.append(filters["date_to"])
        idx += 1
    order = "e.created_at DESC"
    if filters.get("sort") == "amount":
        order = "e.contract_amount DESC"
    elif filters.get("sort") == "date":
        order = "e.expense_date DESC NULLS LAST, e.created_at DESC"

    w = " AND ".join(where)
    rows = await pool.fetch(f"""
        SELECT e.*, u.display_name AS operator_display,
               COALESCE(p.paid, 0) AS paid, COALESCE(p.cnt, 0) AS payment_count,
               COALESCE(rf.refund, 0) AS refund,
               COALESCE(ph.photo_count, 0) AS photo_count
        FROM {_S}.decor_payout_expenses e
        LEFT JOIN {_S}.decor_payout_users u ON u.username = e.operator
        LEFT JOIN (SELECT expense_id, SUM(amount) paid, COUNT(*) cnt
                   FROM {_S}.decor_payout_payments GROUP BY expense_id) p ON p.expense_id = e.id
        LEFT JOIN (SELECT expense_id, SUM(amount) refund
                   FROM {_S}.decor_payout_refunds GROUP BY expense_id) rf ON rf.expense_id = e.id
        LEFT JOIN (SELECT owner_id, COUNT(*) photo_count FROM {_S}.decor_payout_images
                   WHERE owner_type = 'expense' GROUP BY owner_id) ph ON ph.owner_id = e.id
        WHERE {w} ORDER BY {order}""", *params)

    cats: dict = {}
    stages: dict = {}
    if rows:
        cat_rows = await pool.fetch(f"SELECT id, name FROM {_S}.decor_payout_categories")
        cats = {str(c["id"]): c["name"] for c in cat_rows}
        stage_rows = await pool.fetch(f"SELECT id, name FROM {_S}.decor_payout_stages")
        stages = {str(s["id"]): s["name"] for s in stage_rows}
    out = [_exp_row(r, cats, stages) for r in rows]

    # 状态筛选在计算后做（status 是派生值）
    st = filters.get("status")
    if st:
        out = [e for e in out if e["status"] == st or (st == "部分付款" and e["status"].startswith("部分"))]
    return out


async def get_expense(expense_id: str) -> dict | None:
    pool = get_pool()
    rows = await pool.fetch(f"""
        SELECT e.*, u.display_name AS operator_display,
               COALESCE(p.paid, 0) AS paid, COALESCE(p.cnt, 0) AS payment_count,
               COALESCE(rf.refund, 0) AS refund,
               COALESCE(ph.photo_count, 0) AS photo_count
        FROM {_S}.decor_payout_expenses e
        LEFT JOIN {_S}.decor_payout_users u ON u.username = e.operator
        LEFT JOIN (SELECT expense_id, SUM(amount) paid, COUNT(*) cnt
                   FROM {_S}.decor_payout_payments GROUP BY expense_id) p ON p.expense_id = e.id
        LEFT JOIN (SELECT expense_id, SUM(amount) refund
                   FROM {_S}.decor_payout_refunds GROUP BY expense_id) rf ON rf.expense_id = e.id
        LEFT JOIN (SELECT owner_id, COUNT(*) photo_count FROM {_S}.decor_payout_images
                   WHERE owner_type = 'expense' GROUP BY owner_id) ph ON ph.owner_id = e.id
        WHERE e.id = $1""", uuid.UUID(expense_id))
    if not rows:
        return None
    d = _exp_row(rows[0], {}, {})
    if d["category_id"] or d["stage_id"]:
        cat = await pool.fetchval(
            f"SELECT name FROM {_S}.decor_payout_categories WHERE id = $1",
            uuid.UUID(d["category_id"])) if d["category_id"] else None
        stg = await pool.fetchval(
            f"SELECT name FROM {_S}.decor_payout_stages WHERE id = $1",
            uuid.UUID(d["stage_id"])) if d["stage_id"] else None
        d["category_name"], d["stage_name"] = cat, stg
    # 付款与退款列表
    d["payments"] = await list_payments(expense_id)
    d["refunds"] = await list_refunds(expense_id=expense_id)
    d["images"] = await list_images("expense", d["id"])
    return d


async def create_expense(data: dict, operator: str) -> dict:
    pool = get_pool()
    name = (data.get("name") or "").strip()
    if not name:
        raise PayoutError(3101, "费用名称不能为空")
    contract = float(data.get("contract_amount") or 0)
    if contract < 0:
        raise PayoutError(3103, "金额不能为负")
    stage_id = uuid.UUID(data["stage_id"]) if data.get("stage_id") else None
    category_id = uuid.UUID(data["category_id"]) if data.get("category_id") else None
    d = data.get("expense_date") or None
    if d:
        try:
            d = date.fromisoformat(str(d))
        except ValueError:
            raise PayoutError(2202, f"日期格式无效: {d}")
    row = await pool.fetchrow(f"""
        INSERT INTO {_S}.decor_payout_expenses
            (stage_id, category_id, name, vendor, contract_amount, expense_date, remark, operator)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        RETURNING id""", stage_id, category_id, name,
        (data.get("vendor") or "").strip() or None, contract, d, data.get("remark"), operator)
    return {"id": str(row["id"])}


async def update_expense(expense_id: str, data: dict) -> None:
    pool = get_pool()
    sets, params, idx = [], [], 1
    for col in ("name", "vendor", "contract_amount", "expense_date", "remark"):
        if col in data and data[col] is not None:
            sets.append(f"{col} = ${idx}")
            v = data[col]
            if col == "contract_amount":
                if float(v) < 0:
                    raise PayoutError(3103, "金额不能为负")
                v = float(v)
            if col == "expense_date":
                try:
                    v = date.fromisoformat(str(v))
                except ValueError:
                    raise PayoutError(2202, f"日期格式无效: {v}")
            if col in ("name", "vendor"):
                v = (str(v) or "").strip() or None
                if col == "name" and not v:
                    raise PayoutError(3101, "费用名称不能为空")
            params.append(v)
            idx += 1
    for col in ("stage_id", "category_id"):
        if col in data:  # 显式传 null 表示清除
            sets.append(f"{col} = ${idx}")
            params.append(uuid.UUID(data[col]) if data[col] else None)
            idx += 1
    if not sets:
        return
    sets.append("updated_at = now()")
    params.append(uuid.UUID(expense_id))
    n = await pool.execute(f"UPDATE {_S}.decor_payout_expenses SET {', '.join(sets)} WHERE id = ${idx}", *params)
    if n == "UPDATE 0":
        raise PayoutError(3203, "费用不存在")


async def delete_expense(expense_id: str) -> None:
    pool = get_pool()
    eid = uuid.UUID(expense_id)
    # 图片物理文件随行删除（owner_type='expense'）
    imgs = await pool.fetch(
        f"SELECT file_path FROM {_S}.decor_payout_images WHERE owner_type = 'expense' AND owner_id = $1", eid)
    await pool.execute(f"DELETE FROM {_S}.decor_payout_expenses WHERE id = $1", eid)
    for g in imgs:
        try:
            os.remove(os.path.join(_DATA_ROOT, g["file_path"]))
        except OSError:
            pass


# ================= 付款 =================

async def list_payments(expense_id: str) -> list[dict]:
    pool = get_pool()
    rows = await pool.fetch(f"""
        SELECT p.*, u.display_name AS operator_display
        FROM {_S}.decor_payout_payments p
        LEFT JOIN {_S}.decor_payout_users u ON u.username = p.operator
        WHERE p.expense_id = $1 ORDER BY p.pay_date, p.created_at""",
        uuid.UUID(expense_id))
    out = []
    for r in rows:
        d = dict(r)
        d["id"] = str(d["id"])
        d["expense_id"] = str(d["expense_id"])
        d["amount"] = float(d["amount"])
        d["pay_date"] = d["pay_date"].isoformat()
        if d["created_at"]:
            d["created_at"] = d["created_at"].isoformat()
        out.append(d)
    return out


async def create_payment(expense_id: str, data: dict, operator: str) -> dict:
    pool = get_pool()
    eid = uuid.UUID(expense_id)
    if not await pool.fetchval(f"SELECT 1 FROM {_S}.decor_payout_expenses WHERE id = $1", eid):
        raise PayoutError(3203, "费用不存在")
    amount = float(data.get("amount") or 0)
    if amount <= 0:
        raise PayoutError(2201, "付款金额必须 > 0")
    pay_type = data.get("pay_type") or "其他付款"
    pm = data.get("pay_method") or None
    pd = data.get("pay_date") or date.today().isoformat()
    try:
        pd = date.fromisoformat(str(pd))
    except ValueError:
        raise PayoutError(2202, f"日期格式无效: {pd}")
    row = await pool.fetchrow(f"""
        INSERT INTO {_S}.decor_payout_payments (expense_id, pay_type, amount, pay_date, pay_method, remark, operator)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING id, pay_type, amount, pay_date, pay_method, remark""", eid, pay_type, amount, pd, pm,
        data.get("remark"), operator)
    d = dict(row)
    d["id"] = str(d["id"])
    d["amount"] = float(d["amount"])
    d["pay_date"] = d["pay_date"].isoformat()
    return d


async def update_payment(payment_id: str, data: dict) -> None:
    pool = get_pool()
    sets, params, idx = [], [], 1
    for col in ("pay_type", "pay_method", "remark"):
        if col in data and data[col] is not None:
            sets.append(f"{col} = ${idx}")
            params.append(str(data[col]).strip() or None)
            idx += 1
    for col in ("amount",):
        if col in data and data[col] is not None:
            if float(data[col]) <= 0:
                raise PayoutError(2201, "付款金额必须 > 0")
            sets.append(f"{col} = ${idx}")
            params.append(float(data[col]))
            idx += 1
    if "pay_date" in data and data["pay_date"]:
        try:
            v = date.fromisoformat(str(data["pay_date"]))
        except ValueError:
            raise PayoutError(2202, f"日期格式无效: {data['pay_date']}")
        sets.append(f"pay_date = ${idx}")
        params.append(v)
        idx += 1
    if not sets:
        return
    sets.append("updated_at = now()")
    params.append(uuid.UUID(payment_id))
    n = await pool.execute(f"UPDATE {_S}.decor_payout_payments SET {', '.join(sets)} WHERE id = ${idx}", *params)
    if n == "UPDATE 0":
        raise PayoutError(3204, "付款记录不存在")


async def delete_payment(payment_id: str) -> None:
    pool = get_pool()
    await pool.execute(f"DELETE FROM {_S}.decor_payout_payments WHERE id = $1", uuid.UUID(payment_id))


# ================= 退款 =================

async def list_refunds(expense_id: str | None = None, stage_id: str | None = None,
                       limit: int | None = None) -> list[dict]:
    pool = get_pool()
    where, params = ["1=1"], []
    if expense_id:
        where.append("r.expense_id = $%d" % (len(params) + 1))
        params.append(uuid.UUID(expense_id))
    if stage_id:
        where.append("r.stage_id = $%d" % (len(params) + 1))
        params.append(uuid.UUID(stage_id))
    lim = f" LIMIT {int(limit)}" if limit else ""
    rows = await pool.fetch(f"""
        SELECT r.*, u.display_name AS operator_display, s.name AS stage_name
        FROM {_S}.decor_payout_refunds r
        LEFT JOIN {_S}.decor_payout_users u ON u.username = r.operator
        LEFT JOIN {_S}.decor_payout_stages s ON s.id = r.stage_id
        WHERE {' AND '.join(where)} ORDER BY r.refund_date DESC, r.created_at DESC{lim}""", *params)
    out = []
    for r in rows:
        d = dict(r)
        d["id"] = str(d["id"])
        d["expense_id"] = str(d["expense_id"]) if d["expense_id"] else None
        d["stage_id"] = str(d["stage_id"]) if d["stage_id"] else None
        d["amount"] = float(d["amount"])
        d["refund_date"] = d["refund_date"].isoformat()
        if d["created_at"]:
            d["created_at"] = d["created_at"].isoformat()
        out.append(d)
    return out


async def create_refund(data: dict, operator: str) -> dict:
    pool = get_pool()
    name = (data.get("name") or "").strip()
    if not name:
        raise PayoutError(3101, "退款名称不能为空")
    amount = float(data.get("amount") or 0)
    if amount <= 0:
        raise PayoutError(2201, "退款金额必须 > 0")
    rd = data.get("refund_date") or date.today().isoformat()
    try:
        rd = date.fromisoformat(str(rd))
    except ValueError:
        raise PayoutError(2202, f"日期格式无效: {rd}")
    expense_id = uuid.UUID(data["expense_id"]) if data.get("expense_id") else None
    if expense_id and not await pool.fetchval(
            f"SELECT 1 FROM {_S}.decor_payout_expenses WHERE id = $1", expense_id):
        raise PayoutError(3203, "关联的费用不存在")
    stage_id = uuid.UUID(data["stage_id"]) if data.get("stage_id") else None
    if not stage_id and expense_id:
        stage_id = await pool.fetchval(
            f"SELECT stage_id FROM {_S}.decor_payout_expenses WHERE id = $1", expense_id)
    row = await pool.fetchrow(f"""
        INSERT INTO {_S}.decor_payout_refunds
            (expense_id, stage_id, name, refund_source, amount, refund_date, refund_method, remark, operator)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        RETURNING id""", expense_id, stage_id, name,
        (data.get("refund_source") or "").strip() or None, amount, rd,
        data.get("refund_method"), data.get("remark"), operator)
    return {"id": str(row["id"])}


async def update_refund(refund_id: str, data: dict) -> None:
    pool = get_pool()
    sets, params, idx = [], [], 1
    for col in ("name", "refund_source", "refund_method", "remark"):
        if col in data and data[col] is not None:
            sets.append(f"{col} = ${idx}")
            params.append(str(data[col]).strip() or None)
            idx += 1
    if "amount" in data and data["amount"] is not None:
        if float(data["amount"]) <= 0:
            raise PayoutError(2201, "退款金额必须 > 0")
        sets.append(f"amount = ${idx}")
        params.append(float(data["amount"]))
        idx += 1
    if "refund_date" in data and data["refund_date"]:
        try:
            v = date.fromisoformat(str(data["refund_date"]))
        except ValueError:
            raise PayoutError(2202, f"日期格式无效: {data['refund_date']}")
        sets.append(f"refund_date = ${idx}")
        params.append(v)
        idx += 1
    if not sets:
        return
    sets.append("updated_at = now()")
    params.append(uuid.UUID(refund_id))
    n = await pool.execute(f"UPDATE {_S}.decor_payout_refunds SET {', '.join(sets)} WHERE id = ${idx}", *params)
    if n == "UPDATE 0":
        raise PayoutError(3205, "退款记录不存在")


async def delete_refund(refund_id: str) -> None:
    pool = get_pool()
    rid = uuid.UUID(refund_id)
    imgs = await pool.fetch(
        f"SELECT file_path FROM {_S}.decor_payout_images WHERE owner_type = 'refund' AND owner_id = $1", rid)
    await pool.execute(f"DELETE FROM {_S}.decor_payout_refunds WHERE id = $1", rid)
    for g in imgs:
        try:
            os.remove(os.path.join(_DATA_ROOT, g["file_path"]))
        except OSError:
            pass


# ================= 图片（owner 模式） =================

async def upload_image(owner_type: str, owner_id: str, file_name: str,
                       file_data: bytes, mime_type: str) -> dict:
    if owner_type not in ("expense", "refund"):
        raise PayoutError(2301, "图片仅支持挂在费用或退款上")
    if len(file_data) > MAX_PAYOUT_IMAGE_SIZE:
        raise PayoutError(2302, "文件过大，最大 20MB")
    ext = _validate_image(file_name, mime_type)
    oid = uuid.UUID(owner_id)
    pool = get_pool()
    table = "decor_payout_expenses" if owner_type == "expense" else "decor_payout_refunds"
    if not await pool.fetchval(f"SELECT 1 FROM {_S}.{table} WHERE id = $1", oid):
        raise PayoutError(3203, "关联记录不存在")
    stored = f"{uuid.uuid4().hex}{ext}"
    rel = f"payout/{owner_type}/{owner_id}/{stored}"
    abs_dir = os.path.join(_DATA_ROOT, "payout", owner_type, owner_id)
    os.makedirs(abs_dir, exist_ok=True)
    with open(os.path.join(abs_dir, stored), "wb") as f:
        f.write(file_data)
    row = await pool.fetchrow(f"""
        INSERT INTO {_S}.decor_payout_images (record_id, owner_type, owner_id, file_name, file_path, file_size)
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING id, file_name, file_size""",
        uuid.UUID(int=0), owner_type, oid, file_name, rel, len(file_data))
    d = dict(row)
    d["id"] = str(d["id"])
    d["owner_type"] = owner_type
    d["owner_id"] = owner_id
    return d


async def list_images(owner_type: str, owner_id: str) -> list[dict]:
    pool = get_pool()
    rows = await pool.fetch(f"""
        SELECT id, file_name, file_size, created_at FROM {_S}.decor_payout_images
        WHERE owner_type = $1 AND owner_id = $2 ORDER BY created_at""",
        owner_type, uuid.UUID(owner_id))
    return [{"id": str(r["id"]), "file_name": r["file_name"], "file_size": r["file_size"]}
            for r in rows]


# ================= 仪表盘 / 统计 =================

async def dashboard() -> dict:
    pool = get_pool()
    budget = float(await pool.fetchval(
        f"SELECT value FROM {_S}.decor_payout_settings WHERE key = 'budget_total'") or 650000)
    contract = float(await pool.fetchval(
        f"SELECT COALESCE(SUM(contract_amount), 0) FROM {_S}.decor_payout_expenses") or 0)
    paid = float(await pool.fetchval(
        f"SELECT COALESCE(SUM(amount), 0) FROM {_S}.decor_payout_payments") or 0)
    refund = float(await pool.fetchval(
        f"SELECT COALESCE(SUM(amount), 0) FROM {_S}.decor_payout_refunds") or 0)
    net = round(paid - refund, 2)
    pending = round(max(contract - paid, 0), 2)

    # 阶段统计（含占比）
    stage_rows = await pool.fetch(f"""
        SELECT s.id, s.name, s.sort_order, s.progress_status,
               COALESCE(e.n_exp, 0) AS n_exp, COALESCE(e.n_contract, 0) AS n_contract,
               COALESCE(p.n_paid, 0) AS n_paid, COALESCE(r.n_refund, 0) AS n_refund
        FROM {_S}.decor_payout_stages s
        LEFT JOIN (SELECT stage_id, COUNT(*) n_exp, SUM(contract_amount) n_contract
                   FROM {_S}.decor_payout_expenses GROUP BY stage_id) e ON e.stage_id = s.id
        LEFT JOIN (SELECT e2.stage_id, SUM(p2.amount) n_paid
                   FROM {_S}.decor_payout_payments p2
                   JOIN {_S}.decor_payout_expenses e2 ON e2.id = p2.expense_id
                   GROUP BY e2.stage_id) p ON p.stage_id = s.id
        LEFT JOIN (SELECT stage_id, SUM(amount) n_refund FROM {_S}.decor_payout_refunds
                   GROUP BY stage_id) r ON r.stage_id = s.id
        WHERE s.is_active ORDER BY s.sort_order""")
    stages_stat = []
    for r in stage_rows:
        item = {k: (str(r[k]) if k == "id" else float(r[k])
                    if k not in ("name", "sort_order", "progress_status") else r[k])
                for k in r.keys()}
        item["net"] = round(item["n_paid"] - item["n_refund"], 2)
        item["share"] = round(item["net"] / net * 100, 1) if net else 0.0
        stages_stat.append(item)

    # 状态金额分布
    status_rows = await pool.fetch(f"""
        SELECT e.id,
               COALESCE(p.paid, 0) paid, COALESCE(rf.refund, 0) refund, e.contract_amount
        FROM {_S}.decor_payout_expenses e
        LEFT JOIN (SELECT expense_id, SUM(amount) paid FROM {_S}.decor_payout_payments
                   GROUP BY expense_id) p ON p.expense_id = e.id
        LEFT JOIN (SELECT expense_id, SUM(amount) refund FROM {_S}.decor_payout_refunds
                   GROUP BY expense_id) rf ON rf.expense_id = e.id""")
    paid_amt = partial_amt = none_amt = 0.0
    for r in status_rows:
        c, p = float(r["contract_amount"]), float(r["paid"])
        if p <= 0:
            none_amt += c
        elif p >= c and c > 0:
            paid_amt += p
        else:
            partial_amt += c
    recent_changes = await _recent_changes(pool)
    recent_images = await _recent_images(pool)
    return {
        "budget_total": budget, "contract_total": contract, "paid_total": paid,
        "refund_total": refund, "net_total": net, "pending_total": pending,
        "budget_usage": round(net / budget * 100, 1) if budget else 0.0,
        "remain": round(budget - net, 2),
        "stages": stages_stat,
        "status_amount": {"已付清": round(paid_amt, 2), "部分付款": round(partial_amt, 2), "未付款": round(none_amt, 2)},
        "recent_changes": recent_changes,
        "recent_images": recent_images,
    }


async def _recent_changes(pool) -> list[dict]:
    rows = await pool.fetch(f"""
        (SELECT 'payment' AS kind, p.amount, p.pay_date::date AS d, p.pay_type AS label,
                e.name AS expense_name, p.operator, p.created_at
         FROM {_S}.decor_payout_payments p JOIN {_S}.decor_payout_expenses e ON e.id = p.expense_id)
        UNION ALL
        (SELECT 'refund' AS kind, -r.amount, r.refund_date::date AS d, r.refund_source AS label,
                r.name AS expense_name, r.operator, r.created_at
         FROM {_S}.decor_payout_refunds r)
        UNION ALL
        (SELECT 'expense' AS kind, e.contract_amount, e.expense_date AS d, e.vendor AS label,
                e.name AS expense_name, e.operator, e.created_at
         FROM {_S}.decor_payout_expenses e WHERE e.created_at > now() - interval '30 days')
        ORDER BY created_at DESC LIMIT 12""")
    return [{"kind": r["kind"], "amount": float(r["amount"]),
             "date": r["d"].isoformat() if r["d"] else None,
             "label": r["label"], "expense_name": r["expense_name"]}
            for r in rows]


async def _recent_images(pool) -> list[dict]:
    rows = await pool.fetch(f"""
        SELECT i.id, i.file_name, e.name AS expense_name
        FROM {_S}.decor_payout_images i
        LEFT JOIN {_S}.decor_payout_expenses e ON e.id = i.owner_id
        WHERE i.owner_type = 'expense'
        ORDER BY i.created_at DESC LIMIT 9""")
    return [{"id": str(r["id"]), "file_name": r["file_name"], "expense_name": r["expense_name"]} for r in rows]


async def stats() -> dict:
    pool = get_pool()
    d = await dashboard()
    # 分类 top：按净支出
    cat_rows = await pool.fetch(f"""
        SELECT COALESCE(c.name, '（未分类）') AS cat, COALESCE(s.name, '（未分阶段）') AS stage,
               SUM(COALESCE(p2.paid, 0)) AS paid, SUM(COALESCE(r2.refund, 0)) AS refund,
               COUNT(*) AS n_exp
        FROM {_S}.decor_payout_expenses e
        LEFT JOIN {_S}.decor_payout_categories c ON c.id = e.category_id
        LEFT JOIN {_S}.decor_payout_stages s ON s.id = e.stage_id
        LEFT JOIN (SELECT expense_id, SUM(amount) paid FROM {_S}.decor_payout_payments
                   GROUP BY expense_id) p2 ON p2.expense_id = e.id
        LEFT JOIN (SELECT expense_id, SUM(amount) refund FROM {_S}.decor_payout_refunds
                   GROUP BY expense_id) r2 ON r2.expense_id = e.id
        GROUP BY cat, stage ORDER BY paid DESC NULLS LAST""")
    d["categories"] = [{"cat": r["cat"], "stage": r["stage"], "paid": float(r["paid"] or 0),
                        "refund": float(r["refund"] or 0), "net": round(float(r["paid"] or 0) - float(r["refund"] or 0), 2),
                        "n_exp": r["n_exp"]} for r in cat_rows]
    # 月度趋势（付款+退款）
    trend = await pool.fetch(f"""
        SELECT to_char(d, 'YYYY-MM') AS ym, SUM(pay) AS paid, SUM(refund) AS refund FROM (
            (SELECT pay_date AS d, amount AS pay, 0::numeric AS refund FROM {_S}.decor_payout_payments)
            UNION ALL
            (SELECT refund_date AS d, 0::numeric AS pay, amount AS refund FROM {_S}.decor_payout_refunds)
        ) t GROUP BY to_char(d, 'YYYY-MM') ORDER BY ym""")
    d["trend"] = [{"ym": r["ym"], "paid": float(r["paid"] or 0), "refund": float(r["refund"] or 0)} for r in trend]
    # 待付款清单
    d["pending_list"] = [e for e in await list_expenses({}) if e["pending"] > 0][:20]
    return d


# ================= Excel 导出 =================

def _money(v) -> str:
    return f"{float(v):,.2f}"


_THIN = Side(style="thin", color="C9BBA8")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_HEAD_FILL = PatternFill("solid", start_color="EFE7DB")


def _sheet_header(ws, title_row: int, headers: list[str], widths: dict):
    for col, h in enumerate(headers, 1):
        c = ws.cell(row=title_row, column=col, value=h)
        c.font = Font(bold=True)
        c.alignment = _CENTER
        c.border = _BORDER
        c.fill = _HEAD_FILL
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


async def export_all(budget_total: float | None = None) -> bytes:
    """三 Sheet：费用总表 / 付款明细 / 退款明细；风格与主 Excel 一致"""
    pool = get_pool()
    expenses = await list_expenses({})
    all_pays = await pool.fetch(f"""
        SELECT p.*, e.name AS expense_name, s.name AS stage_name,
               u.display_name AS operator_display
        FROM {_S}.decor_payout_payments p
        JOIN {_S}.decor_payout_expenses e ON e.id = p.expense_id
        LEFT JOIN {_S}.decor_payout_stages s ON s.id = e.stage_id
        LEFT JOIN {_S}.decor_payout_users u ON u.username = p.operator
        ORDER BY p.pay_date, e.created_at""")
    refunds = await list_refunds()
    budget = budget_total if budget_total is not None else float(
        await pool.fetchval(
            f"SELECT value FROM {_S}.decor_payout_settings WHERE key = 'budget_total'") or 650000)

    wb = Workbook()

    ws = wb.active
    ws.title = "费用总表"
    ws.merge_cells("A1:L1")
    ws["A1"] = "家庭装修费用台账"
    ws["A1"].font = Font(bold=True, size=16)
    ws["A1"].alignment = _CENTER
    total_paid = sum(e["paid"] for e in expenses)
    total_refund = sum(e["refund"] for e in expenses)
    total_contract = sum(e["contract_amount"] for e in expenses)
    ws.merge_cells("A2:L2")
    ws["A2"] = (f"总预算 {_money(budget)} | 合同总额 {_money(total_contract)} | 已付款 {_money(total_paid)}"
                f" | 退款 {_money(total_refund)} | 净支出 {_money(total_paid - total_refund)}")
    ws["A2"].alignment = _CENTER
    _sheet_header(ws, 3, ["序号", "装修阶段", "费用分类", "费用名称", "商家/收款方", "合同金额",
                          "已付款", "退款", "净支出", "待付款", "状态", "日期"],
                  {"A": 6, "B": 16, "C": 14, "D": 22, "E": 16, "F": 12, "G": 12, "H": 10,
                   "I": 12, "J": 12, "K": 12, "L": 12})
    for i, e in enumerate(expenses):
        row = 4 + i
        vals = [i + 1, e["stage_name"] or "—", e["category_name"] or "—", e["name"],
                e["vendor"] or "—", float(e["contract_amount"]), float(e["paid"]),
                float(e["refund"]), float(e["net"]), float(e["pending"]),
                e["status"], e["expense_date"] or "—"]
        for col, v in enumerate(vals, 1):
            ws.cell(row=row, column=col, value=v).border = _BORDER
        for col in (6, 7, 8, 9, 10):
            ws.cell(row=row, column=col).number_format = "#,##0.00"
    ws.freeze_panes = "A4"

    ws2 = wb.create_sheet("付款明细")
    _sheet_header(ws2, 1, ["序号", "费用名称", "阶段", "付款类型", "金额", "付款日期", "付款方式", "备注", "记录人"],
                  {"A": 6, "B": 22, "C": 16, "D": 10, "E": 12, "F": 12, "G": 10, "H": 20, "I": 12})
    for i, p in enumerate(all_pays):
        row = 2 + i
        vals = [i + 1, p["expense_name"], p["stage_name"] or "—", p["pay_type"],
                float(p["amount"]), p["pay_date"].isoformat(), p["pay_method"] or "—",
                p["remark"] or "", (p["operator_display"] or p["operator"] or "")]
        for col, v in enumerate(vals, 1):
            c = ws2.cell(row=row, column=col, value=v)
            c.border = _BORDER
            if col == 5:
                c.number_format = "#,##0.00"
    ws2.freeze_panes = "A2"

    ws3 = wb.create_sheet("退款明细")
    _sheet_header(ws3, 1, ["序号", "退款名称", "所属阶段", "退款来源", "金额", "到账日期", "退款方式", "备注", "记录人"],
                  {"A": 6, "B": 22, "C": 16, "D": 18, "E": 12, "F": 12, "G": 10, "H": 20, "I": 12})
    for i, r in enumerate(refunds):
        row = 2 + i
        vals = [i + 1, r["name"], r.get("stage_name") or "—", r.get("refund_source") or "—",
                float(r["amount"]), r["refund_date"], r.get("refund_method") or "—",
                r.get("remark") or "", (r.get("operator_display") or r.get("operator") or "")]
        for col, v in enumerate(vals, 1):
            c = ws3.cell(row=row, column=col, value=v)
            c.border = _BORDER
            if col == 5:
                c.number_format = "#,##0.00"
    ws3.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
