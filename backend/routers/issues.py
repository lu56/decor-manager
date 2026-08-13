"""
routers/issues.py - 问题管理路由
职责：Issue列表、详情、创建、状态流转（4态闭环）
所属层：路由层
依据：02_API接口设计.md 第五章
"""

from fastapi import APIRouter, Query
from typing import Optional
from models.common import success, error, ErrorCode
from models.issue import (
    CreateIssueReq, AssignIssueReq, SubmitReviewReq,
    ApproveIssueReq, RejectIssueReq, CloseIssueReq,
)
from services.issue_service import (
    get_issues, get_issue_detail, create_issue,
    assign_issue, submit_review, approve_issue,
    reject_issue, close_issue, IssueError,
)

router = APIRouter(tags=["issues"])


@router.get("/api/projects/{project_id}/issues")
async def get_issues_route(
    project_id: str,
    status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    issue_type: Optional[str] = Query(default=None),
    task_instance_id: Optional[str] = Query(default=None),
):
    try:
        result = await get_issues(project_id, status, severity, issue_type, task_instance_id)
        return success(data={"list": result, "total": len(result)})
    except IssueError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/issues/{issue_id}")
async def get_issue_route(issue_id: str):
    try:
        result = await get_issue_detail(issue_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"Issue 不存在: {issue_id}")
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.post("/api/projects/{project_id}/issues")
async def create_issue_route(project_id: str, req: CreateIssueReq):
    try:
        result = await create_issue(project_id, req.model_dump())
        return success(data=result, msg="Issue 已创建")
    except IssueError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"创建失败: {str(e)}", http_status=500)


@router.post("/api/issues/{issue_id}/assign")
async def assign_issue_route(issue_id: str, req: AssignIssueReq):
    try:
        result = await assign_issue(issue_id, req.model_dump())
        return success(data=result, msg="已指派整改")
    except IssueError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"指派失败: {str(e)}", http_status=500)


@router.post("/api/issues/{issue_id}/submit-review")
async def submit_review_route(issue_id: str, req: SubmitReviewReq):
    try:
        result = await submit_review(issue_id, req.model_dump())
        return success(data=result, msg="已提交复核")
    except IssueError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"提交失败: {str(e)}", http_status=500)


@router.post("/api/issues/{issue_id}/approve")
async def approve_issue_route(issue_id: str, req: ApproveIssueReq):
    try:
        result = await approve_issue(issue_id, req.model_dump())
        return success(data=result, msg="Issue 已关闭")
    except IssueError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"操作失败: {str(e)}", http_status=500)


@router.post("/api/issues/{issue_id}/reject")
async def reject_issue_route(issue_id: str, req: RejectIssueReq):
    try:
        result = await reject_issue(issue_id, req.model_dump())
        return success(data=result, msg="Issue 已驳回")
    except IssueError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"驳回失败: {str(e)}", http_status=500)


@router.post("/api/issues/{issue_id}/close")
async def close_issue_route(issue_id: str, req: CloseIssueReq):
    try:
        result = await close_issue(issue_id, req.model_dump())
        return success(data=result, msg="Issue 已直接关闭")
    except IssueError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"关闭失败: {str(e)}", http_status=500)
