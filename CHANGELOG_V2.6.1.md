# CHANGELOG V2.6.1

> 版本号：V2.6.1 ｜ 状态：SPA 直链修复

## 修复

- **SPA 直链 404 问题**：Vue Router history 模式下直接访问 `/payout`、`/payout/login`、`/login`、`/home` 等页面 URL，后端找不到对应文件返回 `{"detail":"Not Found"}`（V2.6.0 部署后访问 `/payout` 报此错）
- 修复方式：`main.py` 新增 `StarletteHTTPException` 处理器——非 API、非带扩展名资源的 GET 404 统一返回 `index.html` 交给前端路由
- 带扩展名的资源（.js/.css/.png 等）与 API 路径保持原 404/401 JSON，不污染资源加载与接口语义
- 顺带修正：`config.py` 版本号补上 V2.6.0 漏改（仍为 v2.5.0），统一升至 v2.6.1；`package.json` 同步 2.6.1

## 已验证（TestClient 7 项全过）

| 请求 | 预期 | 结果 |
|------|------|------|
| GET /payout、/payout/login、/login、/home | 200 index.html | PASS |
| GET /assets/some.js、/favicon.ico | 404 JSON | PASS |
| GET /api/not-exist | 401（中间件） | PASS |

## NAS 更新

```bash
cd /volume1/docker/decor-manager
docker-compose pull
docker-compose up -d
```

无需重跑数据库迁移。

> AI生成
