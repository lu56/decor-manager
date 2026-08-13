"""
routers/materials.py - 材料档案路由
职责：材料 CRUD、材料统计、材料详情
所属层：路由层
依据：D8 开发任务 — 材料档案模块
"""

from fastapi import APIRouter, Query
from typing import Optional

from models.common import success, error, ErrorCode
from models.material import CreateMaterialReq, UpdateMaterialReq
from services.material_service import (
    create_material, get_materials, get_material_detail,
    update_material, delete_material, get_material_stats, MaterialError,
)

router = APIRouter(tags=["materials"])


@router.post("/api/projects/{project_id}/materials")
async def create_material_route(project_id: str, req: CreateMaterialReq):
    """创建材料记录"""
    try:
        result = await create_material(project_id, req.model_dump())
        return success(data=result, msg="材料记录创建成功")
    except MaterialError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"创建失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/materials")
async def get_materials_route(
    project_id: str,
    category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    event_id: Optional[str] = Query(default=None),
    keyword: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    """查询项目材料列表"""
    try:
        result = await get_materials(project_id, category, status, event_id, keyword, page, page_size)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/materials/stats")
async def get_material_stats_route(project_id: str):
    """获取项目材料统计"""
    try:
        result = await get_material_stats(project_id)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"统计失败: {str(e)}", http_status=500)


@router.get("/api/materials/{material_id}")
async def get_material_route(material_id: str):
    """获取材料详情"""
    try:
        result = await get_material_detail(material_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"材料记录不存在: {material_id}")
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.put("/api/materials/{material_id}")
async def update_material_route(material_id: str, req: UpdateMaterialReq):
    """更新材料记录"""
    try:
        result = await update_material(material_id, req.model_dump(exclude_none=True))
        return success(data=result, msg="材料记录已更新")
    except MaterialError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新失败: {str(e)}", http_status=500)


@router.delete("/api/materials/{material_id}")
async def delete_material_route(material_id: str):
    """删除材料记录"""
    try:
        result = await delete_material(material_id)
        return success(data=result, msg="材料记录已删除")
    except MaterialError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {str(e)}", http_status=500)
