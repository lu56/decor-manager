"""
routers/init.py - 初始化相关路由
职责：健康检查、模板导入、初始化状态查询
所属层：路由层
依据：02_API接口设计.md 第七章、06_开发环境初始化与代码骨架设计.md 第九章
"""

from fastapi import APIRouter
from config import settings
from database import get_pool
from models.common import success, error, ErrorCode
from services.init_service import init_templates, get_init_status, ValidationError

router = APIRouter(prefix="/api", tags=["init"])


@router.get("/health")
async def health_check():
    """
    健康检查（免认证）
    返回应用状态、数据库连接状态、版本号
    """
    db_status = "connected"
    try:
        pool = get_pool()
        async with pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
    except Exception:
        db_status = "disconnected"

    return success(data={
        "status": "ok",
        "database": db_status,
        "version": settings.APP_VERSION,
    })


@router.post("/init/templates")
async def import_templates():
    """
    导入模板数据
    - 读取 data/ 下4个JSON文件
    - 校验结构 + 引用完整性
    - 事务批量INSERT（先清理旧数据）
    - 重复导入返回 code=3005
    """
    try:
        result = await init_templates()
        return success(data=result, msg="ok")
    except ValidationError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"模板导入失败: {str(e)}",
            http_status=500,
        )


@router.get("/init/status")
async def get_status():
    """
    查询模板导入状态
    返回各模板表当前记录数
    """
    try:
        result = await get_init_status()
        return success(data=result)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"状态查询失败: {str(e)}",
            http_status=500,
        )
