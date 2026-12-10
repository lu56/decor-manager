# CHANGELOG V2.5.0

> 版本号：V2.5.0 ｜ 状态：用户认证升级

## 新增功能

### 用户认证体系（双人记账 + 外网访问）
- **账号密码登录**：登录页 + 首账号初始化入口，bcrypt 密码哈希
- **JWT 会话**：7 天有效，httpOnly Cookie（`decor_session`），图片接口纳入 Cookie 认证
- **双轨认证**：浏览器 Cookie JWT + 脚本 X-API-Key 并存，旧脚本调用不受影响
- **登录限速**：单用户名失败 5 次锁 5 分钟
- **修改密码**：`PUT /api/auth/password`（需登录）

### 记录人留痕（谁记的账一目了然）
- 费用项目、付款流水、装修事件、图片上传写入 `operator` 字段
- 费用列表、付款流水弹窗新增「记录人」列
- 脚本调用（X-API-Key）留痕为 `script`

## 数据库变更（12_v250_auth_migration.sql / migrate_v250_auth.py）
- 新表：`users`（username/password_hash/display_name/is_active/last_login_at）
- 加列：`expense_items`/`expense_payments`/`events`/`issues`/`image_assets`/`material_records` 加 `operator VARCHAR(50)`

## 安全增强
- 前端不再依赖内置 API Key 作主要认证（Cookie 会话为主）
- 图片文件接口取消免认证豁免（原 V2.4.x 任何人有 image_id 即可访问）
- 401 统一跳转登录页，避免循环跳转

## 修改文件
- 后端新增：`routers/auth.py`、`services/auth_service.py`、`utils/request_user.py`、`migrate_v250_auth.py`、`sql/12_v250_auth_migration.sql`
- 后端修改：`middleware/auth.py`（双轨）、`main.py`（注册 auth）、`config.py`（JWT_SECRET + 版本号）、`requirements.txt`（bcrypt/PyJWT）
- 留痕改造：`expense_service.py`、`event_service.py`、`image_service.py` 及对应 routers
- 前端新增：`views/LoginView.vue`
- 前端修改：`router/index.js`（登录页+守卫）、`api/request.js`（withCredentials+401 跳转）、`stores/auth.js`（会话态）、`DefaultLayout.vue`（用户名徽标+退出）、`ExpenseView.vue`/`PaymentDialog.vue`（记录人列）、`package.json`（2.5.0）

## 已验证
- 后端全部文件语法编译通过
- auth 5 条路由注册确认（login/me/logout/password/init）
- TestClient 实测 `/api/auth/me` 200 正常返回
- 前端 Vite build 零错误
- 待 NAS 部署后冒烟：init → login → 留痕写入 → 双轨访问

## 部署注意（NAS 更新步骤）
1. `docker-compose pull && docker-compose up -d`（先确认 compose 两个 SCHEMA 均为 hi_zigong）
2. 容器内执行迁移：`docker exec decor-assistant python migrate_v250_auth.py hi_zigong`
3. 浏览器打开系统 → 自动跳登录页 → 初始化账号 → 登录使用

> AI生成
