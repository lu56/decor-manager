"""
database.py - 数据库连接池管理
职责：asyncpg 连接池创建/关闭、连接获取上下文管理器
所属层：应用入口层
依据：06_开发环境初始化与代码骨架设计.md 第十章
"""

import asyncpg
from config import settings

_pool: asyncpg.Pool | None = None


async def init_pool():
    """在应用 startup 时创建连接池"""
    global _pool
    _pool = await asyncpg.create_pool(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        database=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        min_size=settings.DB_POOL_MIN,
        max_size=settings.DB_POOL_MAX,
    )


async def close_pool():
    """在应用 shutdown 时关闭连接池"""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


def get_pool() -> asyncpg.Pool:
    """获取连接池实例"""
    if _pool is None:
        raise RuntimeError("数据库连接池未初始化")
    return _pool
