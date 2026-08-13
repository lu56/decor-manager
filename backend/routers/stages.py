"""
routers/stages.py - 阶段管理路由
职责：阶段列表、阶段详情、启动/完成阶段
所属层：路由层
依据：02_API接口设计.md 第二章
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from models.common import success, error, ErrorCode
from services.project_service import (
    get_stage_instances, get_stage_detail,
    start_stage, complete_stage, ProjectError,
)

router = APIRouter(tags=["stages"])


class StartStageReq(BaseModel):
    responsible_person: Optional[str] = None
    planned_start: Optional[str] = None


@router.get("/api/projects/{project_id}/stages")
async def get_stages_route(project_id: str):
    """查询阶段列表"""
    try:
        result = await get_stage_instances(project_id)
        return success(data={"list": result, "total": len(result)})
    except ProjectError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"查询失败: {str(e)}",
            http_status=500,
        )


@router.get("/api/stages/{stage_instance_id}")
async def get_stage_route(stage_instance_id: str):
    """查询阶段详情"""
    try:
        result = await get_stage_detail(stage_instance_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"阶段实例不存在: {stage_instance_id}")
        return success(data=result)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"查询失败: {str(e)}",
            http_status=500,
        )


@router.post("/api/stages/{stage_instance_id}/start")
async def start_stage_route(stage_instance_id: str, req: StartStageReq):
    """启动阶段 (pending → in_progress)"""
    try:
        result = await start_stage(stage_instance_id, req.model_dump())
        return success(data=result, msg="阶段已启动")
    except ProjectError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"启动失败: {str(e)}",
            http_status=500,
        )


@router.post("/api/stages/{stage_instance_id}/complete")
async def complete_stage_route(stage_instance_id: str):
    """完成阶段 (in_progress → completed)"""
    try:
        result = await complete_stage(stage_instance_id)
        return success(data=result, msg="阶段已完成")
    except ProjectError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"完成失败: {str(e)}",
            http_status=500,
        )


@router.put("/api/stages/{stage_instance_id}")
async def update_stage(stage_instance_id: str):
    """更新阶段信息（D4/D5实现）"""
    return error(ErrorCode.INTERNAL_ERROR, "D4/D5阶段实现")
