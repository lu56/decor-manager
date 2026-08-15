"""
routers/knowledge.py — 知识库搜索与详情路由 (D13.4 + D13.5)

端点：
  GET /api/knowledge/search          — 知识库搜索（D13.5）
  GET /api/knowledge/{kn_id}         — 知识节点详情（D13.4）
"""

from fastapi import APIRouter, Query
from models.common import success, error, ErrorCode
from services.knowledge_service import search_knowledge, get_knowledge_detail_full

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/search")
async def search(
    q: str = Query("", description="搜索关键词"),
    stage: str = Query("", description="阶段筛选"),
    risk: str = Query("", description="风险等级筛选（高/中/低）"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """D13.5: 知识库搜索"""
    try:
        result = search_knowledge(query=q, stage=stage, risk=risk,
                                  page=page, page_size=page_size)
        return success(data=result)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"知识搜索失败: {str(e)}",
                     http_status=500)


@router.get("/{kn_id}")
async def detail(kn_id: str):
    """D13.4: 知识节点详情"""
    try:
        node = get_knowledge_detail_full(kn_id)
        if node is None:
            return error(ErrorCode.RECORD_NOT_FOUND,
                         f"知识节点不存在: {kn_id}", http_status=404)
        return success(data=node)
    except Exception as e:
        return error(ErrorCode.DATABASE_ERROR, f"获取知识详情失败: {str(e)}",
                     http_status=500)
