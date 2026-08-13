"""
models/material.py - 材料档案请求/响应模型
所属层：模型层
依据：D8 开发任务 — 材料档案模块
"""

from pydantic import BaseModel, Field
from typing import Optional


class CreateMaterialReq(BaseModel):
    """创建材料记录"""
    event_id: Optional[str] = None
    category: str = Field(..., description="材料分类：瓷砖/地板/水管/电线/五金/灯具/家具/家电")
    name: str = Field(..., min_length=1, max_length=200, description="材料名称")
    brand: Optional[str] = None
    model: Optional[str] = None
    specification: Optional[str] = None
    supplier: Optional[str] = None
    unit_price: Optional[float] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    total_price: Optional[float] = None
    purchase_date: Optional[str] = None
    status: str = Field(default="待购买", description="状态：待购买/已购买/已收货/已安装")
    remark: Optional[str] = None


class UpdateMaterialReq(BaseModel):
    """更新材料记录"""
    event_id: Optional[str] = None
    category: Optional[str] = None
    name: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    specification: Optional[str] = None
    supplier: Optional[str] = None
    unit_price: Optional[float] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    total_price: Optional[float] = None
    purchase_date: Optional[str] = None
    status: Optional[str] = None
    remark: Optional[str] = None
