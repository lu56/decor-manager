# ================================================================
# 多阶段构建：Node 编译 Vue3 → Python 运行
# ================================================================

# ---------- 阶段 1：构建前端 ----------
FROM node:20-slim AS frontend-builder

WORKDIR /build

# 先复制 package 文件，利用 Docker 层缓存
COPY frontend-vue/package.json frontend-vue/package-lock.json ./

RUN npm ci

# 复制前端源码并构建
COPY frontend-vue/ ./

RUN npm run build

# ---------- 阶段 2：Python 运行时 ----------
FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖（gcc 编译 asyncpg, libpq-dev PostgreSQL 客户端库）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制后端代码
COPY backend/ ./

# 从阶段 1 复制 Vue3 构建产物到 static/ 目录
COPY --from=frontend-builder /build/dist ./static

# D8.1 装修图片存储目录（挂载到 NAS volume）
ENV DECOR_DATA_ROOT=/app/decor-data

# 暴露端口
EXPOSE 8000

# 健康检查（用 Python 代替 curl，避免额外安装）
HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
