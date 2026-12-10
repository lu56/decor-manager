"""
routers/images.py - 图片档案路由
职责：图片上传、列表查询、详情、更新元数据、删除、文件访问
所属层：路由层
依据：D8 开发任务 — 装修数字档案模块
"""

import os
from fastapi import APIRouter, UploadFile, File, Form, Query, Request
from fastapi.responses import FileResponse
from typing import Optional

from models.common import success, error, ErrorCode
from models.image import UpdateImageReq
from services.image_service import (
    upload_image, get_images, get_image_detail,
    update_image, delete_image, get_image_stats,
    get_file_path, ImageError,
)
from utils.request_user import get_operator

router = APIRouter(tags=["images"])

# 最大上传大小：20MB
MAX_UPLOAD_SIZE = 20 * 1024 * 1024


@router.post("/api/projects/{project_id}/images/upload")
async def upload_image_route(
    request: Request,
    project_id: str,
    file: UploadFile = File(...),
    category: str = Form(...),
    sub_category: Optional[str] = Form(default=None),
    stage_id: Optional[str] = Form(default=None),
    task_id: Optional[str] = Form(default=None),
    event_id: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    taken_time: Optional[str] = Form(default=None),
):
    """上传装修图片（V2.5.0 记录人留痕）"""
    try:
        file_data = await file.read()
        if len(file_data) > MAX_UPLOAD_SIZE:
            return error(ErrorCode.PARAM_ENUM_INVALID,
                         f"文件过大（{len(file_data)}字节），最大支持 20MB")

        result = await upload_image(
            project_id=project_id,
            file_name=file.filename or "unnamed",
            file_data=file_data,
            mime_type=file.content_type or "image/jpeg",
            category=category,
            sub_category=sub_category,
            stage_id=stage_id,
            task_id=task_id,
            event_id=event_id,
            description=description,
            taken_time=taken_time,
            operator=get_operator(request),
        )
        return success(data=result, msg="图片上传成功")

    except ImageError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"上传失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/images")
async def get_images_route(
    project_id: str,
    category: Optional[str] = Query(default=None),
    stage_id: Optional[str] = Query(default=None),
    task_id: Optional[str] = Query(default=None),
    event_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    """查询项目图片列表"""
    try:
        result = await get_images(project_id, category, stage_id, task_id, event_id, page, page_size)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/images/stats")
async def get_image_stats_route(project_id: str):
    """获取项目图片统计"""
    try:
        result = await get_image_stats(project_id)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"统计失败: {str(e)}", http_status=500)


@router.get("/api/images/{image_id}")
async def get_image_route(image_id: str):
    """获取单张图片元数据"""
    try:
        result = await get_image_detail(image_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"图片不存在: {image_id}")
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/images/{image_id}/file")
async def get_image_file_route(image_id: str):
    """获取图片文件（直接返回文件流）"""
    try:
        meta = await get_image_detail(image_id)
        if meta is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"图片不存在: {image_id}")

        abs_path = get_file_path(meta["file_path"])
        if not os.path.exists(abs_path):
            return error(ErrorCode.RECORD_NOT_FOUND, "图片文件不存在（可能已被删除）")

        return FileResponse(abs_path, media_type=meta.get("mime_type") or "image/jpeg")

    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"获取文件失败: {str(e)}", http_status=500)


@router.put("/api/images/{image_id}")
async def update_image_route(image_id: str, req: UpdateImageReq):
    """更新图片元数据"""
    try:
        result = await update_image(image_id, req.model_dump(exclude_none=True))
        return success(data=result, msg="图片信息已更新")
    except ImageError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新失败: {str(e)}", http_status=500)


@router.delete("/api/images/{image_id}")
async def delete_image_route(image_id: str):
    """删除图片"""
    try:
        result = await delete_image(image_id)
        return success(data=result, msg="图片已删除")
    except ImageError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {str(e)}", http_status=500)
