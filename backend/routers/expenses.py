"""
routers/expenses.py - 费用档案路由
职责：费用 CRUD、费用统计、费用详情
所属层：路由层
依据：D8 开发任务 — 费用档案模块（D8.4）
"""

from fastapi import APIRouter, Query
from typing import Optional

from models.common import success, error, ErrorCode
from models.expense import CreateExpenseReq, UpdateExpenseReq
from services.expense_service import (
    create_expense, get_expenses, get_expense_detail,
    update_expense, delete_expense, get_expense_stats, ExpenseError,
)

router = APIRouter(tags=["expenses"])


@router.post("/api/projects/{project_id}/expenses")
async def create_expense_route(project_id: str, req: CreateExpenseReq):
    """创建费用记录"""
    try:
        result = await create_expense(project_id, req.model_dump())
        return success(data=result, msg="费用记录创建成功")
    except ExpenseError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"创建失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/expenses")
async def get_expenses_route(
    project_id: str,
    category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    event_id: Optional[str] = Query(default=None),
    material_id: Optional[str] = Query(default=None),
    keyword: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    """查询项目费用列表"""
    try:
        result = await get_expenses(project_id, category, status, event_id,
                                    material_id, keyword, page, page_size)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/projects/{project_id}/expenses/stats")
async def get_expense_stats_route(project_id: str):
    """获取项目费用统计"""
    try:
        result = await get_expense_stats(project_id)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"统计失败: {str(e)}", http_status=500)


@router.get("/api/expenses/{expense_id}")
async def get_expense_route(expense_id: str):
    """获取费用详情"""
    try:
        result = await get_expense_detail(expense_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"费用记录不存在: {expense_id}")
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.put("/api/expenses/{expense_id}")
async def update_expense_route(expense_id: str, req: UpdateExpenseReq):
    """更新费用记录"""
    try:
        result = await update_expense(expense_id, req.model_dump(exclude_none=True))
        return success(data=result, msg="费用记录已更新")
    except ExpenseError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新失败: {str(e)}", http_status=500)


@router.delete("/api/expenses/{expense_id}")
async def delete_expense_route(expense_id: str):
    """删除费用记录"""
    try:
        result = await delete_expense(expense_id)
        return success(data=result, msg="费用记录已删除")
    except ExpenseError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除失败: {str(e)}", http_status=500)
