"""
V2.5.0 数据库迁移执行脚本 — 12_v250_auth_migration 的参数化版本
用法：python migrate_v250_auth.py <schema>
示例：python migrate_v250_auth.py hi_zigong
     （生产用 hi_zigong，因为当前所有业务表都在该 schema；服务器连 PG 凭据读 backend/.env）
"""

import asyncio
import sys

import asyncpg

sys.path.insert(0, ".")
from config import settings  # noqa: E402


async def main():
    schema = sys.argv[1] if len(sys.argv) > 1 else settings.DB_PROJECT_SCHEMA
    print(f"连接 {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}，目标 schema: {schema}")

    conn = await asyncpg.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        database=settings.DB_NAME, user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )
    try:
        # 1. users 表
        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {schema}.users (
                id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                username        VARCHAR(50) NOT NULL UNIQUE,
                password_hash   VARCHAR(200) NOT NULL,
                display_name    VARCHAR(100),
                is_active       BOOLEAN NOT NULL DEFAULT TRUE,
                last_login_at   TIMESTAMPTZ,
                created_at      TIMESTAMPTZ DEFAULT now(),
                updated_at      TIMESTAMPTZ DEFAULT now()
            )
        """)
        print("[1/2] users 表 OK")

        # 2. 业务表 operator 列（幂等）
        for table in ["expense_items", "expense_payments", "events",
                      "issues", "image_assets", "material_records"]:
            exists = await conn.fetchval(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_schema=$1 AND table_name=$2 AND column_name='operator'",
                schema, table,
            )
            table_exists = await conn.fetchval(
                "SELECT 1 FROM information_schema.tables WHERE table_schema=$1 AND table_name=$2",
                schema, table,
            )
            if table_exists and not exists:
                await conn.execute(f"ALTER TABLE {schema}.{table} ADD COLUMN operator VARCHAR(50)")
                print(f"  + {table}.operator")
            elif not table_exists:
                print(f"  - {table} 不存在，跳过")
            else:
                print(f"  = {table}.operator 已存在")

        print("[2/2] operator 字段 OK")
        print("\n迁移完成。首次使用请在登录页初始化账号。")
    finally:
        await conn.close()


asyncio.run(main())
