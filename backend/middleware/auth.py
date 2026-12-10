"""
middleware/auth.py - 认证中间件（V2.5.0 双轨）
职责：Cookie JWT 会话认证 + X-API-Key 机器认证（双轨），公共路径放行
所属层：中间件层
依据：06_开发环境初始化与代码骨架设计.md 第十一章；V2.5.0 认证方案
变更：
  - V2.4.x：仅 X-API-Key + 图片免认证
  - V2.5.0：Cookie JWT（浏览器）与 X-API-Key（脚本）双轨；图片文件改为 Cookie 认证
"""

import re
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from config import settings
from services.auth_service import COOKIE_NAME, verify_token

# 完全免认证路径（静态前端 + 健康检查 + 登录相关）
PUBLIC_PATHS = {"/", "/api/health", "/api/auth/login", "/api/auth/me", "/api/auth/init", "/api/auth/logout"}

# 图片文件访问：V2.5.0 起纳入 Cookie 认证（<img> 自动带 Cookie），不再豁免
IMAGE_FILE_PATTERN = re.compile(r"^/api/images/[0-9a-f\-]+/file$")


def _browser_authed(request: Request) -> bool:
    """Cookie JWT 校验"""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return False
    return verify_token(token) is not None


def _machine_authed(request: Request) -> bool:
    """X-API-Key 校验（原 V2.4.x 机制，供脚本/机器调用）"""
    if not settings.API_KEY:
        return False
    return request.headers.get("X-API-Key") == settings.API_KEY


class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # V2.6.0 支出台账独立子系统：/api/payout/* 由 payouts 路由内自建鉴权，本中间件整体放行
        if path.startswith("/api/payout"):
            return await call_next(request)

        # 静态文件（非 /api）与公开接口免认证
        if not path.startswith("/api") or path in PUBLIC_PATHS:
            return await call_next(request)

        # 图片文件：仅需 Cookie（<img> 标签带不上 X-API-Key）
        if IMAGE_FILE_PATTERN.match(path):
            if _browser_authed(request) or _machine_authed(request):
                return await call_next(request)
            return JSONResponse(
                status_code=401,
                content={"code": 1001, "msg": "请先登录", "data": None}
            )

        # 其余 API：双轨（Cookie JWT 或 X-API-Key 任一通过）
        if _browser_authed(request) or _machine_authed(request):
            return await call_next(request)

        # 未携带任何凭证
        if not request.cookies.get(COOKIE_NAME) and not request.headers.get("X-API-Key"):
            return JSONResponse(
                status_code=401,
                content={"code": 1001, "msg": "未登录", "data": None}
            )
        return JSONResponse(
            status_code=401,
            content={"code": 1002, "msg": "登录已过期，请重新登录", "data": None}
        )
