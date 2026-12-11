"""
create_user.py — 给主系统 / 支出台账添加登录账号
（页面只提供首账号初始化，后续账号统一走本脚本，防陌生人注册）

容器内执行（镜像 v2.7.1 起已内置）：
  docker exec decor-assistant python create_user.py main   <用户名> <密码> [显示名]
  docker exec decor-assistant python create_user.py payout <用户名> <密码> [显示名]

本地执行（backend 目录，需依赖 + .env）：同样用法。
"""

import asyncio
import sys

sys.path.insert(0, ".")
import asyncpg  # noqa: E402
import bcrypt  # noqa: E402

from config import settings  # noqa: E402

TABLES = {"main": "users", "payout": "decor_payout_users"}


async def main():
    args = sys.argv[1:]
    if len(args) < 3 or args[0] not in TABLES:
        print("用法: python create_user.py main|payout <用户名> <密码> [显示名]")
        raise SystemExit(1)
    system, username, password = args[0], args[1].strip(), args[2]
    display = args[3] if len(args) > 3 else None
    if len(password) < 6:
        print("密码至少 6 位")
        raise SystemExit(1)

    table = TABLES[system]
    conn = await asyncpg.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        database=settings.DB_NAME, user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )
    try:
        exists = await conn.fetchval(
            f"SELECT 1 FROM {settings.DB_PROJECT_SCHEMA}.{table} WHERE username = $1",
            username)
        if exists:
            print(f"用户名已存在: {username}（换个名字再跑）")
            raise SystemExit(1)
        pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode()
        await conn.execute(
            f"INSERT INTO {settings.DB_PROJECT_SCHEMA}.{table} "
            f"(username, password_hash, display_name) VALUES ($1, $2, $3)",
            username, pw_hash, display)
        label = "主系统" if system == "main" else "支出台账"
        print(f"OK：账号「{username}」已加入{label}" + (f"（显示名 {display}）" if display else ""))
    finally:
        await conn.close()


asyncio.run(main())
