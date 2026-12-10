"""
utils/request_user.py - 请求操作人提取
职责：从请求（Cookie JWT 优先 / X-API-Key 机器标识）提取操作人用户名，用于业务表 operator 留痕
所属层：工具层
依据：V2.5.0 用户认证方案（记录人留痕）
"""

from fastapi import Request

from services.auth_service import COOKIE_NAME, verify_token

# 机器调用（X-API-Key）时的留痕标识
MACHINE_OPERATOR = "script"


def get_operator(request: Request) -> str:
    """提取操作人：Cookie JWT 用户名；脚本调用返回 'script'；兜底 'unknown'"""
    token = request.cookies.get(COOKIE_NAME)
    if token:
        payload = verify_token(token)
        if payload:
            return payload.get("username", "unknown")
    if request.headers.get("X-API-Key"):
        return MACHINE_OPERATOR
    return "unknown"
