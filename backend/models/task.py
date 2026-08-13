"""
models/task.py - Task Instance 请求/响应模型
所属层：模型层
依据：02_API接口设计.md 第三章
"""

from pydantic import BaseModel, Field
from typing import Optional


class StartTaskReq(BaseModel):
    responsible_person: Optional[str] = None
    planned_start: Optional[str] = None
    remark: Optional[str] = None


class PauseTaskReq(BaseModel):
    pause_reason: str = Field(..., min_length=1, description="暂停原因（必填）")


class ResumeTaskReq(BaseModel):
    remark: Optional[str] = None


class SubmitTaskReq(BaseModel):
    execution_summary: str = Field(..., min_length=1, description="执行摘要（必填）")
    photo_refs: Optional[list] = None


class SkipTaskReq(BaseModel):
    skip_reason: str = Field(..., min_length=1, description="跳过原因（必填）")


class AddTaskLogReq(BaseModel):
    content: str = Field(..., min_length=1, description="日志内容（必填）")
    photo_refs: Optional[list] = None
    operator: str = Field(..., min_length=1, description="操作人（必填）")


class ResubmitTaskReq(BaseModel):
    execution_summary: str = Field(..., min_length=1, description="整改执行摘要（必填）")
    photo_refs: Optional[list] = None


class UpdateTaskReq(BaseModel):
    name: Optional[str] = None
    execution_content: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    responsible_person: Optional[str] = None
    planned_start: Optional[str] = None
    planned_end: Optional[str] = None
