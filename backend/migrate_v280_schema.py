"""
V2.8.0 Schema 独立化迁移 — 装修管家表从 hi_zigong 搬到独立 schema
背景：生产全部表此前落在 hi_zigong 下，与工作表混放；本次按项目原规划拆分为
      decor_template（模板 4 张）/ decor_project（业务 23 张），与工作表彻底隔离。
用法（容器内执行）：
  python migrate_v280_schema.py          # 正向：hi_zigong → decor_template / decor_project
  python migrate_v280_schema.py dry      # 试运行：只打印计划，不动数据库
  python migrate_v280_schema.py revert   # 回退：decor_template / decor_project → hi_zigong
特性：
  - 幂等：目标已存在的表自动跳过，可重复执行
  - 白名单：只搬清单内 27 张表，绝不触碰 hi_zigong 下其他（工作）表
  - 序列跟随：serial 列的序列一并搬到目标 schema
  - 事务：全部搬完才提交，中途失败自动回滚
"""

import asyncio
import sys

import asyncpg

sys.path.insert(0, ".")
from config import settings  # noqa: E402

LEGACY_SCHEMA = "hi_zigong"
TEMPLATE_SCHEMA = "decor_template"
PROJECT_SCHEMA = "decor_project"

# 模板表（→ decor_template）
TEMPLATE_TABLES = [
    "stage_templates",
    "task_templates",
    "checklist_templates",
    "stage_dependencies",
]

# 业务表（→ decor_project，含历史遗留表，存在才搬）
PROJECT_TABLES = [
    "projects",
    "stage_instances",
    "task_instances",
    "task_logs",
    "checklist_results",
    "issues",
    "issue_logs",
    "budget_items",
    "budget_payments",
    "materials",
    "image_assets",
    "events",
    "material_records",
    "expense_records",
    "expense_items",
    "expense_payments",
    "migration_log",
    "users",
    "decor_payout_users",
    "decor_payout_items",
    "decor_payout_records",
    "decor_payout_settings",
    "decor_payout_images",
]


async def table_exists(conn, schema, table):
    return await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
        "WHERE table_schema = $1 AND table_name = $2 AND table_type = 'BASE TABLE')",
        schema, table,
    )


async def owned_sequences(conn, table, table_schema, seq_schema):
    """查某张表 serial 列拥有的序列名（表已搬至 table_schema、序列还在 seq_schema 时）"""
    return [
        r["seq_name"]
        for r in await conn.fetch(
            "SELECT s.relname AS seq_name "
            "FROM pg_depend d "
            "JOIN pg_class s ON s.oid = d.objid AND s.relkind = 'S' "
            "JOIN pg_namespace sn ON sn.oid = s.relnamespace AND sn.nspname = $2 "
            "JOIN pg_class t ON t.oid = d.refobjid AND t.relkind = 'r' AND t.relname = $3 "
            "JOIN pg_namespace tn ON tn.oid = t.relnamespace AND tn.nspname = $1 "
            "WHERE d.deptype = 'a'",
            table_schema, seq_schema, table,
        )
    ]


async def build_plan(conn, mapping):
    """返回 (待搬迁, 已在目标, 双边冲突, 两边均无)"""
    moves, done, conflict, absent = [], [], [], []
    for table, src, dst in mapping:
        in_src = await table_exists(conn, src, table)
        in_dst = await table_exists(conn, dst, table)
        if in_src and in_dst:
            conflict.append((table, src, dst))
        elif in_src:
            moves.append((table, src, dst))
        elif in_dst:
            done.append((table, dst))
        else:
            absent.append(table)
    return moves, done, conflict, absent


async def run(mode):
    forward = mode != "revert"
    if forward:
        mapping = [(t, LEGACY_SCHEMA, TEMPLATE_SCHEMA) for t in TEMPLATE_TABLES] + \
                  [(t, LEGACY_SCHEMA, PROJECT_SCHEMA) for t in PROJECT_TABLES]
    else:
        mapping = [(t, TEMPLATE_SCHEMA, LEGACY_SCHEMA) for t in TEMPLATE_TABLES] + \
                  [(t, PROJECT_SCHEMA, LEGACY_SCHEMA) for t in PROJECT_TABLES]

    print(f"连接 {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
    if mode == "dry":
        print("【试运行】只打印计划，不修改数据库\n")
    elif forward:
        print(f"正向搬迁：{LEGACY_SCHEMA} → {TEMPLATE_SCHEMA} / {PROJECT_SCHEMA}\n")
    else:
        print(f"回退搬迁：{TEMPLATE_SCHEMA} / {PROJECT_SCHEMA} → {LEGACY_SCHEMA}\n")

    conn = await asyncpg.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        database=settings.DB_NAME, user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )
    try:
        moves, done, conflict, absent = await build_plan(conn, mapping)

        if moves:
            print(f"将搬迁 {len(moves)} 张表：")
            for table, src, dst in moves:
                print(f"  {src}.{table}  →  {dst}.{table}")
        if done:
            print(f"已在目标 schema，跳过 {len(done)} 张：{', '.join(t for t, _ in done)}")
        if conflict:
            print(f"!! 两边同时存在，需人工处理 {len(conflict)} 张：")
            for table, src, dst in conflict:
                print(f"  {src}.{table} 与 {dst}.{table} 同时存在")
            print("   建议：确认目标表可废弃后手动 DROP，再重跑本脚本")
        if absent:
            print(f"两边均不存在（未建过，忽略 {len(absent)} 张）：{', '.join(absent)}")

        if mode == "dry":
            print("\n【试运行】未做任何修改。确认无误后执行：python migrate_v280_schema.py")
            return
        if not moves:
            print("\n无表需要搬迁。")
            return

        # 正式搬迁（整体一个事务，中途失败自动回滚）
        async with conn.transaction():
            if forward:
                for schema in (TEMPLATE_SCHEMA, PROJECT_SCHEMA):
                    await conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
                    print(f"  + schema 就绪：{schema}")
            else:
                await conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{LEGACY_SCHEMA}"')

            for table, src, dst in moves:
                await conn.execute(f'ALTER TABLE "{src}"."{table}" SET SCHEMA "{dst}"')
                for seq in await owned_sequences(conn, table, dst, src):
                    await conn.execute(f'ALTER SEQUENCE "{src}"."{seq}" SET SCHEMA "{dst}"')
                    print(f"  + 序列 {seq} 随表搬迁")
                print(f"  = {src}.{table} → {dst}.{table} 完成")
        print(f"\n搬迁完成：{len(moves)} 张表，事务已提交。")

        # 搬后行数核对
        print("\n目标 schema 行数核对：")
        for table, src, dst in moves:
            n = await conn.fetchval(f'SELECT count(*) FROM "{dst}"."{table}"')
            print(f"  {dst}.{table}: {n} 行")

        if forward:
            left = await conn.fetchval(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = $1 AND table_type = 'BASE TABLE'",
                LEGACY_SCHEMA,
            )
            print(f"\n{LEGACY_SCHEMA} 下剩余 {left} 张表（工作表，装修管家已全部移出）")
    finally:
        await conn.close()


def main():
    mode = (sys.argv[1] if len(sys.argv) > 1 else "migrate").lower()
    if mode not in ("migrate", "dry", "revert"):
        print("用法：python migrate_v280_schema.py [dry|revert]")
        sys.exit(1)
    asyncio.run(run(mode))


if __name__ == "__main__":
    main()
