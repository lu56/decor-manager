"""
models/checklist.py - Checklist Result 请求/响应模型
所属层：模型层
依据：02_API接口设计.md 第四章
"""

from pydantic import BaseModel, Field
from typing import Optional


class ChecklistResultItem(BaseModel):
    checklist_template_id: str = Field(..., description="检查项模板ID")
    result: str = Field(..., pattern="^(pass|fail|not_applicable)$", description="检查结果")
    remark: Optional[str] = None
    photo_refs: Optional[list] = None


class SubmitChecklistReq(BaseModel):
    checked_by: str = Field(..., min_length=1, description="检查人（必填）")
    results: list[ChecklistResultItem] = Field(default_factory=list, description="检查结果列表（可为空，空表示无检查项直接通过）")
