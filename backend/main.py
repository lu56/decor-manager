"""
main.py - FastAPI 应用入口
职责：应用创建、中间件注册、路由注册、静态文件挂载、lifespan 事件
所属层：应用入口层
依据：06_开发环境初始化与代码骨架设计.md 第九章
"""

from contextlib import asynccontextmanager
import logging
import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from config import settings
from database import init_pool, close_pool
from middleware.auth import APIKeyMiddleware
from routers import init, templates, projects, stages, tasks, checklists, issues, images, events, materials, expenses, knowledge, search, auth, payouts, payouts_v2
from services.project_service import get_dashboard_summary, get_smart_suggestions


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    await init_pool()
    yield
    # shutdown
    await close_pool()


app = FastAPI(
    title="新房装修数字管家",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# D9.5: 统一422校验错误格式（FastAPI默认格式不符合{code,msg,data}规范）
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    msg = "; ".join([f"{e.get('loc', [])} {e.get('msg', '')}" for e in errors])
    return JSONResponse(
        status_code=422,
        content={"code": 2002, "msg": f"参数校验失败: {msg}", "data": None}
    )

# D9.5: 统一500错误格式
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logging.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": 5001, "msg": "服务器内部错误", "data": None}
    )


# V2.6.1 SPA 兑底：Vue Router history 模式直链（/payout、/login 等）时
# 后端无对应文件报 404，这里统一返回 index.html 交给前端路由处理；
# 带扩展名的资源请求（.js/.css/.png 等）与 API 404 保持原样，避免污染资源加载
@app.exception_handler(StarletteHTTPException)
async def spa_fallback_handler(request: Request, exc: StarletteHTTPException):
    path = request.url.path
    basename = os.path.basename(path)
    if (exc.status_code == 404 and request.method == "GET"
            and not path.startswith("/api") and "." not in basename):
        index_path = os.path.join("static", "index.html")
        if os.path.isfile(index_path):
            return FileResponse(index_path)
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "msg": exc.detail, "data": None},
    )

# 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(APIKeyMiddleware)

# 路由注册（auth 在前，登录接口不依赖业务表）
app.include_router(auth.router)
app.include_router(init.router)
app.include_router(templates.router)
app.include_router(projects.router)
app.include_router(stages.router)
app.include_router(tasks.router)
app.include_router(checklists.router)
app.include_router(issues.router)
app.include_router(images.router)
app.include_router(events.router)
app.include_router(materials.router)
app.include_router(expenses.router)
app.include_router(knowledge.router)
app.include_router(search.router)
# V2.6.0 支出台账独立子系统（认证在路由内自理）
app.include_router(payouts.router)
# V3.0.0 家庭装修费用管理（阶段/分类/费用/付款/退款/仪表盘/统计/导出）
app.include_router(payouts_v2.router)

# D8.6 首页跨项目汇总统计
@app.get("/api/dashboard/summary", tags=["dashboard"])
async def get_dashboard_summary_route():
    """首页跨项目汇总统计（D8.6）"""
    from models.common import success, error, ErrorCode
    try:
        result = await get_dashboard_summary()
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"汇总统计失败: {str(e)}", http_status=500)


# D15 装修驾驶舱智能建议
@app.get("/api/dashboard/smart-suggestions", tags=["dashboard"])
async def get_smart_suggestions_route(project_id: str):
    """装修驾驶舱智能建议（D15，纯规则引擎）"""
    from models.common import success, error, ErrorCode
    try:
        result = await get_smart_suggestions(project_id)
        if result is None:
            return error(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"智能建议查询失败: {str(e)}", http_status=500)

# 静态文件（前端 Vue3 SPA）— 必须放在所有 API 路由之后
app.mount("/", StaticFiles(directory="static", html=True), name="static")
