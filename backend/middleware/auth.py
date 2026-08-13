"""
middleware/auth.py - API Key 认证中间件
职责：校验 X-API-Key 请求头
所属层：中间件层
依据：06_开发环境初始化与代码骨架设计.md 第十一章、D8 图片访问免认证
"""

import re
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from config import settings

# 免认证路径
PUBLIC_PATHS = {"/", "/login.html", "/api/health"}

# 免认证正则（图片文件访问，<img> 标签无法携带 API Key）
PUBLIC_PATTERNS = [
    re.compile(r"^/api/images/[0-9a-f\-]+/file$"),  # GET /api/images/{id}/file
]


class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # 静态文件和健康检查免认证
        if path in PUBLIC_PATHS or not path.startswith("/api"):
            return await call_next(request)

        # 图片文件访问免认证（正则匹配）
        for pattern in PUBLIC_PATTERNS:
            if pattern.match(path):
                return await call_next(request)

        # 校验 API Key
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            return JSONResponse(
                status_code=401,
                content={"code": 1001, "msg": "API Key缺失", "data": None}
            )
        if api_key != settings.API_KEY:
            return JSONResponse(
                status_code=401,
                content={"code": 1002, "msg": "API Key无效", "data": None}
            )

        return await call_next(request)
