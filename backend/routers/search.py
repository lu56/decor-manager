"""
routers/search.py - 全局搜索路由（D16.1）
职责：跨业务数据搜索（事件/图片/材料/费用/问题），SQL LIKE 查询
所属层：路由层
"""

import uuid
from fastapi import APIRouter, Query
from typing import Optional
from models.common import success, error, ErrorCode
from database import get_pool
from config import settings

router = APIRouter(tags=["search"])

_P = settings.DB_PROJECT_SCHEMA


@router.get("/api/search")
async def global_search(
    q: str = Query(..., min_length=1, description="搜索关键词"),
    project_id: Optional[str] = Query(default=None, description="限定项目ID"),
    type: str = Query(default="all", description="搜索类型: event|image|material|expense|issue|all"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    """
    全局搜索（D16.1）

    搜索对象：DB 中的事件/图片/材料/费用/问题
    搜索方式：SQL LIKE 查询 name/title/description
    结果按类型分组，合并分页
    """
    keyword = f"%{q}%"
    offset = (page - 1) * page_size
    pool = get_pool()

    # 限定项目的 WHERE 条件
    project_filter = ""
    query_params = []
    param_idx = 1

    if project_id:
        try:
            pid = uuid.UUID(project_id)
            project_filter = f"AND project_id = ${param_idx}"
            query_params.append(pid)
            param_idx += 1
        except ValueError:
            return error(ErrorCode.PARAM_ENUM_INVALID, "无效的项目ID")

    results = {}
    total = 0

    async with pool.acquire() as conn:
        search_types = ["event", "image", "material", "expense", "issue"] if type == "all" else [type]

        for stype in search_types:
            if stype == "event":
                rows = await conn.fetch(f"""
                    SELECT e.id, e.title, e.event_time, e.project_id,
                           p.name AS project_name,
                           e.description
                    FROM {_P}.events e
                    LEFT JOIN {_P}.projects p ON p.id = e.project_id
                    WHERE (e.title ILIKE ${param_idx} OR e.description ILIKE ${param_idx})
                    {project_filter}
                    ORDER BY e.event_time DESC
                    LIMIT 50
                """, keyword, *query_params)

                results["event"] = [
                    {
                        "id": str(r["id"]),
                        "title": r["title"],
                        "description": (r["description"] or "")[:100],
                        "project_id": str(r["project_id"]),
                        "project_name": r["project_name"] or "",
                        "time": r["event_time"].isoformat() if r["event_time"] else None,
                    }
                    for r in rows
                ]
                total += len(results["event"])

            elif stype == "image":
                rows = await conn.fetch(f"""
                    SELECT ia.id, ia.description, ia.category, ia.created_at,
                           ia.project_id, p.name AS project_name
                    FROM {_P}.image_assets ia
                    LEFT JOIN {_P}.projects p ON p.id = ia.project_id
                    WHERE (ia.description ILIKE ${param_idx})
                    {project_filter}
                    ORDER BY ia.created_at DESC
                    LIMIT 50
                """, keyword, *query_params)

                results["image"] = [
                    {
                        "id": str(r["id"]),
                        "title": r["description"] or "(无描述)",
                        "category": r["category"],
                        "project_id": str(r["project_id"]),
                        "project_name": r["project_name"] or "",
                        "time": r["created_at"].isoformat() if r["created_at"] else None,
                    }
                    for r in rows
                ]
                total += len(results["image"])

            elif stype == "material":
                rows = await conn.fetch(f"""
                    SELECT mr.id, mr.name, mr.brand, mr.model, mr.specification, mr.created_at,
                           mr.project_id, p.name AS project_name
                    FROM {_P}.material_records mr
                    LEFT JOIN {_P}.projects p ON p.id = mr.project_id
                    WHERE (mr.name ILIKE ${param_idx} OR mr.brand ILIKE ${param_idx})
                    {project_filter}
                    ORDER BY mr.created_at DESC
                    LIMIT 50
                """, keyword, *query_params)

                results["material"] = [
                    {
                        "id": str(r["id"]),
                        "title": r["name"],
                        "brand": r["brand"] or "",
                        "model": r["model"] or "",
                        "specification": r["specification"] or "",
                        "project_id": str(r["project_id"]),
                        "project_name": r["project_name"] or "",
                        "time": r["created_at"].isoformat() if r["created_at"] else None,
                    }
                    for r in rows
                ]
                total += len(results["material"])

            elif stype == "expense":
                rows = await conn.fetch(f"""
                    SELECT ei.id, ei.name, ei.budget_amount, ei.category, ei.created_at,
                           ei.project_id, p.name AS project_name
                    FROM {_P}.expense_items ei
                    LEFT JOIN {_P}.projects p ON p.id = ei.project_id
                    WHERE (ei.name ILIKE ${param_idx} OR ei.category ILIKE ${param_idx})
                    {project_filter}
                    ORDER BY ei.created_at DESC
                    LIMIT 50
                """, keyword, *query_params)

                results["expense"] = [
                    {
                        "id": str(r["id"]),
                        "title": r["name"],
                        "amount": float(r["budget_amount"] or 0),
                        "category": r["category"] or "",
                        "project_id": str(r["project_id"]),
                        "project_name": r["project_name"] or "",
                        "time": r["created_at"].isoformat() if r["created_at"] else None,
                    }
                    for r in rows
                ]
                total += len(results["expense"])

            elif stype == "issue":
                rows = await conn.fetch(f"""
                    SELECT i.id, i.title, i.issue_type, i.severity, i.status,
                           i.created_at, i.project_id, p.name AS project_name
                    FROM {_P}.issues i
                    LEFT JOIN {_P}.projects p ON p.id = i.project_id
                    WHERE (i.title ILIKE ${param_idx})
                    {project_filter}
                    ORDER BY i.created_at DESC
                    LIMIT 50
                """, keyword, *query_params)

                results["issue"] = [
                    {
                        "id": str(r["id"]),
                        "title": r["title"],
                        "issue_type": r["issue_type"],
                        "severity": r["severity"],
                        "status": r["status"],
                        "project_id": str(r["project_id"]),
                        "project_name": r["project_name"] or "",
                        "time": r["created_at"].isoformat() if r["created_at"] else None,
                    }
                    for r in rows
                ]
                total += len(results["issue"])

    return success(data={
        "q": q,
        "results": results,
        "total": total,
        "page": page,
        "page_size": page_size,
    })
