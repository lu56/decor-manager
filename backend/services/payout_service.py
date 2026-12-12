"""
services/payout_service.py - 支出台账服务（V2.6.0 独立子系统）
职责：条目/支付 CRUD、汇总统计、独立用户认证、设置、Excel 导出、凭证图片（V2.7.0）
隔离约定：业务表 decor_payout_*、用户表独立、Cookie payout_session，与现有系统零关联
文件存储：复用主系统 DECOR_DATA_ROOT 目录约定，但路径独立（payout/ 前缀，不混入项目图片）
"""

import io
import os
import time
import uuid
from datetime import date, datetime, timedelta, timezone

import bcrypt
import jwt
from database import get_pool
from config import settings

_P = settings.DB_PROJECT_SCHEMA

# ---------------- 凭证图片存储（V2.7.0，复用主系统 DECOR_DATA_ROOT 约定） ----------------
_DATA_ROOT = os.environ.get("DECOR_DATA_ROOT", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "decor-data",
))
_ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".heic"}
_ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/bmp", "image/heic"}
MAX_PAYOUT_IMAGE_SIZE = 20 * 1024 * 1024

# ---------------- 独立 JWT 配置 ----------------
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_DAYS = 7
PAYOUT_COOKIE = "payout_session"
PAYOUT_SECRET = getattr(settings, "JWT_SECRET", "") or f"payout-jwt-{settings.API_KEY}"


class PayoutError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ---------------- 独立登录限速 ----------------
_MAX_FAILS = 5
_LOCK_SECONDS = 300
_fails: dict[str, list[float]] = {}


def _check_limit(username: str):
    now = time.time()
    lst = [t for t in _fails.get(username, []) if now - t < _LOCK_SECONDS]
    if len(lst) >= _MAX_FAILS:
        raise PayoutError(2005, "失败次数过多，请5分钟后再试")
    _fails[username] = lst


# ---------------- 密码 / JWT ----------------

def _hash(pwd: str) -> str:
    return bcrypt.hashpw(pwd.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def _verify(pwd: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pwd.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def payout_issue_token(user_id: str, username: str) -> str:
    payload = {
        "sub": user_id,
        "username": username,
        "scope": "payout",
        "exp": datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRE_DAYS),
    }
    return jwt.encode(payload, PAYOUT_SECRET, algorithm=JWT_ALGORITHM)


def payout_verify_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, PAYOUT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None
    if payload.get("scope") != "payout" or not payload.get("sub"):
        return None
    return payload


# ---------------- 用户 ----------------

async def get_user(username: str) -> dict | None:
    pool = get_pool()
    row = await pool.fetchrow(
        f"SELECT id, username, password_hash, display_name, is_active "
        f"FROM {_P}.decor_payout_users WHERE username = $1", username)
    return dict(row) if row else None


async def user_count() -> int:
    pool = get_pool()
    return await pool.fetchval(f"SELECT count(*) FROM {_P}.decor_payout_users")


async def create_first_user(username: str, password: str, display_name: str | None) -> dict:
    if await user_count() > 0:
        raise PayoutError(2008, "台账已有账号，请直接登录")
    pool = get_pool()
    row = await pool.fetchrow(
        f"INSERT INTO {_P}.decor_payout_users (username, password_hash, display_name) "
        f"VALUES ($1, $2, $3) RETURNING id, username, display_name",
        username, _hash(password), display_name)
    return dict(row)


async def payout_login(username: str, password: str) -> dict:
    username = (username or "").strip()
    if not username or not password:
        raise PayoutError(2001, "用户名或密码不能为空")
    _check_limit(username)
    u = await get_user(username)
    if u is None or not _verify(password, u["password_hash"]):
        _fails.setdefault(username, []).append(time.time())
        raise PayoutError(2002, "用户名或密码错误")
    if not u["is_active"]:
        raise PayoutError(2003, "账号已停用")
    _fails.pop(username, None)
    pool = get_pool()
    await pool.execute(
        f"UPDATE {_P}.decor_payout_users SET last_login_at = now(), updated_at = now() WHERE id = $1", u["id"])
    token = payout_issue_token(str(u["id"]), u["username"])
    return {"token": token,
            "user": {"id": str(u["id"]), "username": u["username"],
                     "display_name": u["display_name"] or u["username"]}}


# ---------------- 设置 ----------------

async def get_setting(key: str, default: str = "") -> str:
    pool = get_pool()
    v = await pool.fetchval(f"SELECT value FROM {_P}.decor_payout_settings WHERE key = $1", key)
    return v if v is not None else default


async def set_setting(key: str, value: str):
    pool = get_pool()
    await pool.execute(
        f"INSERT INTO {_P}.decor_payout_settings (key, value, updated_at) VALUES ($1, $2, now()) "
        f"ON CONFLICT (key) DO UPDATE SET value = $2, updated_at = now()", key, value)


# ---------------- 条目 CRUD ----------------

async def list_items(keyword: str | None = None) -> list[dict]:
    pool = get_pool()
    where = ""
    params: list = []
    if keyword:
        where = "WHERE i.name ILIKE $1"
        params.append(f"%{keyword}%")
    rows = await pool.fetch(f"""
        SELECT i.id, i.seq, i.name, i.total_amount, i.is_estimate, i.remark, i.operator,
               i.created_at, i.updated_at,
               COALESCE(r.paid, 0) AS paid_total, COALESCE(r.cnt, 0) AS record_count
        FROM {_P}.decor_payout_items i
        LEFT JOIN (
            SELECT item_id, SUM(amount) AS paid, COUNT(*) AS cnt
            FROM {_P}.decor_payout_records GROUP BY item_id
        ) r ON r.item_id = i.id
        {where}
        ORDER BY i.seq, i.created_at
    """, *params)
    result = []
    for r in rows:
        d = dict(r)
        d["id"] = str(d["id"])
        d["total_amount"] = float(d["total_amount"])
        d["paid_total"] = float(d["paid_total"])
        d["remaining"] = round(d["total_amount"] - d["paid_total"], 2)
        for k in ("created_at", "updated_at"):
            if d[k]:
                d[k] = d[k].isoformat()
        result.append(d)
    return result


async def create_item(data: dict, operator: str | None = None) -> dict:
    pool = get_pool()
    name = (data.get("name") or "").strip()
    if not name:
        raise PayoutError(2101, "项目名不能为空")
    total = data.get("total_amount")
    if total is None or float(total) < 0:
        raise PayoutError(2102, "总需支出无效")
    # seq 自动取 max+1
    seq = await pool.fetchval(f"SELECT COALESCE(MAX(seq), 0) + 1 FROM {_P}.decor_payout_items")
    row = await pool.fetchrow(f"""
        INSERT INTO {_P}.decor_payout_items (seq, name, total_amount, is_estimate, remark, operator)
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING id, seq, name, total_amount, is_estimate, remark, operator, created_at
    """, seq, name, float(total), bool(data.get("is_estimate", False)),
        data.get("remark"), operator)
    d = dict(row)
    d["id"] = str(d["id"])
    d["total_amount"] = float(d["total_amount"])
    d["paid_total"] = 0.0
    d["record_count"] = 0
    d["remaining"] = d["total_amount"]
    if d["created_at"]:
        d["created_at"] = d["created_at"].isoformat()
    return d


async def update_item(item_id: str, data: dict):
    pool = get_pool()
    sets, params, idx = [], [], 1
    for col in ("name", "total_amount", "is_estimate", "remark", "seq"):
        if col in data and data[col] is not None:
            sets.append(f"{col} = ${idx}")
            val = data[col]
            if col == "total_amount":
                val = float(val)
                if val < 0:
                    raise PayoutError(2102, "总需支出无效")
            params.append(val)
            idx += 1
    if not sets:
        return
    sets.append("updated_at = now()")
    params.append(item_id)
    await pool.execute(
        f"UPDATE {_P}.decor_payout_items SET {', '.join(sets)} WHERE id = ${idx}", *params)


async def delete_item(item_id: str):
    pool = get_pool()
    await pool.execute(f"DELETE FROM {_P}.decor_payout_items WHERE id = $1", item_id)


# ---------------- 支付 CRUD ----------------

async def list_records(item_id: str | None = None) -> list[dict]:
    pool = get_pool()
    sql = f"""
        SELECT r.id, r.item_id, r.amount, r.payment_date, r.remark, r.operator,
               COALESCE(NULLIF(u.display_name, ''), r.operator) AS operator_display,
               r.created_at, i.name AS item_name
        FROM {_P}.decor_payout_records r
        JOIN {_P}.decor_payout_items i ON i.id = r.item_id
        LEFT JOIN {_P}.decor_payout_users u ON u.username = r.operator
    """
    params: list = []
    if item_id:
        sql += " WHERE r.item_id = $1"
        params.append(item_id)
    sql += " ORDER BY r.payment_date DESC, r.created_at DESC"
    rows = await pool.fetch(sql, *params)
    # V2.7.0：一次性取出所有相关凭证图，按 record 分组（避免 N+1）
    rec_ids = [r["id"] for r in rows]
    images_map: dict[str, list[dict]] = {}
    if rec_ids:
        img_rows = await pool.fetch(
            f"SELECT id, record_id, file_name, file_path, file_size, created_at "
            f"FROM {_P}.decor_payout_images WHERE record_id = ANY($1) "
            f"ORDER BY created_at",
            rec_ids,
        )
        for ir in img_rows:
            rid = str(ir["record_id"])
            images_map.setdefault(rid, []).append({
                "id": str(ir["id"]),
                "file_name": ir["file_name"],
                "file_size": ir["file_size"],
            })
    out = []
    for r in rows:
        d = dict(r)
        d["id"] = str(d["id"])
        d["item_id"] = str(d["item_id"])
        d["amount"] = float(d["amount"])
        if isinstance(d["payment_date"], date):
            d["payment_date"] = d["payment_date"].isoformat()
        if d["created_at"]:
            d["created_at"] = d["created_at"].isoformat()
        d["images"] = images_map.get(d["id"], [])
        out.append(d)
    return out


async def create_record(item_id: str, data: dict, operator: str | None = None) -> dict:
    pool = get_pool()
    amount = data.get("amount")
    if amount is None or float(amount) <= 0:
        raise PayoutError(2201, "支付金额必须 > 0")
    pay_date = data.get("payment_date") or date.today().isoformat()
    try:
        parsed = date.fromisoformat(str(pay_date))
    except (ValueError, TypeError):
        raise PayoutError(2202, f"日期格式无效: {pay_date}")
    exists = await pool.fetchval(f"SELECT 1 FROM {_P}.decor_payout_items WHERE id = $1", item_id)
    if not exists:
        raise PayoutError(2203, f"条目不存在: {item_id}")
    row = await pool.fetchrow(f"""
        INSERT INTO {_P}.decor_payout_records (item_id, amount, payment_date, remark, operator)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id, item_id, amount, payment_date, remark, operator, created_at
    """, item_id, float(amount), parsed, data.get("remark"), operator)
    d = dict(row)
    d["id"] = str(d["id"])
    d["item_id"] = str(d["item_id"])
    d["amount"] = float(d["amount"])
    if isinstance(d["payment_date"], date):
        d["payment_date"] = d["payment_date"].isoformat()
    if d["created_at"]:
        d["created_at"] = d["created_at"].isoformat()
    return d


async def update_record(record_id: str, data: dict):
    pool = get_pool()
    exists = await pool.fetchval(
        f"SELECT 1 FROM {_P}.decor_payout_records WHERE id = $1", record_id)
    if not exists:
        raise PayoutError(2203, f"支付记录不存在: {record_id}")
    sets, params, idx = [], [], 1
    if "amount" in data and data["amount"] is not None:
        val = float(data["amount"])
        if val <= 0:
            raise PayoutError(2201, "支付金额必须 > 0")
        sets.append(f"amount = ${idx}"); params.append(val); idx += 1
    if "payment_date" in data and data["payment_date"]:
        try:
            sets.append(f"payment_date = ${idx}")
            params.append(date.fromisoformat(str(data["payment_date"]))); idx += 1
        except (ValueError, TypeError):
            raise PayoutError(2202, f"日期格式无效: {data['payment_date']}")
    if "remark" in data:
        sets.append(f"remark = ${idx}"); params.append(data["remark"]); idx += 1
    if not sets:
        return
    sets.append("updated_at = now()")
    params.append(record_id)
    await pool.execute(
        f"UPDATE {_P}.decor_payout_records SET {', '.join(sets)} WHERE id = ${idx}", *params)


async def delete_record(record_id: str):
    pool = get_pool()
    await pool.execute(f"DELETE FROM {_P}.decor_payout_records WHERE id = $1", record_id)


# ---------------- 汇总 ----------------

async def get_summary() -> dict:
    budget_total = float(await get_setting("budget_total", "650000"))
    rows = await list_items()
    need_total = round(sum(r["total_amount"] for r in rows), 2)
    paid_total = round(sum(r["paid_total"] for r in rows), 2)
    return {
        "budget_total": budget_total,
        "need_total": need_total,
        "paid_total": paid_total,
        "budget_remaining": round(budget_total - paid_total, 2),
        "item_count": len(rows),
    }


# ---------------- Excel 导出（双 Sheet：汇总 + 逐笔明细） ----------------

def _wan(amount: float) -> str:
    """金额转「xxx（x.xx万）」可读格式，复刻现场表格习惯"""
    return f"{amount:,.0f}（{amount / 10000:.4g}万）" if amount else "-"


def build_export(items: list[dict], records: list[dict], budget_total: float = 650000.0) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    wb = Workbook()

    # ---- Sheet1 条目汇总（复刻现场版式）----
    ws = wb.active
    ws.title = "装修支出表"
    thin = Side(style="thin", color="999999")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.merge_cells("A1:H1")
    ws["A1"] = "装修支出表"
    ws["A1"].font = Font(bold=True, size=16)
    ws["A1"].alignment = center

    summary_paid = sum(r["paid_total"] for r in items)
    headers = ["序号", "项目", "总需支出", "总预算剩余", "已支付", "剩余未付", "笔数", "备注"]
    for col, h in enumerate(headers, 1):
        c = ws.cell(row=2, column=col, value=h)
        c.font = Font(bold=True)
        c.alignment = center
        c.border = border
        c.fill = PatternFill("solid", start_color="EEEEEE")

    for i, it in enumerate(items):
        row = 3 + i
        ws.cell(row=row, column=1, value=it["seq"]).border = border
        ws.cell(row=row, column=2, value=it["name"]).border = border
        c = ws.cell(row=row, column=3,
                    value=("预估" if it["is_estimate"] else "") + _wan(it["total_amount"]))
        c.border = border; c.alignment = Alignment(horizontal="left", vertical="center")
        ws.cell(row=row, column=4,
                value=_wan(max(budget_total - summary_paid, 0))).border = border
        ws.cell(row=row, column=5, value=_wan(it["paid_total"])).border = border
        ws.cell(row=row, column=6, value=_wan(it["remaining"])).border = border
        ws.cell(row=row, column=7, value=it["record_count"]).border = border
        ws.cell(row=row, column=8, value=it["remark"] or "").border = border
        for col in (1, 7):
            ws.cell(row=row, column=col).alignment = center

    width = {"A": 6, "B": 14, "C": 24, "D": 24, "E": 22, "F": 22, "G": 6, "H": 20}
    for col, w in width.items():
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A3"

    # ---- Sheet2 逐笔明细 ----
    ws2 = wb.create_sheet("支付明细")
    headers2 = ["序号", "项目", "金额", "支付日期", "备注", "记录人"]
    for col, h in enumerate(headers2, 1):
        c = ws2.cell(row=1, column=col, value=h)
        c.font = Font(bold=True)
        c.alignment = center
        c.border = border
        c.fill = PatternFill("solid", start_color="EEEEEE")
    for i, r in enumerate(records):
        row = 2 + i
        ws2.cell(row=row, column=1, value=i + 1).border = border
        ws2.cell(row=row, column=2, value=r["item_name"]).border = border
        c = ws2.cell(row=row, column=3, value=r["amount"]); c.border = border
        c.number_format = "#,##0"
        ws2.cell(row=row, column=4, value=r["payment_date"]).border = border
        ws2.cell(row=row, column=5, value=r["remark"] or "").border = border
        ws2.cell(row=row, column=6, value=r.get("operator_display") or r["operator"] or "").border = border
    for col, w in {"A": 6, "B": 14, "C": 14, "D": 14, "E": 24, "F": 12}.items():
        ws2.column_dimensions[col].width = w
    ws2.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------- V2.7.0 凭证图片 ----------------

def _validate_image(file_name: str, mime_type: str) -> str:
    ext = os.path.splitext(file_name)[1].lower()
    if ext not in _ALLOWED_EXT:
        raise PayoutError(2301, f"不支持的文件类型: {ext}，仅支持 jpg/png/webp/gif/bmp/heic")
    if mime_type and mime_type not in _ALLOWED_MIME:
        raise PayoutError(2301, f"不支持的 MIME 类型: {mime_type}")
    return ext


async def upload_payout_image(record_id: str, file_name: str, file_data: bytes,
                              mime_type: str) -> dict:
    """上传支付凭证图：校验 → 存盘（payout/{record_id}/uuid.ext）→ 写表"""
    if len(file_data) > MAX_PAYOUT_IMAGE_SIZE:
        raise PayoutError(2302, f"文件过大（{len(file_data)}字节），最大 20MB")
    ext = _validate_image(file_name, mime_type)

    pool = get_pool()
    exists = await pool.fetchval(
        f"SELECT 1 FROM {_P}.decor_payout_records WHERE id = $1", record_id)
    if not exists:
        raise PayoutError(2203, f"支付记录不存在: {record_id}")

    stored_name = f"{uuid.uuid4().hex}{ext}"
    rel_path = f"payout/{record_id}/{stored_name}"
    abs_dir = os.path.join(_DATA_ROOT, "payout", record_id)
    os.makedirs(abs_dir, exist_ok=True)
    abs_path = os.path.join(abs_dir, stored_name)
    with open(abs_path, "wb") as f:
        f.write(file_data)

    row = await pool.fetchrow(f"""
        INSERT INTO {_P}.decor_payout_images (record_id, file_name, file_path, file_size)
        VALUES ($1, $2, $3, $4)
        RETURNING id, file_name, file_size
    """, record_id, file_name, rel_path, len(file_data))
    d = dict(row)
    d["id"] = str(d["id"])
    return d


async def get_payout_image(image_id: str) -> dict:
    """查询图片元数据（含绝对路径）"""
    pool = get_pool()
    row = await pool.fetchrow(
        f"SELECT id, file_path, file_name, file_size FROM {_P}.decor_payout_images WHERE id = $1",
        uuid.UUID(image_id),
    )
    if not row:
        raise PayoutError(2203, f"图片不存在: {image_id}")
    d = dict(row)
    d["id"] = str(d["id"])
    d["abs_path"] = os.path.join(_DATA_ROOT, d["file_path"])
    return d


async def delete_payout_image(image_id: str):
    """删除图片记录 + 物理文件（文件不存在也容忍）"""
    pool = get_pool()
    row = await pool.fetchrow(
        f"SELECT file_path FROM {_P}.decor_payout_images WHERE id = $1", uuid.UUID(image_id))
    if not row:
        raise PayoutError(2203, f"图片不存在: {image_id}")
    await pool.execute(f"DELETE FROM {_P}.decor_payout_images WHERE id = $1", uuid.UUID(image_id))
    abs_path = os.path.join(_DATA_ROOT, row["file_path"])
    try:
        os.remove(abs_path)
    except OSError:
        pass
