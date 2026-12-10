"""
routers/events.py - 装修事件档案路由
职责：事件 CRUD、事件详情（含图片）、事件统计
所属层：路由层
依据：D8 开发任务 — 装修事件档案模块
"""

from fastapi import APIRouter, Query, Request
from typing import Optional

from models.common import success, error, ErrorCode
from models.event import CreateEventReq, UpdateEventReq
from services.event_service import (
    create_event, get_events, get_event_detail,
    update_event, delete_event, get_event_stats, get_event_timeline, EventError,
)
from utils.request_user import get_operator

router = APIRouter(tags=["events"])


@router.post("/api/projects/{project_id}/events")
async def create_event_route(request: Request, project_id: str, req: CreateEventReq):
    """创建装修事件（V2.5.0 记录人留痕）"""
    try:
        result = await create_event(
            project_id=project_id,
            stage_id=req.stage_id,
            task_id=req.task_id,
            event_type=req.event_type,
            title=req.title,
            description=req.description,
            event_time=req.event_time,
            operator=get_operator(request),
        )
        return success(data=result, msg="事件创建成功")
    except EventError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"创建失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/events")
async def get_events_route(
    project_id: str,
    event_type: Optional[str] = Query(default=None),
    stage_id: Optional[str] = Query(default=None),
    task_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    """查询项目事件列表"""
    try:
        result = await get_events(project_id, event_type, stage_id, task_id, page, page_size)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/events/stats")
async def get_event_stats_route(project_id: str):
    """获取项目事件统计"""
    try:
        result = await get_event_stats(project_id)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"统计失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/events/timeline")
async def get_event_timeline_route(
    project_id: str,
    event_type: Optional[str] = Query(default=None),
    source: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    """D12.4: 获取事件时间线（按日期分组 + 关联资源摘要）"""
    try:
        result = await get_event_timeline(project_id, event_type, source, page, page_size)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/events/{event_id}")
async def get_event_route(event_id: str):
    """获取事件详情（含关联图片列表）"""
    try:
        result = await get_event_detail(event_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"事件不存在: {event_id}")
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.put("/api/events/{event_id}")
async def update_event_route(event_id: str, req: UpdateEventReq):
    """更新事件"""
    try:
        result = await update_event(event_id, req.model_dump(exclude_none=True))
        return success(data=result, msg="事件已更新")
    except EventError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新失败: {str(e)}", http_status=500)


@router.delete("/api/events/{event_id}")
async def delete_event_route(event_id: str):
    """删除事件（图片不删，只断开关联）"""
    try:
        result = await delete_event(event_id)
        return success(data=result, msg="事件已删除")
    except EventError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {str(e)}", http_status=500)
