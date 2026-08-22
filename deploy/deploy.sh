#!/bin/bash
# ================================================================
# 群晖 NAS 一键部署脚本
# 用法：SSH 到 NAS，在此目录下执行 bash deploy.sh
# 前置条件：已安装 Docker 套件，已创建 .env 文件
# ================================================================

set -e

echo "========== 新房装修数字管家部署 =========="
echo ""

# 检查 .env 是否存在
if [ ! -f .env ]; then
    echo "[ERROR] 未找到 .env 文件！"
    echo "请执行: cp .env.example .env && vi .env 填写真实配置"
    exit 1
fi

# 检查 Docker 是否可用
if ! command -v docker &> /dev/null; then
    echo "[ERROR] Docker 未安装或不可用"
    exit 1
fi

echo "[1/4] 拉取最新镜像..."
docker compose pull

echo ""
echo "[2/4] 停止旧容器（如存在）..."
docker compose down || true

echo ""
echo "[3/4] 创建数据目录..."
mkdir -p data decor-data

echo ""
echo "[4/4] 启动容器..."
docker compose up -d

echo ""
echo "========== 部署完成 =========="
echo "访问地址: http://<NAS-IP>:8000"
echo "健康检查: http://<NAS-IP>:8000/api/health"
echo ""
echo "查看日志: docker compose logs -f"
echo "停止服务: docker compose down"
echo "更新镜像: docker compose pull && docker compose up -d"
