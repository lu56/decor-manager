"""
routers/payouts.py - 支出台账路由（V2.6.0 独立子系统）
职责：条目/支付 CRUD、汇总、独立登录/初始化、设置、Excel 导出、凭证图片（V2.7.0）
隔离：不走现有 APIKeyMiddleware（中间件对该前缀整体放行），本路由内用 payout_user 依赖独立鉴权
鉴权失败统一返回 JSONResponse 401（前端识别后跳台账登录页）
"""

import io
import os
from urllib.parse import quote
from datetime import date as _date

from fastapi import APIRouter, File, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from models.common import success, error, ErrorCode
from services.payout_service import (
    PayoutError, PAYOUT_COOKIE, JWT_EXPIRE_DAYS,
    payout_login, payout_verify_token, user_count, create_first_user, get_user,
    list_items, create_item, update_item, delete_item,
    list_records, create_record, update_record, delete_record,
    get_summary, get_setting, set_setting, build_export,
    upload_payout_image, get_payout_image, delete_payout_image,
)

router = APIRouter(tags=["payout"])

PREFIX = "/api/payout"


# ---------------- 请求模型 ----------------

class LoginReq(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class InitUserReq(BaseModel):
    username: str = Field(min_length=2, max_length=50, pattern=r"^[a-zA-Z0-9_\-]+$")
    password: str = Field(min_length=6, max_length=128)
    display_name: str | None = Field(default=None, max_length=100)


class ItemReq(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    total_amount: float = Field(ge=0)
    is_estimate: bool = False
    remark: str | None = Field(default=None, max_length=500)


class ItemUpdateReq(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    total_amount: float | None = Field(default=None, ge=0)
    is_estimate: bool | None = None
    remark: str | None = None
    seq: int | None = None


class RecordReq(BaseModel):
    amount: float = Field(gt=0)
    payment_date: str | None = None
    remark: str | None = Field(default=None, max_length=500)


class RecordUpdateReq(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    payment_date: str | None = None
    remark: str | None = None


class BudgetReq(BaseModel):
    budget_total: float = Field(ge=0)


# ---------------- 独立鉴权（401 返回业务 JSON 而非 HTTPException）----------------

def payout_user(request: Request):
    token = request.cookies.get(PAYOUT_COOKIE)
    payload = payout_verify_token(token) if token else None
    if not payload:
        return None
    return {"id": payload["sub"], "username": payload["username"]}


def _set_cookie(response: Response, token: str):
    response.set_cookie(
        key=PAYOUT_COOKIE, value=token,
        max_age=JWT_EXPIRE_DAYS * 24 * 3600,
        httponly=True, samesite="lax",
    )


def _unauthorized_response():
    return JSONResponse(status_code=401, content={"code": 1001, "msg": "未登录或登录已过期", "data": None})


# ---------------- 登录相关（匿名）----------------

@router.post(f"{PREFIX}/auth/login")
async def payout_login_route(req: LoginReq, response: Response):
    try:
        result = await payout_login(req.username, req.password)
        _set_cookie(response, result["token"])
        return success(data=result["user"], msg="登录成功")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=401)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"登录失败: {e}", http_status=500)


@router.post(f"{PREFIX}/auth/init")
async def payout_init_route(req: InitUserReq):
    try:
        u = await create_first_user(req.username, req.password, req.display_name)
        return success(data={"id": u["id"], "username": u["username"]}, msg="初始化成功，请登录")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=400)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"初始化失败: {e}", http_status=500)


@router.get(f"{PREFIX}/auth/me")
async def payout_me_route(request: Request):
    try:
        has_user = (await user_count()) > 0
    except Exception:
        has_user = True
    user = payout_user(request)
    if not user:
        return success(data={"logged_in": False, "has_user": has_user})
    # display_name 以库内为准（JWT 不携带，改库后刷新页面即可见）
    display_name = user["username"]
    try:
        u = await get_user(user["username"])
        if u:
            display_name = u["display_name"] or u["username"]
    except Exception:
        pass  # 查库失败回退 username，不影响会话判断
    return success(data={"logged_in": True, "has_user": has_user,
                         "id": user["id"], "username": user["username"],
                         "display_name": display_name})


@router.post(f"{PREFIX}/auth/logout")
async def payout_logout_route(response: Response):
    response.delete_cookie(key=PAYOUT_COOKIE)
    return success(msg="已退出")


# ---------------- 条目 ----------------

@router.get(f"{PREFIX}/items")
async def list_items_route(request: Request, keyword: str | None = None):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        return success(data=await list_items(keyword))
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {e}", http_status=500)


@router.post(f"{PREFIX}/items")
async def create_item_route(request: Request, req: ItemReq):
    user = payout_user(request)
    if not user:
        return _unauthorized_response()
    try:
        return success(data=await create_item(req.model_dump(), operator=user["username"]),
                       msg="条目已创建")
    except PayoutError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"创建失败: {e}", http_status=500)


@router.put(f"{PREFIX}/items/{{item_id}}")
async def update_item_route(request: Request, item_id: str, req: ItemUpdateReq):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        await update_item(item_id, req.model_dump(exclude_none=True))
        return success(msg="条目已更新")
    except PayoutError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新失败: {e}", http_status=500)


@router.delete(f"{PREFIX}/items/{{item_id}}")
async def delete_item_route(request: Request, item_id: str):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        await delete_item(item_id)
        return success(msg="条目已删除（含其支付记录）")
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {e}", http_status=500)


# ---------------- 支付记录 ----------------

@router.get(f"{PREFIX}/records")
async def list_records_route(request: Request, item_id: str | None = None):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        return success(data=await list_records(item_id))
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {e}", http_status=500)


@router.post(f"{PREFIX}/items/{{item_id}}/records")
async def create_record_route(request: Request, item_id: str, req: RecordReq):
    user = payout_user(request)
    if not user:
        return _unauthorized_response()
    try:
        return success(data=await create_record(item_id, req.model_dump(), operator=user["username"]),
                       msg="已记录支付")
    except PayoutError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"记录失败: {e}", http_status=500)


@router.put(f"{PREFIX}/records/{{record_id}}")
async def update_record_route(request: Request, record_id: str, req: RecordUpdateReq):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        await update_record(record_id, req.model_dump(exclude_none=True))
        return success(msg="支付记录已更新")
    except PayoutError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新失败: {e}", http_status=500)


@router.delete(f"{PREFIX}/records/{{record_id}}")
async def delete_record_route(request: Request, record_id: str):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        await delete_record(record_id)
        return success(msg="支付记录已删除")
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {e}", http_status=500)


# ---------------- 汇总 & 设置 ----------------

@router.get(f"{PREFIX}/summary")
async def summary_route(request: Request):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        return success(data=await get_summary())
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"汇总失败: {e}", http_status=500)


@router.put(f"{PREFIX}/settings/budget")
async def set_budget_route(request: Request, req: BudgetReq):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        await set_setting("budget_total", str(req.budget_total))
        return success(msg="总预算已更新")
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"保存失败: {e}", http_status=500)


# ---------------- 凭证图片（V2.7.0） ----------------

@router.post(f"{PREFIX}/records/{{record_id}}/images")
async def upload_image_route(request: Request, record_id: str, file: UploadFile = File(...)):
    user = payout_user(request)
    if not user:
        return _unauthorized_response()
    try:
        data = await file.read()
        result = await upload_payout_image(
            record_id, file.filename or "unnamed", data,
            file.content_type or "image/jpeg",
        )
        return success(data=result, msg="凭证已上传")
    except PayoutError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"上传失败: {e}", http_status=500)


@router.get(f"{PREFIX}/images/{{image_id}}/file")
async def image_file_route(request: Request, image_id: str):
    """凭证图访问：payout Cookie 鉴权（<img> 自动带），流式返回文件"""
    if not payout_user(request):
        return _unauthorized_response()
    try:
        meta = await get_payout_image(image_id)
        if not os.path.isfile(meta["abs_path"]):
            return error(ErrorCode.RECORD_NOT_FOUND, "文件不存在", http_status=404)
        return FileResponse(meta["abs_path"], filename=meta["file_name"])
    except PayoutError as e:
        return error(e.code, e.msg, http_status=404)


@router.delete(f"{PREFIX}/images/{{image_id}}")
async def delete_image_route(request: Request, image_id: str):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        await delete_payout_image(image_id)
        return success(msg="凭证已删除")
    except PayoutError as e:
        return error(e.code, e.msg, http_status=404)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {e}", http_status=500)


# ---------------- 导出 ----------------

@router.get(f"{PREFIX}/export")
async def export_route(request: Request):
    if not payout_user(request):
        return _unauthorized_response()
    try:
        items = await list_items()
        records = await list_records()
        budget = float(await get_setting("budget_total", "650000"))
        content = build_export(items, records, budget_total=budget)
        filename = quote(f"装修支出表_{_date.today():%Y%m%d}.xlsx")
        return StreamingResponse(
            io.BytesIO(content),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
        )
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"导出失败: {e}", http_status=500)
