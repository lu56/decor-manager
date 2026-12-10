"""
services/image_service.py - 图片档案管理
职责：图片上传(文件保存+元数据入库)、图片查询、图片删除、图片更新
所属层：服务层
依据：D8 开发任务 — 装修数字档案模块
"""

import os
import uuid
import shutil
from datetime import datetime

import asyncpg

from config import settings
from database import get_pool
from models.common import ErrorCode

_P = settings.DB_PROJECT_SCHEMA

# NAS 存储根目录（Docker 内 /app/decor-data，本地开发用 backend/decor-data）
_DATA_ROOT = os.environ.get("DECOR_DATA_ROOT", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "decor-data"
))

# 允许的图片 MIME 类型
_ALLOWED_MIME = {
    "image/jpeg", "image/png", "image/webp",
    "image/gif", "image/bmp", "image/heic",
}

# 允许的文件扩展名
_ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".heic"}

# 分类映射（中文 → 目录名）
CATEGORY_MAP = {
    "准备": "01_准备阶段",
    "拆改": "02_拆改阶段",
    "水电": "03_水电阶段",
    "泥木": "04_泥木阶段",
    "油工": "05_油工阶段",
    "安装": "06_安装阶段",
    "验收": "07_验收阶段",
}


class ImageError(Exception):
    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


def _validate_file(file_name: str, mime_type: str) -> str:
    """校验文件类型，返回小写扩展名"""
    ext = os.path.splitext(file_name)[1].lower()
    if ext not in _ALLOWED_EXT:
        raise ImageError(ErrorCode.PARAM_ENUM_INVALID,
                         f"不支持的文件类型: {ext}，仅支持 jpg/png/webp/gif/bmp/heic")
    if mime_type and mime_type not in _ALLOWED_MIME:
        raise ImageError(ErrorCode.PARAM_ENUM_INVALID,
                         f"不支持的 MIME 类型: {mime_type}")
    return ext


def _ensure_dir(path: str):
    """确保目录存在"""
    os.makedirs(path, exist_ok=True)


async def upload_image(project_id: str, file_name: str, file_data: bytes,
                       mime_type: str, category: str,
                       sub_category: str | None = None,
                       stage_id: str | None = None,
                       task_id: str | None = None,
                       event_id: str | None = None,
                       description: str | None = None,
                       taken_time: str | None = None,
                       tags: list | None = None,
                       operator: str | None = None) -> dict:
    """
    上传图片（V2.5.0 operator 留痕）：
    1. 校验文件类型
    2. 保存到 NAS 目录 decor-data/{project_id}/images/{category_dir}/
    3. 元数据写入 image_assets 表
    """
    ext = _validate_file(file_name, mime_type)

    # 校验分类
    if category not in CATEGORY_MAP:
        raise ImageError(ErrorCode.PARAM_ENUM_INVALID,
                         f"无效分类: {category}，可选: {', '.join(CATEGORY_MAP.keys())}")

    # 生成存储路径
    category_dir = CATEGORY_MAP[category]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    rel_path = f"{project_id}/images/{category_dir}/{stored_name}"
    abs_path = os.path.join(_DATA_ROOT, rel_path)

    # 确保目录存在并写入文件
    _ensure_dir(os.path.dirname(abs_path))
    with open(abs_path, "wb") as f:
        f.write(file_data)

    file_size = len(file_data)

    # 解析 taken_time
    parsed_taken = None
    if taken_time:
        try:
            parsed_taken = datetime.fromisoformat(taken_time.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            parsed_taken = None

    # 写入数据库
    pool = get_pool()
    async with pool.acquire() as conn:
        # 校验 project_id 存在
        exists = await conn.fetchval(
            f"SELECT id FROM {_P}.projects WHERE id = $1", uuid.UUID(project_id))
        if not exists:
            raise ImageError(ErrorCode.RECORD_NOT_FOUND, f"项目不存在: {project_id}")

        row = await conn.fetchrow(f"""
            INSERT INTO {_P}.image_assets
                (project_id, stage_id, task_id, event_id, category, sub_category,
                 file_name, file_path, file_size, mime_type,
                 taken_time, description, tags, operator)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            RETURNING id, file_path, file_size, created_at, operator
        """,
            uuid.UUID(project_id),
            uuid.UUID(stage_id) if stage_id else None,
            uuid.UUID(task_id) if task_id else None,
            uuid.UUID(event_id) if event_id else None,
            category, sub_category,
            file_name, rel_path, file_size, mime_type,
            parsed_taken, description,
            __import__("json").dumps(tags or []),
            operator,
        )

    return {
        "id": str(row["id"]),
        "file_name": file_name,
        "file_path": rel_path,
        "file_size": file_size,
        "category": category,
        "operator": row["operator"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    }


async def get_images(project_id: str,
                     category: str | None = None,
                     stage_id: str | None = None,
                     task_id: str | None = None,
                     event_id: str | None = None,
                     page: int = 1,
                     page_size: int = 50) -> dict:
    """查询项目图片列表（分页）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        # D14.2: 使用 ia 表别名避免 JOIN 后字段歧义
        conditions = [f"ia.project_id = $1"]
        params = [uuid.UUID(project_id)]
        idx = 2

        if category:
            conditions.append(f"ia.category = ${idx}")
            params.append(category)
            idx += 1
        if stage_id:
            conditions.append(f"ia.stage_id = ${idx}")
            params.append(uuid.UUID(stage_id))
            idx += 1
        if task_id:
            conditions.append(f"ia.task_id = ${idx}")
            params.append(uuid.UUID(task_id))
            idx += 1
        if event_id:
            conditions.append(f"ia.event_id = ${idx}")
            params.append(uuid.UUID(event_id))
            idx += 1

        where = " AND ".join(conditions)

        # 总数
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM {_P}.image_assets ia WHERE {where}", *params)

        # 分页 — D14.2: JOIN task/stage/event 获取关联名称
        offset = (page - 1) * page_size
        rows = await conn.fetch(f"""
            SELECT ia.id, ia.project_id, ia.stage_id, ia.task_id, ia.event_id,
                   ia.category, ia.sub_category,
                   ia.file_name, ia.file_path, ia.file_size, ia.mime_type,
                   ia.taken_time, ia.description, ia.tags, ia.created_at,
                   ti.name AS task_name,
                   si.name AS stage_name,
                   e.title AS event_title
            FROM {_P}.image_assets ia
            LEFT JOIN {_P}.task_instances ti ON ia.task_id = ti.id
            LEFT JOIN {_P}.stage_instances si ON ia.stage_id = si.id
            LEFT JOIN {_P}.events e ON ia.event_id = e.id
            WHERE {where}
            ORDER BY ia.created_at DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """, *params, page_size, offset)

    items = [_row_to_dict(r) for r in rows]
    # D14.2: 附加关联名称到列表项
    for item, row in zip(items, rows):
        item["task_name"] = row["task_name"] if row.get("task_name") else None
        item["stage_name"] = row["stage_name"] if row.get("stage_name") else None
        item["event_title"] = row["event_title"] if row.get("event_title") else None
    return {"list": items, "total": total, "page": page, "page_size": page_size}


async def get_image_detail(image_id: str) -> dict | None:
    """获取单张图片元数据（D8.11增强：关联任务/阶段/事件名称）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(f"""
            SELECT ia.id, ia.project_id, ia.stage_id, ia.task_id, ia.event_id,
                   ia.category, ia.sub_category,
                   ia.file_name, ia.file_path, ia.file_size, ia.mime_type,
                   ia.taken_time, ia.description, ia.tags, ia.created_at,
                   ti.name AS task_name,
                   si.name AS stage_name,
                   e.title AS event_title
            FROM {_P}.image_assets ia
            LEFT JOIN {_P}.task_instances ti ON ia.task_id = ti.id
            LEFT JOIN {_P}.stage_instances si ON ia.stage_id = si.id
            LEFT JOIN {_P}.events e ON ia.event_id = e.id
            WHERE ia.id = $1
        """, uuid.UUID(image_id))

    if not row:
        return None

    import json
    d = _row_to_dict(row)
    # D8.11: 附加关联名称
    d["task_name"] = row["task_name"] if row.get("task_name") else None
    d["stage_name"] = row["stage_name"] if row.get("stage_name") else None
    d["event_title"] = row["event_title"] if row.get("event_title") else None
    return d


async def update_image(image_id: str, updates: dict) -> dict:
    """更新图片元数据"""
    pool = get_pool()
    async with pool.acquire() as conn:
        # 检查记录存在
        existing = await conn.fetchval(
            f"SELECT id FROM {_P}.image_assets WHERE id = $1", uuid.UUID(image_id))
        if not existing:
            raise ImageError(ErrorCode.RECORD_NOT_FOUND, f"图片不存在: {image_id}")

        # 动态构建 SET 子句
        set_parts = []
        params = []
        idx = 1

        field_map = {
            "category": "category",
            "sub_category": "sub_category",
            "description": "description",
        }
        for py_key, db_col in field_map.items():
            if py_key in updates and updates[py_key] is not None:
                set_parts.append(f"{db_col} = ${idx}")
                params.append(updates[py_key])
                idx += 1

        if "stage_id" in updates:
            set_parts.append(f"stage_id = ${idx}")
            params.append(uuid.UUID(updates["stage_id"]) if updates["stage_id"] else None)
            idx += 1

        if "task_id" in updates:
            set_parts.append(f"task_id = ${idx}")
            params.append(uuid.UUID(updates["task_id"]) if updates["task_id"] else None)
            idx += 1

        if "event_id" in updates:
            set_parts.append(f"event_id = ${idx}")
            params.append(uuid.UUID(updates["event_id"]) if updates["event_id"] else None)
            idx += 1

        if "taken_time" in updates and updates["taken_time"]:
            try:
                parsed = datetime.fromisoformat(updates["taken_time"].replace("Z", "+00:00"))
                set_parts.append(f"taken_time = ${idx}")
                params.append(parsed)
                idx += 1
            except (ValueError, TypeError):
                pass

        if "tags" in updates and updates["tags"] is not None:
            set_parts.append(f"tags = ${idx}")
            params.append(__import__("json").dumps(updates["tags"]))
            idx += 1

        if not set_parts:
            # 没有更新字段
            row = await conn.fetchrow(
                f"SELECT * FROM {_P}.image_assets WHERE id = $1", uuid.UUID(image_id))
            return _row_to_dict(row)

        params.append(uuid.UUID(image_id))
        query = f"""
            UPDATE {_P}.image_assets
            SET {', '.join(set_parts)}
            WHERE id = ${idx}
            RETURNING id, project_id, stage_id, task_id, event_id, category, sub_category,
                      file_name, file_path, file_size, mime_type,
                      taken_time, description, tags, created_at
        """
        row = await conn.fetchrow(query, *params)

    return _row_to_dict(row)


async def delete_image(image_id: str) -> dict:
    """删除图片（同时删除文件和数据库记录）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT file_path FROM {_P}.image_assets WHERE id = $1",
            uuid.UUID(image_id))
        if not row:
            raise ImageError(ErrorCode.RECORD_NOT_FOUND, f"图片不存在: {image_id}")

        # 删除文件
        abs_path = os.path.join(_DATA_ROOT, row["file_path"])
        if os.path.exists(abs_path):
            os.remove(abs_path)

        # 删除数据库记录
        await conn.execute(
            f"DELETE FROM {_P}.image_assets WHERE id = $1", uuid.UUID(image_id))

    return {"id": image_id, "deleted": True}


async def get_image_stats(project_id: str) -> dict:
    """获取项目图片统计（按分类汇总）"""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT category, COUNT(*) as count
            FROM {_P}.image_assets
            WHERE project_id = $1
            GROUP BY category
            ORDER BY count DESC
        """, uuid.UUID(project_id))

    stats = {r["category"]: r["count"] for r in rows}
    total = sum(stats.values())
    return {"total": total, "by_category": stats}


def get_file_path(rel_path: str) -> str:
    """获取图片文件绝对路径（供路由读取文件用）"""
    return os.path.join(_DATA_ROOT, rel_path)


def _row_to_dict(row) -> dict:
    """asyncpg Record → dict"""
    if row is None:
        return None
    import json
    d = dict(row)
    # UUID → str
    for k in ("id", "project_id", "stage_id", "task_id", "event_id"):
        if d.get(k) is not None:
            d[k] = str(d[k])
    # JSONB → list
    if d.get("tags") and isinstance(d["tags"], str):
        d["tags"] = json.loads(d["tags"])
    # datetime → ISO
    for k in ("taken_time", "created_at"):
        if d.get(k) is not None:
            d[k] = d[k].isoformat()
    return d


async def get_image_archive(project_id: str) -> list:
    """
    D8.13: 图片按装修阶段归档统计

    JOIN stage_instances 获取阶段名称，按阶段分组统计图片数量。
    未关联阶段的图片归入"未分类"。

    返回：[{stage_id, stage_name, sort_order, image_count}]
    """
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f"""
            SELECT
                si.id AS stage_id,
                si.name AS stage_name,
                si.sort_order,
                COUNT(ia.id) AS image_count
            FROM {_P}.stage_instances si
            LEFT JOIN {_P}.image_assets ia
                ON ia.stage_id = si.id AND ia.project_id = $1
            WHERE si.project_id = $1
            GROUP BY si.id, si.name, si.sort_order
            ORDER BY si.sort_order
        """, uuid.UUID(project_id))

        # 统计未关联阶段的图片
        unassigned_count = await conn.fetchval(f"""
            SELECT COUNT(*) FROM {_P}.image_assets
            WHERE project_id = $1 AND stage_id IS NULL
        """, uuid.UUID(project_id))

    result = []
    for r in rows:
        result.append({
            "stage_id": str(r["stage_id"]),
            "stage_name": r["stage_name"],
            "sort_order": r["sort_order"],
            "image_count": r["image_count"],
        })

    # 追加未分类项（如果有）
    if unassigned_count > 0:
        result.append({
            "stage_id": None,
            "stage_name": "未分类",
            "sort_order": 999,
            "image_count": unassigned_count,
        })

    return result
