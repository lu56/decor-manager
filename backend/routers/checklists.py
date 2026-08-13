"""
routers/checklists.py - 验收检查路由
职责：检查项列表、提交验收检查、检查历史
所属层：路由层
依据：02_API接口设计.md 第四章
"""

from fastapi import APIRouter, Query
from typing import Optional
from models.common import success, error, ErrorCode
from models.checklist import SubmitChecklistReq
from services.checklist_service import (
    get_checklist_items, submit_checklists, get_checklist_history,
    ChecklistError,
)

router = APIRouter(tags=["checklists"])


@router.get("/api/tasks/{task_instance_id}/checklists")
async def get_checklists_route(task_instance_id: str):
    try:
        result = await get_checklist_items(task_instance_id)
        return success(data=result)
    except ChecklistError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/checklists/submit")
async def submit_checklists_route(task_instance_id: str, req: SubmitChecklistReq):
    try:
        result = await submit_checklists(task_instance_id, req.model_dump())
        msg = "验收通过" if result["verification_result"] == "pass" else "验收未通过，已创建Issue"
        return success(data=result, msg=msg)
    except ChecklistError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"提交失败: {str(e)}", http_status=500)


@router.get("/api/tasks/{task_instance_id}/checklists/history")
async def get_checklist_history_route(
    task_instance_id: str,
    checklist_template_id: Optional[str] = Query(default=None),
):
    try:
        result = await get_checklist_history(task_instance_id, checklist_template_id)
        return success(data={"list": result, "total": len(result)})
    except ChecklistError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)
