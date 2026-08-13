"""
models/issue.py - Issue 请求/响应模型
所属层：模型层
依据：02_API接口设计.md 第五章
"""

from pydantic import BaseModel, Field
from typing import Optional


class CreateIssueReq(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    issue_type: str = Field(..., pattern="^(inspection|construction|contract|material|legacy)$")
    severity: str = Field("normal", pattern="^(urgent|severe|normal|minor)$")
    task_instance_id: Optional[str] = None
    stage_instance_id: Optional[str] = None
    photo_refs: Optional[list] = None
    discovered_by: str = Field(..., min_length=1)


class AssignIssueReq(BaseModel):
    rectification_plan: str = Field(..., min_length=1, description="整改计划（必填）")
    responsible_person: str = Field(..., min_length=1, description="整改负责人（必填）")


class SubmitReviewReq(BaseModel):
    content: str = Field(..., min_length=1, description="提交说明（必填）")
    photo_refs: Optional[list] = None
    operator: str = Field(..., min_length=1, description="操作人（必填）")


class ApproveIssueReq(BaseModel):
    close_note: Optional[str] = None
    operator: str = Field(..., min_length=1, description="操作人（必填）")


class RejectIssueReq(BaseModel):
    content: str = Field(..., min_length=1, description="驳回说明（必填）")
    operator: str = Field(..., min_length=1, description="操作人（必填）")


class CloseIssueReq(BaseModel):
    close_method: str = Field(..., pattern="^(unresolvable|shelved|to_warranty)$")
    close_note: str = Field(..., min_length=1, description="关闭原因（必填）")
    operator: str = Field(..., min_length=1, description="操作人（必填）")
