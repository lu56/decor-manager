"""
V2.7.0 支出台账凭证图片 — 迁移脚本
用法：python migrate_v270_payout_images.py <schema>（默认读 settings.DB_PROJECT_SCHEMA）
新增表：decor_payout_images（支付记录凭证图，一对多）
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
        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {schema}.decor_payout_images (
                id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                record_id       UUID NOT NULL REFERENCES {schema}.decor_payout_records(id) ON DELETE CASCADE,
                file_name       VARCHAR(255) NOT NULL,
                file_path       VARCHAR(500) NOT NULL,
                file_size       BIGINT NOT NULL DEFAULT 0,
                created_at      TIMESTAMPTZ DEFAULT now()
            )
        """)
        await conn.execute(
            f"CREATE INDEX IF NOT EXISTS idx_payout_images_record ON {schema}.decor_payout_images(record_id)")
        print("  = decor_payout_images OK")
        print("\nV2.7.0 凭证图片迁移完成。")
    finally:
        await conn.close()


asyncio.run(main())
