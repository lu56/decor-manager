"""
models/expense.py - 费用档案请求/响应模型
所属层：模型层
依据：V2.4.1 费用档案升级 — expense_items + expense_payments 双表模型
"""

from pydantic import BaseModel, Field
from typing import Optional


# ---------------------------------------------------------------------------
# 费用项目模型（expense_items）
# ---------------------------------------------------------------------------

class CreateExpenseReq(BaseModel):
    """创建费用项目（expense_items）"""
    event_id: Optional[str] = None
    material_id: Optional[str] = None
    category: str = Field(..., description="费用分类：材料费/人工费/设计费/家具费/家电费/其他费用")
    name: str = Field(..., min_length=1, max_length=200, description="费用名称")
    budget_amount: float = Field(..., ge=0, description="预算金额（>=0）")
    payee: Optional[str] = None
    status: str = Field(default="预算中", description="状态：预算中/已确认/已完成/已取消")
    remark: Optional[str] = None


class UpdateExpenseReq(BaseModel):
    """更新费用项目（expense_items）"""
    event_id: Optional[str] = None
    material_id: Optional[str] = None
    category: Optional[str] = None
    name: Optional[str] = None
    budget_amount: Optional[float] = Field(default=None, ge=0, description="预算金额（>=0）")
    payee: Optional[str] = None
    status: Optional[str] = Field(default=None, description="状态：预算中/已确认/已完成/已取消")
    remark: Optional[str] = None


# ---------------------------------------------------------------------------
# 付款流水模型（expense_payments）
# ---------------------------------------------------------------------------

class CreatePaymentReq(BaseModel):
    """创建付款流水（expense_payments）"""
    amount: float = Field(..., ge=0, description="付款金额（>=0）")
    payment_phase: str = Field(..., description="付款阶段：定金/进度款/尾款/全款/历史付款")
    payment_date: str = Field(..., description="付款日期（YYYY-MM-DD）")
    payment_method: Optional[str] = Field(default=None, description="支付方式：现金/微信/支付宝/银行卡/其他")
    is_refund: bool = Field(default=False, description="是否退款（True=退款流水）")
    remark: Optional[str] = None


class UpdatePaymentReq(BaseModel):
    """更新付款流水（expense_payments）"""
    amount: Optional[float] = Field(default=None, ge=0, description="付款金额（>=0）")
    payment_phase: Optional[str] = Field(default=None, description="付款阶段：定金/进度款/尾款/全款/历史付款")
    payment_date: Optional[str] = Field(default=None, description="付款日期（YYYY-MM-DD）")
    payment_method: Optional[str] = Field(default=None, description="支付方式：现金/微信/支付宝/银行卡/其他")
    is_refund: Optional[bool] = Field(default=None, description="是否退款（True=退款流水）")
    remark: Optional[str] = None
