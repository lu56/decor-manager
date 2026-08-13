"""
models/common.py - 通用响应模型与错误码
职责：统一响应格式 {code, msg, data}、错误码枚举、响应工具函数
所属层：模型层
依据：01_MVP系统架构设计.md 第八章、02_API接口设计.md 通用约定
"""

from enum import IntEnum
from typing import Any, Optional
from fastapi.responses import JSONResponse


class ErrorCode(IntEnum):
    """错误码定义（依据01_MVP系统架构设计.md 8.2/8.3）"""

    # 0 - 成功
    SUCCESS = 0

    # 1000~1999 - 认证/权限错误
    API_KEY_MISSING = 1001
    API_KEY_INVALID = 1002

    # 2000~2999 - 参数校验错误
    PARAM_MISSING = 2001
    PARAM_ENUM_INVALID = 2002

    # 3000~3999 - 业务逻辑错误
    TASK_PREREQUISITE_NOT_MET = 3001   # 前置任务未完成
    STAGE_PREREQUISITE_NOT_MET = 3002  # 前置阶段未完成
    STATUS_TRANSITION_INVALID = 3003   # 状态流转非法
    ISSUE_NOT_ALL_CLOSED = 3004        # Issue未全部关闭，任务不可恢复
    CHECK_ROUND_EXISTS = 3005          # 同轮次检查已存在 / 模板已导入

    # 4000~4999 - 数据库操作错误
    RECORD_NOT_FOUND = 4001            # 记录不存在
    FK_REFERENCE_NOT_FOUND = 4002      # 外键引用不存在

    # 5000~5999 - 系统错误
    INTERNAL_ERROR = 5001
    DATABASE_ERROR = 5002


def success(data: Any = None, msg: str = "ok") -> dict:
    """构造成功响应"""
    return {"code": 0, "msg": msg, "data": data}


def error(code: int, msg: str, data: Any = None, http_status: int = 400) -> JSONResponse:
    """构造错误响应（返回 JSONResponse，带 HTTP 状态码）"""
    return JSONResponse(
        status_code=http_status,
        content={"code": code, "msg": msg, "data": data}
    )


def list_response(items: list, total: int) -> dict:
    """构造列表响应"""
    return {"code": 0, "msg": "ok", "data": {"list": items, "total": total}}
