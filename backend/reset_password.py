"""
reset_password.py — 忘记密码时重置（主系统 / 支出台账），并列出所有账号
密码为单向加密存储，无法找回，只能重置。

容器内执行（镜像 v2.8.2 起已内置）：
  docker exec decor-assistant python reset_password.py list
  docker exec decor-assistant python reset_password.py main   <用户名> <新密码>
  docker exec decor-assistant python reset_password.py payout <用户名> <新密码>

本地执行（backend 目录，需依赖 + .env）：同样用法。
"""

import asyncio
import sys

sys.path.insert(0, ".")
import asyncpg  # noqa: E402
import bcrypt  # noqa: E402

from config import settings  # noqa: E402

TABLES = {"main": ("users", "主系统"), "payout": ("decor_payout_users", "支出台账")}


async def connect():
    return await asyncpg.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        database=settings.DB_NAME, user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )


async def show_all(conn):
    for table, label in TABLES.values():
        rows = await conn.fetch(
            f"SELECT username, display_name, is_active, last_login_at "
            f"FROM {settings.DB_PROJECT_SCHEMA}.{table} ORDER BY created_at")
        print(f"[{label}]（{settings.DB_PROJECT_SCHEMA}.{table}）共 {len(rows)} 个账号：")
        if not rows:
            print("  （无）")
        for r in rows:
            name = f"「{r['username']}」" + (f" 显示名:{r['display_name']}" if r["display_name"] else "")
            state = "正常" if r["is_active"] else "已停用"
            last = f" 上次登录:{r['last_login_at']:%Y-%m-%d %H:%M}" if r["last_login_at"] else " 从未登录"
            print(f"  {name}（{state}{last}）")
        print()


async def reset_one(conn, system, username, password):
    table, label = TABLES[system]
    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode()
    n = await conn.execute(
        f"UPDATE {settings.DB_PROJECT_SCHEMA}.{table} "
        f"SET password_hash = $1, updated_at = now() WHERE username = $2",
        pw_hash, username)
    if n == "UPDATE 0":
        print(f"用户名不存在：{username}（先跑 reset_password.py list 查看账号名）")
        raise SystemExit(1)
    print(f"OK：{label}账号「{username}」密码已重置，直接用新密码登录即可（无需重启容器）")


async def main():
    args = sys.argv[1:]
    conn = await connect()
    try:
        if args and args[0] == "list":
            await show_all(conn)
            return
        if len(args) != 3 or args[0] not in TABLES:
            print("用法: python reset_password.py list")
            print("      python reset_password.py main|payout <用户名> <新密码（至少6位）>")
            raise SystemExit(1)
        system, username, password = args[0], args[1].strip(), args[2]
        if len(password) < 6:
            print("密码至少 6 位")
            raise SystemExit(1)
        await reset_one(conn, system, username, password)
    finally:
        await conn.close()


asyncio.run(main())
