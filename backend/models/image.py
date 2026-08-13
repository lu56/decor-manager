"""
models/image.py - 图片档案请求/响应模型
所属层：模型层
依据：D8 开发任务 — 装修数字档案模块
"""

from pydantic import BaseModel, Field
from typing import Optional


class UpdateImageReq(BaseModel):
    """更新图片元数据（描述、分类、关联）"""
    category: Optional[str] = None
    sub_category: Optional[str] = None
    stage_id: Optional[str] = None
    task_id: Optional[str] = None
    event_id: Optional[str] = None
    description: Optional[str] = None
    taken_time: Optional[str] = None
    tags: Optional[list] = None
