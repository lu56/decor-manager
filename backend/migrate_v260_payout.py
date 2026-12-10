"""
V2.6.0 支出台账数据库迁移 — 独立子系统，与现有业务表零关联
用法：python migrate_v260_payout.py <schema>（默认读 settings.DB_PROJECT_SCHEMA）
表：decor_payout_items / decor_payout_records / decor_payout_users / decor_payout_settings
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
        # 1. 条目表（表格一行：序号·项目·总需支出）
        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {schema}.decor_payout_items (
                id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                seq             INT NOT NULL,
                name            VARCHAR(100) NOT NULL,
                total_amount    NUMERIC(12,2) NOT NULL,
                is_estimate     BOOLEAN NOT NULL DEFAULT FALSE,
                remark          TEXT,
                operator        VARCHAR(50),
                created_at      TIMESTAMPTZ DEFAULT now(),
                updated_at      TIMESTAMPTZ DEFAULT now()
            )
        """)
        print("  = decor_payout_items OK")

        # 2. 支付记录表（横向「已支付|日期」组垂直化）
        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {schema}.decor_payout_records (
                id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                item_id         UUID NOT NULL REFERENCES {schema}.decor_payout_items(id) ON DELETE CASCADE,
                amount          NUMERIC(12,2) NOT NULL,
                payment_date    DATE NOT NULL,
                remark          TEXT,
                operator        VARCHAR(50),
                created_at      TIMESTAMPTZ DEFAULT now(),
                updated_at      TIMESTAMPTZ DEFAULT now()
            )
        """)
        await conn.execute(
            f"CREATE INDEX IF NOT EXISTS idx_payout_records_item ON {schema}.decor_payout_records(item_id)")
        print("  = decor_payout_records OK")

        # 3. 独立用户表
        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {schema}.decor_payout_users (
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
        print("  = decor_payout_users OK")

        # 4. 设置表（KV，总预算等）
        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {schema}.decor_payout_settings (
                key             VARCHAR(50) PRIMARY KEY,
                value           TEXT NOT NULL,
                updated_at      TIMESTAMPTZ DEFAULT now()
            )
        """)
        # 默认总预算 65 万
        await conn.execute(f"""
            INSERT INTO {schema}.decor_payout_settings (key, value)
            VALUES ('budget_total', '650000')
            ON CONFLICT (key) DO NOTHING
        """)
        print("  = decor_payout_settings OK（budget_total 默认 650000）")

        print("\nV2.6.0 台账迁移完成。")
    finally:
        await conn.close()


asyncio.run(main())
