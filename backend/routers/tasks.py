"""
routers/tasks.py - 任务管理路由
职责：任务列表、任务详情、状态流转（6态状态机）、施工日志
所属层：路由层
依据：02_API接口设计.md 第三章
"""

from fastapi import APIRouter
from models.common import success, error, ErrorCode
from models.task import (
    StartTaskReq, PauseTaskReq, ResumeTaskReq,
    SubmitTaskReq, SkipTaskReq, AddTaskLogReq,
    ResubmitTaskReq, UpdateTaskReq,
)
from services.task_service import (
    get_task_detail, get_stage_tasks, get_task_logs,
    start_task, pause_task, resume_task, submit_task,
    skip_task, add_task_log, resubmit_task, update_task,
    TaskError,
)

router = APIRouter(tags=["tasks"])


@router.get("/api/stages/{stage_instance_id}/tasks")
async def get_tasks_route(stage_instance_id: str):
    try:
        result = await get_stage_tasks(stage_instance_id)
        return success(data={"list": result, "total": len(result)})
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.get("/api/tasks/{task_instance_id}")
async def get_task_route(task_instance_id: str):
    try:
        result = await get_task_detail(task_instance_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/start")
async def start_task_route(task_instance_id: str, req: StartTaskReq):
    try:
        result = await start_task(task_instance_id, req.model_dump())
        return success(data=result, msg="任务已启动")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"启动失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/pause")
async def pause_task_route(task_instance_id: str, req: PauseTaskReq):
    try:
        result = await pause_task(task_instance_id, req.model_dump())
        return success(data=result, msg="任务已暂停")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"暂停失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/resume")
async def resume_task_route(task_instance_id: str, req: ResumeTaskReq):
    try:
        result = await resume_task(task_instance_id, req.model_dump())
        return success(data=result, msg="任务已恢复")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"恢复失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/submit")
async def submit_task_route(task_instance_id: str, req: SubmitTaskReq):
    try:
        result = await submit_task(task_instance_id, req.model_dump())
        return success(data=result, msg="已提交验收")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"提交失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/skip")
async def skip_task_route(task_instance_id: str, req: SkipTaskReq):
    try:
        result = await skip_task(task_instance_id, req.model_dump())
        return success(data=result, msg="已标记不适用")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"操作失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/logs")
async def add_task_log_route(task_instance_id: str, req: AddTaskLogReq):
    try:
        result = await add_task_log(task_instance_id, req.model_dump())
        return success(data=result, msg="日志已追加")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"追加失败: {str(e)}", http_status=500)


@router.get("/api/tasks/{task_instance_id}/logs")
async def get_task_logs_route(task_instance_id: str):
    try:
        result = await get_task_logs(task_instance_id)
        return success(data={"list": result, "total": len(result)})
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"查询失败: {str(e)}", http_status=500)


@router.post("/api/tasks/{task_instance_id}/resubmit")
async def resubmit_task_route(task_instance_id: str, req: ResubmitTaskReq):
    try:
        result = await resubmit_task(task_instance_id, req.model_dump())
        return success(data=result, msg="已重新提交验收")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"重新提交失败: {str(e)}", http_status=500)


@router.put("/api/tasks/{task_instance_id}")
async def update_task_route(task_instance_id: str, req: UpdateTaskReq):
    try:
        result = await update_task(task_instance_id, req.model_dump(exclude_none=True))
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"任务不存在: {task_instance_id}")
        return success(data=result, msg="任务信息已更新")
    except TaskError as e:
        return error(e.code, e.msg)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"更新失败: {str(e)}", http_status=500)
