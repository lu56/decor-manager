"""
routers/projects.py - 项目管理路由
职责：项目创建（含实例化）、项目列表、项目概览
所属层：路由层
依据：02_API接口设计.md 第一章
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from typing import Optional
from models.common import success, error, ErrorCode
from services.project_service import create_project, get_project_list, get_project_detail, get_dashboard_stats, delete_project, update_project_budget, ProjectError

router = APIRouter(prefix="/api/projects", tags=["projects"])


class HouseInfo(BaseModel):
    community: str
    building: str = ""
    room_no: str = ""
    gross_area: Optional[float] = None
    net_area: Optional[float] = None
    layout: str = ""
    floor: Optional[int] = None
    facing: str = ""
    delivery_status: str = ""


class CreateProjectReq(BaseModel):
    name: str
    house_info: HouseInfo
    renovation_type: str
    renovation_goal: Optional[str] = ""
    budget_total: Optional[float] = None
    budget_lower: Optional[float] = None
    budget_upper: Optional[float] = None
    start_date: Optional[str] = None
    expected_end_date: Optional[str] = None


@router.post("")
async def create_project_route(req: CreateProjectReq):
    """
    创建项目（含实例化触发）
    自动生成 13 个 Stage Instance + 78 个 Task Instance
    """
    try:
        result = await create_project(req.model_dump())
        return success(data=result, msg="ok")
    except ProjectError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"项目创建失败: {str(e)}",
            http_status=500,
        )


@router.get("")
async def get_project_list_route():
    """查询项目列表"""
    try:
        result = await get_project_list()
        return success(data={"list": result, "total": len(result)})
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"查询失败: {str(e)}",
            http_status=500,
        )


@router.get("/{project_id}")
async def get_project_detail_route(project_id: str):
    """查询项目概览"""
    try:
        result = await get_project_detail(project_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")
        return success(data=result)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"查询失败: {str(e)}",
            http_status=500,
        )


class UpdateBudgetReq(BaseModel):
    budget_total: Optional[float] = None


@router.patch("/{project_id}/budget")
async def update_project_budget_route(project_id: str, req: UpdateBudgetReq):
    """更新项目总预算（V2.4.2）"""
    try:
        result = await update_project_budget(project_id, req.budget_total)
        return success(data=result, msg="预算已更新")
    except ProjectError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"预算更新失败: {str(e)}",
            http_status=500,
        )


@router.put("/{project_id}")
async def update_project(project_id: str):
    """编辑项目信息（D4/D5实现）"""
    return error(ErrorCode.INTERNAL_ERROR, "D4/D5阶段实现")


@router.patch("/{project_id}/status")
async def update_project_status(project_id: str):
    """更新项目状态（D4/D5阶段实现）"""
    return error(ErrorCode.INTERNAL_ERROR, "D4/D5阶段实现")


@router.delete("/{project_id}")
async def delete_project_route(project_id: str):
    """删除项目（D16.2，级联删除全部关联数据和图片文件）"""
    try:
        result = await delete_project(project_id)
        return success(data=result, msg="项目已删除")
    except ProjectError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"项目删除失败: {str(e)}",
            http_status=500,
        )


@router.get("/{project_id}/dashboard/stats")
async def get_dashboard_stats_route(project_id: str):
    """项目驾驶舱汇总统计（D8.6）"""
    try:
        result = await get_dashboard_stats(project_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")
        return success(data=result)
    except Exception as e:
        return error(
            ErrorCode.DATABASE_ERROR,
            f"驾驶舱统计失败: {str(e)}",
            http_status=500,
        )
