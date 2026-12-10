"""
routers/expenses.py - 费用档案路由
职责：费用 CRUD、费用统计、费用详情、付款流水 CRUD
所属层：路由层
依据：D8 开发任务 — 费用档案模块（D8.4）
      V2.4.1 费用档案升级 — expense_items + expense_payments 双表模型
"""

from fastapi import APIRouter, Query, Request
from typing import Optional

from models.common import success, error, ErrorCode
from models.expense import (
    CreateExpenseReq, UpdateExpenseReq,
    CreatePaymentReq, UpdatePaymentReq,
)
from services.expense_service import (
    create_expense, get_expenses, get_expense_detail,
    update_expense, delete_expense, get_expense_stats, ExpenseError,
    create_payment, update_payment, delete_payment, get_payments,
)
from utils.request_user import get_operator

router = APIRouter(tags=["expenses"])


# ---------------------------------------------------------------------------
# 费用项目 CRUD
# ---------------------------------------------------------------------------

@router.post("/api/projects/{project_id}/expenses")
async def create_expense_route(request: Request, project_id: str, req: CreateExpenseReq):
    """创建费用记录（V2.5.0 记录人留痕）"""
    try:
        data = req.model_dump()
        # 兼容旧前端：amount → budget_amount
        if "budget_amount" not in data or data["budget_amount"] is None:
            data["budget_amount"] = data.pop("amount", None)
        result = await create_expense(project_id, data, operator=get_operator(request))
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
        data = req.model_dump(exclude_none=True)
        # 兼容旧前端：amount → budget_amount
        if "amount" in data and "budget_amount" not in data:
            data["budget_amount"] = data.pop("amount")
        result = await update_expense(expense_id, data)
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


# ---------------------------------------------------------------------------
# 付款流水 CRUD（V2.4.1 新增）
# ---------------------------------------------------------------------------

@router.post("/api/expenses/{expense_id}/payments")
async def create_payment_route(request: Request, expense_id: str, req: CreatePaymentReq):
    """创建付款流水（V2.5.0 记录人留痕）"""
    try:
        result = await create_payment(expense_id, req.model_dump(), operator=get_operator(request))
        return success(data=result, msg="付款流水创建成功")
    except ExpenseError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"创建付款流水失败: {str(e)}", http_status=500)


@router.get("/api/expenses/{expense_id}/payments")
async def get_payments_route(expense_id: str):
    """查询付款流水列表"""
    try:
        result = await get_payments(expense_id)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询付款流水失败: {str(e)}", http_status=500)


@router.put("/api/expenses/{expense_id}/payments/{payment_id}")
async def update_payment_route(expense_id: str, payment_id: str, req: UpdatePaymentReq):
    """更新付款流水"""
    try:
        result = await update_payment(payment_id, req.model_dump(exclude_none=True))
        return success(data=result, msg="付款流水已更新")
    except ExpenseError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新付款流水失败: {str(e)}", http_status=500)


@router.delete("/api/expenses/{expense_id}/payments/{payment_id}")
async def delete_payment_route(expense_id: str, payment_id: str):
    """删除付款流水"""
    try:
        result = await delete_payment(payment_id)
        return success(data=result, msg="付款流水已删除")
    except ExpenseError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"删除付款流水失败: {str(e)}", http_status=500)
