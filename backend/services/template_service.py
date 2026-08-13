"""
services/template_service.py - 模板数据查询
职责：查询 stage_templates / task_templates
所属层：服务层
依据：02_API接口设计.md 第六章
"""

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

_S = settings.DB_TEMPLATE_SCHEMA


async def get_stage_list() -> list:
    """
    查询全部阶段模板列表（含 task_count）
    按 sort_order 排序
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT
                s.id,
                s.name,
                s.description,
                s.sort_order,
                COUNT(t.id) AS task_count
            FROM {_S}.stage_templates s
            LEFT JOIN {_S}.task_templates t
                ON t.stage_template_id = s.id
            GROUP BY s.id, s.name, s.description, s.sort_order
            ORDER BY s.sort_order
        """)

    return [
        {
            "id": r["id"],
            "name": r["name"],
            "description": r["description"],
            "sort_order": r["sort_order"],
            "task_count": r["task_count"],
        }
        for r in rows
    ]


async def get_stage_detail(stage_id: str) -> dict | None:
    """
    查询指定阶段模板详情（含任务列表和检查项数量）
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        # 查询阶段
        stage = await conn.fetchrow(f"""
            SELECT id, name, description, entry_condition, main_outputs,
                   common_risks, knowledge_types, sort_order
            FROM {_S}.stage_templates
            WHERE id = $1
        """, stage_id)

        if stage is None:
            return None

        # 查询该阶段下的任务列表（含检查项数量）
        tasks = await conn.fetch(f"""
            SELECT
                t.id,
                t.name,
                t.execution_content,
                t.acceptance_criteria,
                t.risk_level,
                t.importance,
                t.is_milestone,
                t.sort_order,
                jsonb_array_length(t.checklist_template_ids) AS checklist_count
            FROM {_S}.task_templates t
            WHERE t.stage_template_id = $1
            ORDER BY t.sort_order
        """, stage_id)

    task_list = [
        {
            "id": r["id"],
            "name": r["name"],
            "execution_content": r["execution_content"],
            "acceptance_criteria": r["acceptance_criteria"],
            "risk_level": r["risk_level"],
            "importance": r["importance"],
            "is_milestone": r["is_milestone"],
            "sort_order": r["sort_order"],
            "checklist_count": r["checklist_count"],
        }
        for r in tasks
    ]

    return {
        "id": stage["id"],
        "name": stage["name"],
        "description": stage["description"],
        "entry_condition": stage["entry_condition"],
        "main_outputs": stage["main_outputs"],
        "common_risks": stage["common_risks"],
        "knowledge_types": stage["knowledge_types"],
        "sort_order": stage["sort_order"],
        "tasks": task_list,
        "task_count": len(task_list),
    }
