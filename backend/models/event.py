"""
models/event.py - 装修事件请求/响应模型
所属层：模型层
依据：D8 开发任务 — 装修事件档案模块
"""

from pydantic import BaseModel, Field
from typing import Optional


class CreateEventReq(BaseModel):
    """创建装修事件"""
    stage_id: Optional[str] = None
    task_id: Optional[str] = None
    event_type: str = Field(..., description="事件类型：施工记录/材料购买/材料收货/验收记录/问题记录/费用记录")
    title: str = Field(..., min_length=1, max_length=200, description="事件标题")
    description: Optional[str] = None
    event_time: Optional[str] = Field(None, description="事件时间 ISO 格式，可空默认 now()")


class UpdateEventReq(BaseModel):
    """更新装修事件"""
    stage_id: Optional[str] = None
    task_id: Optional[str] = None
    event_type: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    event_time: Optional[str] = None
