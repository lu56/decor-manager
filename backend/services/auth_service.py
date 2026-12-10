"""
services/auth_service.py - 用户认证服务
职责：用户查询/创建、bcrypt 密码校验、JWT 签发/验证、登录限速
所属层：服务层
依据：V2.5.0 用户认证与外网访问方案
新增依赖：bcrypt、PyJWT（requirements.txt 已加）
"""

import time
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from database import get_pool
from config import settings

# ---------------- JWT 配置 ----------------
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_DAYS = 7          # Cookie 会话 7 天
COOKIE_NAME = "decor_session"

# 密钥：优先环境变量 JWT_SECRET；未配置时基于 API_KEY 派生（保证重启后签名一致且不额外暴露）
JWT_SECRET = getattr(settings, "JWT_SECRET", "") or f"decor-jwt-{settings.API_KEY}"


class AuthError(Exception):
    """认证业务错误"""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(msg)


# ---------------- 登录限速 ----------------
# 按用户名计数：失败 5 次锁 5 分钟（内存实现，重启清零，足够防爆破）
_MAX_FAILS = 5
_LOCK_SECONDS = 300
_login_fails: dict[str, list[float]] = {}


def _check_rate_limit(username: str):
    now = time.time()
    fails = [t for t in _login_fails.get(username, []) if now - t < _LOCK_SECONDS]
    if len(fails) >= _MAX_FAILS:
        raise AuthError(1005, "失败次数过多，请5分钟后再试")
    _login_fails[username] = fails


def _record_fail(username: str):
    _login_fails.setdefault(username, []).append(time.time())


def _clear_fails(username: str):
    _login_fails.pop(username, None)


# ---------------- 密码 ----------------

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


# ---------------- JWT ----------------

def issue_token(user_id: str, username: str) -> str:
    payload = {
        "sub": user_id,
        "username": username,
        "exp": datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRE_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> dict | None:
    """返回 payload 或 None"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
    if not payload.get("sub") or not payload.get("username"):
        return None
    return payload


# ---------------- 用户表操作 ----------------

async def get_user_by_username(username: str) -> dict | None:
    pool = get_pool()
    row = await pool.fetchrow(
        f"SELECT id, username, password_hash, display_name, is_active, last_login_at "
        f"FROM {settings.DB_PROJECT_SCHEMA}.users WHERE username = $1",
        username,
    )
    return dict(row) if row else None


async def user_count() -> int:
    pool = get_pool()
    return await pool.fetchval(f"SELECT count(*) FROM {settings.DB_PROJECT_SCHEMA}.users")


async def create_user(username: str, password: str, display_name: str | None = None) -> dict:
    """创建用户（首个用户初始化用），用户名长度/字符校验在路由层"""
    pool = get_pool()
    if await get_user_by_username(username):
        raise AuthError(1006, "用户名已存在")
    row = await pool.fetchrow(
        f"INSERT INTO {settings.DB_PROJECT_SCHEMA}.users (username, password_hash, display_name) "
        f"VALUES ($1, $2, $3) "
        f"RETURNING id, username, display_name",
        username, hash_password(password), display_name,
    )
    return dict(row)


async def update_last_login(user_id: str):
    pool = get_pool()
    await pool.execute(
        f"UPDATE {settings.DB_PROJECT_SCHEMA}.users SET last_login_at = now(), updated_at = now() "
        f"WHERE id = $1",
        user_id,
    )


async def update_password(user_id: str, old_password: str, new_password: str):
    pool = get_pool()
    row = await pool.fetchrow(
        f"SELECT password_hash FROM {settings.DB_PROJECT_SCHEMA}.users WHERE id = $1",
        user_id,
    )
    if not row or not verify_password(old_password, row["password_hash"]):
        raise AuthError(1007, "原密码错误")
    await pool.execute(
        f"UPDATE {settings.DB_PROJECT_SCHEMA}.users "
        f"SET password_hash = $1, updated_at = now() WHERE id = $2",
        hash_password(new_password), user_id,
    )


# ---------------- 登录入口 ----------------

async def login(username: str, password: str) -> dict:
    """校验并返回 {token, user}；失败抛 AuthError"""
    username = username.strip()
    if not username or not password:
        raise AuthError(1001, "用户名或密码不能为空")

    _check_rate_limit(username)

    user = await get_user_by_username(username)
    if user is None or not verify_password(password, user["password_hash"]):
        _record_fail(username)
        raise AuthError(1002, "用户名或密码错误")
    if not user["is_active"]:
        raise AuthError(1003, "账号已停用")

    _clear_fails(username)
    await update_last_login(user["id"])
    token = issue_token(str(user["id"]), user["username"])
    return {
        "token": token,
        "user": {
            "id": str(user["id"]),
            "username": user["username"],
            "display_name": user["display_name"] or user["username"],
        },
    }
