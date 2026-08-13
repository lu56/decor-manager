"""
models/expense.py - 费用档案请求/响应模型
所属层：模型层
依据：D8 开发任务 — 费用档案模块（D8.4）
"""

from pydantic import BaseModel, Field
from typing import Optional


class CreateExpenseReq(BaseModel):
    """创建费用记录"""
    event_id: Optional[str] = None
    material_id: Optional[str] = None
    category: str = Field(..., description="费用分类：材料费/人工费/设计费/家具费/家电费/其他费用")
    name: str = Field(..., min_length=1, max_length=200, description="费用名称")
    amount: float = Field(..., description="金额（>=0）")
    payment_date: Optional[str] = None
    payee: Optional[str] = None
    payment_method: Optional[str] = None
    status: str = Field(default="待支付", description="状态：待支付/已支付")
    remark: Optional[str] = None


class UpdateExpenseReq(BaseModel):
    """更新费用记录"""
    event_id: Optional[str] = None
    material_id: Optional[str] = None
    category: Optional[str] = None
    name: Optional[str] = None
    amount: Optional[float] = None
    payment_date: Optional[str] = None
    payee: Optional[str] = None
    payment_method: Optional[str] = None
    status: Optional[str] = None
    remark: Optional[str] = None
