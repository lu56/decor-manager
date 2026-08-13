"""
services/init_service.py - 模板导入与项目实例化引擎
职责：JSON读取校验、批量INSERT（事务）、项目实例化5步骤
所属层：服务层
依据：06_开发环境初始化与代码骨架设计.md 第六章、04_初始化数据设计.md
"""

import json
import os
import re

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

# Schema 前缀（从配置读取，生产用 decor_template，本地验证可改为 hi_zigong）
_S = settings.DB_TEMPLATE_SCHEMA
_P = settings.DB_PROJECT_SCHEMA

# 数据文件目录
_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# ID 格式正则
_STAGE_ID_RE = re.compile(r"^S\d{2}$")
_TASK_ID_RE = re.compile(r"^T-S\d{2}-\d{3}$")
_CHECKLIST_ID_RE = re.compile(r"^C-S\d{2}-\d{3}-\d{2}$")
_KN_ID_RE = re.compile(r"^KN-\d{4}$")

# 合法枚举值
_VALID_RISK = {"high", "medium", "low"}
_VALID_DEP_TYPE = {"strong", "inspection", "weak"}


class ValidationError(Exception):
    """数据校验异常"""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ------------------------------------------------------------------ #
#  读取 JSON 文件
# ------------------------------------------------------------------ #

def _load_json(filename: str) -> list:
    """读取 data/ 目录下的 JSON 文件"""
    filepath = os.path.join(_DATA_DIR, filename)
    if not os.path.exists(filepath):
        raise ValidationError(
            ErrorCode.INTERNAL_ERROR,
            f"数据文件不存在: {filename}"
        )
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValidationError(
            ErrorCode.INTERNAL_ERROR,
            f"数据文件格式错误: {filename} 顶部应为数组"
        )
    return data


# ------------------------------------------------------------------ #
#  结构校验
# ------------------------------------------------------------------ #

def _validate_stages(stages: list) -> set:
    """校验阶段模板数据，返回 stage ID 集合"""
    if len(stages) != 13:
        raise ValidationError(ErrorCode.INTERNAL_ERROR, f"阶段数量!=13, 实际={len(stages)}")

    stage_ids = set()
    sort_orders = []

    for s in stages:
        sid = s.get("id", "")
        if not _STAGE_ID_RE.match(sid):
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"阶段ID格式非法: {sid}")
        if sid in stage_ids:
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"阶段ID重复: {sid}")
        stage_ids.add(sid)

        if not s.get("name"):
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"阶段{sid}缺少name")

        if not isinstance(s.get("sort_order"), int):
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"阶段{sid} sort_order非整数")

        sort_orders.append(s["sort_order"])

        # common_risks 校验
    for r in s.get("common_risks", []):
        if r.get("level") not in _VALID_RISK:
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"阶段{sid} 风险level非法: {r.get('level')}")

    # sort_order 连续性 1~13
    sort_orders.sort()
    for i, so in enumerate(sort_orders):
        if so != i + 1:
            raise ValidationError(ErrorCode.INTERNAL_ERROR, "阶段sort_order不连续1~13")

    return stage_ids


def _validate_tasks(tasks: list, stage_ids: set) -> set:
    """校验任务模板数据，返回 task ID 集合"""
    task_ids = set()

    for t in tasks:
        tid = t.get("id", "")
        if not _TASK_ID_RE.match(tid):
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"任务ID格式非法: {tid}")
        if tid in task_ids:
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"任务ID重复: {tid}")
        task_ids.add(tid)

        sid = t.get("stage_template_id", "")
        if sid not in stage_ids:
            raise ValidationError(ErrorCode.FK_REFERENCE_NOT_FOUND, f"任务{tid} stage引用不存在: {sid}")

        if not t.get("name"):
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"任务{tid}缺少name")

        if t.get("risk_level") not in _VALID_RISK:
            raise ValidationError(ErrorCode.PARAM_ENUM_INVALID, f"任务{tid} risk_level非法: {t.get('risk_level')}")

        if t.get("importance") not in _VALID_RISK:
            raise ValidationError(ErrorCode.PARAM_ENUM_INVALID, f"任务{tid} importance非法: {t.get('importance')}")

    return task_ids


def _validate_checklists(checklists: list, task_ids: set) -> set:
    """校验检查项模板数据，返回 checklist ID 集合"""
    cl_ids = set()

    for c in checklists:
        cid = c.get("id", "")
        if not _CHECKLIST_ID_RE.match(cid):
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"检查项ID格式非法: {cid}")
        if cid in cl_ids:
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"检查项ID重复: {cid}")
        cl_ids.add(cid)

        tid = c.get("task_template_id", "")
        if tid not in task_ids:
            raise ValidationError(ErrorCode.FK_REFERENCE_NOT_FOUND, f"检查项{cid} task引用不存在: {tid}")

        if not c.get("check_name"):
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"检查项{cid}缺少check_name")

    return cl_ids


def _validate_dependencies(deps: list, stage_ids: set):
    """校验阶段依赖数据"""
    if len(deps) != 11:
        raise ValidationError(ErrorCode.INTERNAL_ERROR, f"依赖数量!=11, 实际={len(deps)}")

    seen_pairs = set()
    for d in deps:
        frm = d.get("from_stage_id", "")
        to = d.get("to_stage_id", "")

        if frm not in stage_ids:
            raise ValidationError(ErrorCode.FK_REFERENCE_NOT_FOUND, f"依赖from_stage_id不存在: {frm}")
        if to not in stage_ids:
            raise ValidationError(ErrorCode.FK_REFERENCE_NOT_FOUND, f"依赖to_stage_id不存在: {to}")

        pair = (frm, to)
        if pair in seen_pairs:
            raise ValidationError(ErrorCode.INTERNAL_ERROR, f"依赖重复: {frm}→{to}")
        seen_pairs.add(pair)

        if d.get("dependency_type") not in _VALID_DEP_TYPE:
            raise ValidationError(ErrorCode.PARAM_ENUM_INVALID, f"依赖type非法: {d.get('dependency_type')}")


def _validate_references(tasks: list, cl_ids: set, task_ids: set):
    """校验任务中的 prerequisites / checklist_template_ids 引用完整性"""
    for t in tasks:
        tid = t["id"]

        for p in t.get("prerequisites", []):
            if p not in task_ids:
                raise ValidationError(ErrorCode.FK_REFERENCE_NOT_FOUND, f"任务{tid} prerequisites引用不存在: {p}")

        for cid in t.get("checklist_template_ids", []):
            if cid not in cl_ids:
                raise ValidationError(ErrorCode.FK_REFERENCE_NOT_FOUND, f"任务{tid} checklist引用不存在: {cid}")


# ------------------------------------------------------------------ #
#  批量 INSERT SQL
# ------------------------------------------------------------------ #

_INSERT_STAGE = f"""
    INSERT INTO {_S}.stage_templates
        (id, name, description, entry_condition, main_outputs, common_risks, knowledge_types, sort_order)
    VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7::jsonb, $8)
"""

_INSERT_TASK = f"""
    INSERT INTO {_S}.task_templates
        (id, stage_template_id, name, execution_content, acceptance_criteria,
         prerequisites, checklist_template_ids, knowledge_ids,
         risk_level, importance, is_milestone, sort_order)
    VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7::jsonb, $8::jsonb, $9, $10, $11, $12)
"""

_INSERT_CHECKLIST = f"""
    INSERT INTO {_S}.checklist_templates
        (id, task_template_id, check_name, check_method, acceptance_standard,
         common_problems, rectification_method, knowledge_id)
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
"""

_INSERT_DEP = f"""
    INSERT INTO {_S}.stage_dependencies
        (from_stage_id, to_stage_id, dependency_type, description)
    VALUES ($1, $2, $3, $4)
"""


# ------------------------------------------------------------------ #
#  公开接口
# ------------------------------------------------------------------ #

async def init_templates() -> dict:
    """
    模板导入主流程：
    1. 读取4个JSON
    2. 结构校验 + 引用完整性校验
    3. 重复导入检查
    4. 事务批量INSERT（先清理旧数据）
    5. 返回各表导入条数

    失败时抛出 ValidationError 或 asyncpg 异常（事务自动回滚）。
    """
    # 1. 读取 JSON
    stages = _load_json("stages.json")
    tasks = _load_json("tasks.json")
    checklists = _load_json("checklists.json")
    deps = _load_json("dependencies.json")

    # 2. 结构校验
    stage_ids = _validate_stages(stages)
    task_ids = _validate_tasks(tasks, stage_ids)
    cl_ids = _validate_checklists(checklists, task_ids)
    _validate_dependencies(deps, stage_ids)

    # 2b. 引用完整性校验
    _validate_references(tasks, cl_ids, task_ids)

    # 3. 重复导入检查
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchval(f"SELECT COUNT(*) FROM {_S}.stage_templates")
        if existing > 0:
            raise ValidationError(ErrorCode.CHECK_ROUND_EXISTS, "模板数据已导入，请勿重复导入")

        # 4. 事务批量INSERT
        async with conn.transaction():
            # 先清理旧数据（仅初始化阶段允许）
            await conn.execute(f"DELETE FROM {_S}.stage_dependencies")
            await conn.execute(f"DELETE FROM {_S}.checklist_templates")
            await conn.execute(f"DELETE FROM {_S}.task_templates")
            await conn.execute(f"DELETE FROM {_S}.stage_templates")

            # 写入阶段模板
            stage_records = [
                (s["id"], s["name"], s.get("description", ""), s.get("entry_condition", ""),
                 s.get("main_outputs", ""), json.dumps(s.get("common_risks", []), ensure_ascii=False),
                 json.dumps(s.get("knowledge_types", []), ensure_ascii=False), s["sort_order"])
                for s in stages
            ]
            await conn.executemany(_INSERT_STAGE, stage_records)

            # 写入任务模板
            task_records = [
                (t["id"], t["stage_template_id"], t["name"],
                 t.get("execution_content", ""), t.get("acceptance_criteria", ""),
                 json.dumps(t.get("prerequisites", []), ensure_ascii=False),
                 json.dumps(t.get("checklist_template_ids", []), ensure_ascii=False),
                 json.dumps(t.get("knowledge_ids", []), ensure_ascii=False),
                 t["risk_level"], t["importance"], t.get("is_milestone", False), t["sort_order"])
                for t in tasks
            ]
            await conn.executemany(_INSERT_TASK, task_records)

            # 写入检查项模板
            cl_records = [
                (c["id"], c["task_template_id"], c["check_name"],
                 c.get("check_method", ""), c.get("acceptance_standard", ""),
                 c.get("common_problems", ""), c.get("rectification_method", ""),
                 c.get("knowledge_id"))
                for c in checklists
            ]
            await conn.executemany(_INSERT_CHECKLIST, cl_records)

            # 写入阶段依赖
            dep_records = [
                (d["from_stage_id"], d["to_stage_id"], d["dependency_type"], d.get("description", ""))
                for d in deps
            ]
            await conn.executemany(_INSERT_DEP, dep_records)

    return {
        "stages": len(stages),
        "tasks": len(tasks),
        "checklists": len(checklists),
        "dependencies": len(deps),
    }


async def get_init_status() -> dict:
    """
    查询模板导入状态：
    返回各模板表当前记录数 + 项目数。
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        stage_count = await conn.fetchval(f"SELECT COUNT(*) FROM {_S}.stage_templates")
        task_count = await conn.fetchval(f"SELECT COUNT(*) FROM {_S}.task_templates")
        checklist_count = await conn.fetchval(f"SELECT COUNT(*) FROM {_S}.checklist_templates")
        dependency_count = await conn.fetchval(f"SELECT COUNT(*) FROM {_S}.stage_dependencies")

        project_count = 0
        try:
            project_count = await conn.fetchval(f"SELECT COUNT(*) FROM {_P}.projects")
        except Exception:
            # projects 表可能尚未创建
            pass

    return {
        "templates_imported": stage_count > 0,
        "stages": stage_count,
        "tasks": task_count,
        "checklists": checklist_count,
        "dependencies": dependency_count,
        "project_count": project_count,
    }
