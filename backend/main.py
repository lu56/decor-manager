"""
main.py - FastAPI 应用入口
职责：应用创建、中间件注册、路由注册、静态文件挂载、lifespan 事件
所属层：应用入口层
依据：06_开发环境初始化与代码骨架设计.md 第九章
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from config import settings
from database import init_pool, close_pool
from middleware.auth import APIKeyMiddleware
from routers import init, templates, projects, stages, tasks, checklists, issues, images, events, materials, expenses
from services.project_service import get_dashboard_summary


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

# 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(APIKeyMiddleware)

# 路由注册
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

# 前端入口重定向（pages/ 子目录结构适配）
@app.get("/", include_in_schema=False)
async def root_redirect():
    return RedirectResponse(url="/pages/index.html", status_code=302)

@app.get("/login.html", include_in_schema=False)
async def login_redirect():
    return RedirectResponse(url="/pages/login.html", status_code=302)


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

# 静态文件（前端）
app.mount("/", StaticFiles(directory="static", html=True), name="static")
