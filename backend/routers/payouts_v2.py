"""
routers/payouts_v2.py — V3.0.0 家庭装修费用管理路由
前缀 /api/payout/v2；鉴权沿用 payout_session Cookie（借 payouts.py 的 payout_user）
隔离：与主系统零关联；routers/payouts.py（V2.6/2.7 版路由）保留不动，旧页面 302 内由前端下线
"""

import os
from datetime import date as _date
from urllib.parse import quote

from fastapi import APIRouter, File, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

import io

from models.common import success, error, ErrorCode
from routers.payouts import payout_user, _unauthorized_response
from services.payout_v2_service import (
    PAY_TYPES, PAY_METHODS,
    PayoutError,
    list_stages, create_stage, update_stage, delete_stage,
    create_category, update_category, delete_category,
    list_expenses, get_expense, create_expense, update_expense, delete_expense,
    create_payment, update_payment, delete_payment,
    list_refunds, create_refund, update_refund, delete_refund,
    upload_image, list_images,
    dashboard, stats, export_all,
)

router = APIRouter(tags=["payout-v2"])
PREFIX = "/api/payout/v2"
MAX_SIZE = 20 * 1024 * 1024


# ---------------- 请求模型 ----------------

class StageReq(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    sort_order: int | None = None


class StageUpdateReq(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    sort_order: int | None = None
    is_active: bool | None = None
    remark: str | None = Field(default=None, max_length=200)
    # V3.0.1 装修进度状态（与费用状态分开管理）：未开始 / 进行中；"已发生支出"由付款数据自动推导，不接受手设
    progress_status: str | None = Field(default=None, max_length=20)


class CategoryReq(BaseModel):
    stage_id: str
    name: str = Field(min_length=1, max_length=50)
    sort_order: int | None = None


class CategoryUpdateReq(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    sort_order: int | None = None
    is_active: bool | None = None
    stage_id: str | None = None


class ExpenseReq(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    stage_id: str | None = None
    category_id: str | None = None
    vendor: str | None = Field(default=None, max_length=100)
    contract_amount: float = Field(ge=0)
    expense_date: str | None = None
    remark: str | None = Field(default=None, max_length=500)


class ExpenseUpdateReq(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    stage_id: str | None = None
    category_id: str | None = None
    vendor: str | None = Field(default=None, max_length=100)
    contract_amount: float | None = Field(default=None, ge=0)
    expense_date: str | None = None
    remark: str | None = Field(default=None, max_length=500)


class PaymentReq(BaseModel):
    pay_type: str | None = None
    amount: float = Field(gt=0)
    pay_date: str | None = None
    pay_method: str | None = Field(default=None, max_length=30)
    remark: str | None = Field(default=None, max_length=500)


class PaymentUpdateReq(BaseModel):
    pay_type: str | None = None
    amount: float | None = Field(default=None, gt=0)
    pay_date: str | None = None
    pay_method: str | None = Field(default=None, max_length=30)
    remark: str | None = Field(default=None, max_length=500)


class RefundReq(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    expense_id: str | None = None
    stage_id: str | None = None
    refund_source: str | None = Field(default=None, max_length=100)
    amount: float = Field(gt=0)
    refund_date: str | None = None
    refund_method: str | None = Field(default=None, max_length=30)
    remark: str | None = Field(default=None, max_length=500)


class RefundUpdateReq(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    refund_source: str | None = Field(default=None, max_length=100)
    amount: float | None = Field(default=None, gt=0)
    refund_date: str | None = None
    refund_method: str | None = Field(default=None, max_length=30)
    remark: str | None = Field(default=None, max_length=500)


def _guard(request: Request):
    u = payout_user(request)
    return (u, None) if u else (None, _unauthorized_response())


# ---------------- 阶段 / 分类 ----------------

@router.get(f"{PREFIX}/stages")
async def stages_route(request: Request, include_inactive: bool = False):
    user, resp = _guard(request)
    if not user:
        return resp
    return success(data=await list_stages(include_inactive))


@router.post(f"{PREFIX}/stages")
async def create_stage_route(request: Request, req: StageReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        return success(data=await create_stage(req.name, req.sort_order, user["username"]),
                       msg="阶段已创建")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.put(f"{PREFIX}/stages/{{stage_id}}")
async def update_stage_route(request: Request, stage_id: str, req: StageUpdateReq):
    user, resp = _guard(request)
    if not user:
        return resp
    if req.progress_status and req.progress_status not in ("未开始", "进行中"):
        return error(3303, "进度状态仅支持：未开始 / 进行中（已发生支出由付款记录自动判定）", http_status=400)
    try:
        await update_stage(stage_id, req.model_dump(exclude_none=True))
        return success(msg="阶段已更新")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=404)


@router.delete(f"{PREFIX}/stages/{{stage_id}}")
async def delete_stage_route(request: Request, stage_id: str):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        await delete_stage(stage_id)
        return success(msg="阶段已删除")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.post(f"{PREFIX}/categories")
async def create_category_route(request: Request, req: CategoryReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        return success(data=await create_category(req.stage_id, req.name, req.sort_order),
                       msg="分类已创建")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.put(f"{PREFIX}/categories/{{cat_id}}")
async def update_category_route(request: Request, cat_id: str, req: CategoryUpdateReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        await update_category(cat_id, req.model_dump(exclude_none=True))
        return success(msg="分类已更新")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=404)


@router.delete(f"{PREFIX}/categories/{{cat_id}}")
async def delete_category_route(request: Request, cat_id: str):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        await delete_category(cat_id)
        return success(msg="分类已删除")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


# ---------------- 费用 ----------------

@router.get(f"{PREFIX}/expenses")
async def expenses_route(request: Request, stage_id: str | None = None,
                         category_id: str | None = None, status: str | None = None,
                         vendor: str | None = None, q: str | None = None,
                         date_from: str | None = None, date_to: str | None = None,
                         sort: str | None = None):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        return success(data=await list_expenses({
            "stage_id": stage_id, "category_id": category_id, "status": status,
            "vendor": vendor, "q": q, "date_from": date_from, "date_to": date_to, "sort": sort}))
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {e}", http_status=500)


@router.get(f"{PREFIX}/expenses/{{expense_id}}")
async def expense_detail_route(request: Request, expense_id: str):
    user, resp = _guard(request)
    if not user:
        return resp
    d = await get_expense(expense_id)
    if not d:
        return error(3203, "费用不存在", http_status=404)
    return success(data=d)


@router.post(f"{PREFIX}/expenses")
async def create_expense_route(request: Request, req: ExpenseReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        return success(data=await create_expense(req.model_dump(), user["username"]), msg="费用已创建")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.put(f"{PREFIX}/expenses/{{expense_id}}")
async def update_expense_route(request: Request, expense_id: str, req: ExpenseUpdateReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        await update_expense(expense_id, req.model_dump())
        return success(msg="费用已更新")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.delete(f"{PREFIX}/expenses/{{expense_id}}")
async def delete_expense_route(request: Request, expense_id: str):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        await delete_expense(expense_id)
        return success(msg="费用已删除（含其付款/退款关联与图片文件）")
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {e}", http_status=500)


# ---------------- 付款 ----------------

@router.post(f"{PREFIX}/expenses/{{expense_id}}/payments")
async def create_payment_route(request: Request, expense_id: str, req: PaymentReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        data = req.model_dump()
        if data.get("pay_type") and data["pay_type"] not in PAY_TYPES:
            return error(2303, f"付款类型无效，可选：{'/'.join(PAY_TYPES)}", http_status=400)
        return success(data=await create_payment(expense_id, data, user["username"]), msg="付款已记录")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.put(f"{PREFIX}/payments/{{payment_id}}")
async def update_payment_route(request: Request, payment_id: str, req: PaymentUpdateReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        await update_payment(payment_id, req.model_dump(exclude_none=True))
        return success(msg="付款已更新")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.delete(f"{PREFIX}/payments/{{payment_id}}")
async def delete_payment_route(request: Request, payment_id: str):
    user, resp = _guard(request)
    if not user:
        return resp
    await delete_payment(payment_id)
    return success(msg="付款已删除（原支出金额不会被改动，另账实由这里减）")


# ---------------- 退款 ----------------

@router.get(f"{PREFIX}/refunds")
async def refunds_route(request: Request, expense_id: str | None = None,
                        stage_id: str | None = None, limit: int | None = None):
    user, resp = _guard(request)
    if not user:
        return resp
    return success(data=await list_refunds(expense_id, stage_id, limit))


@router.post(f"{PREFIX}/refunds")
async def create_refund_route(request: Request, req: RefundReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        return success(data=await create_refund(req.model_dump(), user["username"]), msg="退款已记录")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.put(f"{PREFIX}/refunds/{{refund_id}}")
async def update_refund_route(request: Request, refund_id: str, req: RefundUpdateReq):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        await update_refund(refund_id, req.model_dump(exclude_none=True))
        return success(msg="退款已更新")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


@router.delete(f"{PREFIX}/refunds/{{refund_id}}")
async def delete_refund_route(request: Request, refund_id: str):
    user, resp = _guard(request)
    if not user:
        return resp
    await delete_refund(refund_id)
    return success(msg="退款已删除")


# ---------------- 图片（owner 模式；file 访问复用 v2.7 路由 /api/payout/images/{id}/file） ----------------

@router.post(f"{PREFIX}/images")
async def upload_image_route(request: Request, owner_type: str, owner_id: str,
                             file: UploadFile = File(...)):
    user, resp = _guard(request)
    if not user:
        return resp
    try:
        data = await file.read()
        result = await upload_image(owner_type, owner_id, file.filename or "unnamed",
                                    data, file.content_type or "image/jpeg")
        return success(data=result, msg="图片已上传")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)


# ---------------- 仪表盘 / 统计 / 导出 ----------------

@router.get(f"{PREFIX}/dashboard")
async def dashboard_route(request: Request):
    user, resp = _guard(request)
    if not user:
        return resp
    return success(data=await dashboard())


@router.get(f"{PREFIX}/stats")
async def stats_route(request: Request):
    user, resp = _guard(request)
    if not user:
        return resp
    return success(data=await stats())


@router.get(f"{PREFIX}/export")
async def export_route(request: Request):
    user, resp = _guard(request)
    if not user:
        return resp
    content = await export_all()
    filename = quote(f"装修费用台账_{_date.today():%Y%m%d}.xlsx")
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )
