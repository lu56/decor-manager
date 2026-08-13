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
COPY backend/ .

# 复制前端静态文件（frontend/ 是源目录，映射到容器的 static/）
COPY frontend/ ./static/

# D8.1 装修图片存储目录（挂载到 NAS volume）
ENV DECOR_DATA_ROOT=/app/decor-data

# 暴露端口
EXPOSE 8000

# 健康检查（用 Python 代替 curl，避免额外安装）
HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
