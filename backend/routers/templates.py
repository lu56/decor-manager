"""
routers/templates.py - 模板查询路由
职责：阶段模板查询、任务模板查询
所属层：路由层
依据：02_API接口设计.md 第六章
"""

from fastapi import APIRouter

from models.common import success, error, ErrorCode
from services.template_service import get_stage_list, get_stage_detail

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("/stages")
async def get_stage_templates():
    """
    查询全部阶段模板列表
    返回13条阶段信息，含 task_count
    """
    try:
        stages = await get_stage_list()
        return success(data={"list": stages, "total": len(stages)})
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询阶段模板失败: {str(e)}", http_status=500)


@router.get("/stages/{stage_template_id}")
async def get_stage_detail_route(stage_template_id: str):
    """
    查询指定阶段模板详情
    - 阶段信息
    - 任务列表
    - 每个任务含 checklist_count
    """
    try:
        detail = await get_stage_detail(stage_template_id)
        if detail is None:
            return error(
                ErrorCode.RECORD_NOT_FOUND,
                f"阶段模板不存在: {stage_template_id}",
            )
        return success(data=detail)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询阶段模板详情失败: {str(e)}", http_status=500)
