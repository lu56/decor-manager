"""
V3.0.1 装修费用全景 — 迁移脚本
变更：decor_payout_stages 增加 progress_status 列（装修进度状态，与费用状态分开管理）
取值：'未开始'（默认）| '进行中'（用户手动设置；'已发生支出'由付款数据自动推导，不入库）
不改动任何现有数据、不重复插入预置阶段与分类。

用法（容器内执行）：
  python migrate_v301_payout_panorama.py        # 执行
  python migrate_v301_payout_panorama.py dry    # 试运行
  python migrate_v301_payout_panorama.py revert # 回退（删除该列）
"""

import asyncio
import sys

import asyncpg

sys.path.insert(0, ".")
from config import settings  # noqa: E402

S = settings.DB_PROJECT_SCHEMA


async def connect():
    return await asyncpg.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        database=settings.DB_NAME, user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )


async def column_exists(conn, table: str, column: str) -> bool:
    return await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM information_schema.columns "
        "WHERE table_schema = $1 AND table_name = $2 AND column_name = $3)",
        S, table, column)


async def run(mode: str):
    dry = mode == "dry"
    conn = await connect()
    try:
        print(f"连接 {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}，schema: {S}")
        print(("【试运行】" if dry else "") + "V3.0.1 全景迁移：decor_payout_stages.progress_status")
        exists = await column_exists(conn, "decor_payout_stages", "progress_status")
        if exists:
            print("  = progress_status 列已存在，跳过")
            return
        if dry:
            print("  [dry] 将执行：ALTER TABLE decor_payout_stages "
                  "ADD COLUMN progress_status VARCHAR(20) NOT NULL DEFAULT '未开始'")
            print("【试运行】未做任何修改。")
            return
        async with conn.transaction():
            await conn.execute(
                f'ALTER TABLE {S}.decor_payout_stages '
                f"ADD COLUMN progress_status VARCHAR(20) NOT NULL DEFAULT '未开始'")
        n = await conn.fetchval(
            f"SELECT count(*) FROM {S}.decor_payout_stages WHERE progress_status = '未开始'")
        print(f"  = 列已添加，{n} 个阶段默认状态「未开始」（现有数据零改动）")
        print("V3.0.1 迁移完成。")
    finally:
        await conn.close()


async def revert():
    conn = await connect()
    try:
        print(f"回退：删除 {S}.decor_payout_stages.progress_status 列")
        if await column_exists(conn, "decor_payout_stages", "progress_status"):
            await conn.execute(
                f'ALTER TABLE {S}.decor_payout_stages DROP COLUMN progress_status')
            print("  - 列已删除")
        else:
            print("  - 列不存在，无需回退")
        print("回退完成。")
    finally:
        await conn.close()


def main():
    mode = (sys.argv[1] if len(sys.argv) > 1 else "migrate").lower()
    asyncio.run(run(mode) if mode != "revert" else revert())


if __name__ == "__main__":
    main()
