"""
routers/auth.py - 认证路由
职责：登录、当前用户、退出、修改密码、首账号初始化
所属层：路由层
依据：V2.5.0 用户认证与外网访问方案
"""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from models.common import success, error, ErrorCode
from services.auth_service import (
    AuthError, COOKIE_NAME, JWT_EXPIRE_DAYS,
    get_user_by_username,
    login, user_count, create_user, update_password, verify_token,
)
from config import settings

router = APIRouter(tags=["auth"])


# ---------------- 请求模型 ----------------

class LoginReq(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class InitUserReq(BaseModel):
    username: str = Field(min_length=2, max_length=50, pattern=r"^[a-zA-Z0-9_\-]+$")
    password: str = Field(min_length=6, max_length=128)
    display_name: str | None = Field(default=None, max_length=100)


class ChangePwdReq(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


def _set_session_cookie(response: Response, token: str):
    """httpOnly Cookie；Secure 由部署层 HTTPS 决定，内网 HTTP 也能用"""
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=JWT_EXPIRE_DAYS * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=str(settings.APP_ENV).lower() == "production" and False,  # 首期内外网共用，暂不强制 Secure
    )


def _clear_session_cookie(response: Response):
    response.delete_cookie(key=COOKIE_NAME)


def _current_user(request: Request) -> dict | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    payload = verify_token(token)
    if not payload:
        return None
    return {"id": payload["sub"], "username": payload["username"]}


# ---------------- 路由 ----------------

@router.post("/api/auth/login")
async def login_route(req: LoginReq, response: Response):
    """登录：校验账号密码，签发 JWT 写入 httpOnly Cookie"""
    try:
        result = await login(req.username, req.password)
        _set_session_cookie(response, result["token"])
        return success(data=result["user"], msg="登录成功")
    except AuthError as e:
        return error(e.code, e.msg, http_status=401)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"登录失败: {str(e)}", http_status=500)


@router.get("/api/auth/me")
async def me_route(request: Request):
    """当前登录用户（无会话返回 has_user=false 供前端跳初始化/登录）"""
    try:
        has_user = (await user_count()) > 0
    except Exception:
        has_user = True  # 查询异常时按已有用户处理，不误导前端走初始化
    user = _current_user(request)
    if user is None:
        return success(data={"logged_in": False, "has_user": has_user})
    # display_name 以库内为准（JWT 不携带，改库后刷新页面即可见）
    display_name = user["username"]
    try:
        row = await get_user_by_username(user["username"])
        if row:
            display_name = row["display_name"] or row["username"]
    except Exception:
        pass  # 查库失败回退 username，不影响会话判断
    return success(data={"logged_in": True, "has_user": has_user,
                         "id": user["id"], "username": user["username"],
                         "display_name": display_name})


@router.post("/api/auth/logout")
async def logout_route(response: Response):
    """退出登录：清除 Cookie"""
    _clear_session_cookie(response)
    return success(msg="已退出")


@router.put("/api/auth/password")
async def change_password_route(request: Request, req: ChangePwdReq):
    """修改密码（需已登录）"""
    user = _current_user(request)
    if user is None:
        return error(1004, "未登录", http_status=401)
    try:
        await update_password(user["id"], req.old_password, req.new_password)
        return success(msg="密码已修改，请重新登录")
    except AuthError as e:
        return error(e.code, e.msg, http_status=400)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"修改失败: {str(e)}", http_status=500)


@router.post("/api/auth/init")
async def init_user_route(req: InitUserReq):
    """首账号初始化：仅当系统无任何用户时可用"""
    try:
        if (await user_count()) > 0:
            return error(1008, "系统已有账号，请直接登录", http_status=400)
        user = await create_user(req.username, req.password, req.display_name)
        return success(data={"id": user["id"], "username": user["username"]}, msg="初始化成功，请登录")
    except AuthError as e:
        return error(e.code, e.msg, http_status=400)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"初始化失败: {str(e)}", http_status=500)
