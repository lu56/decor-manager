# CHANGELOG V2.8.0

> 版本号：V2.8.0 ｜ 状态：Schema 独立化——装修管家表从 hi_zigong 迁至独立 schema

## 一、背景与方案

生产库全部 27 张表此前落在 `hi_zigong` schema 下，与计费稽核工作表混放，存在误操作和口径混淆风险。本次按项目原规划（06 号设计文档）拆分为双 schema：

- `decor_template`：模板表 4 张（stage_templates / task_templates / checklist_templates / stage_dependencies）
- `decor_project`：业务表 23 张（projects 系 10 张 + image_assets / events / material_records / expense_records + expense_items / expense_payments / migration_log + users + decor_payout_* 5 张）
- `hi_zigong` 下仅剩工作表（zg_lyy_zq_* 等），装修管家全部移出，彻底隔离

**搬迁方式**：`ALTER TABLE ... SET SCHEMA`，catalog 级操作、秒级完成、数据与 OID 不动、外键索引自动跟随；serial 列的序列一并随表搬迁。业务代码全部通过 `DB_TEMPLATE_SCHEMA` / `DB_PROJECT_SCHEMA` 环境变量动态拼接表名，**改配置即切换，代码零改动**。

## 二、新增迁移脚本 `migrate_v280_schema.py`

```bash
python migrate_v280_schema.py          # 正向：hi_zigong → decor_template / decor_project
python migrate_v280_schema.py dry      # 试运行：只打印计划，不动数据库
python migrate_v280_schema.py revert   # 回退：decor_* → hi_zigong
```

- **幂等**：目标已存在的表自动跳过，可重复执行
- **白名单**：只搬 27 张清单内表，绝不触碰 hi_zigong 下其他表
- **事务**：全部搬完才提交，中途失败自动回滚
- **核对**：搬完打印每表行数 + hi_zigong 剩余表数
- **冲突保护**：两边同名表同时存在时跳过并提示人工处理

## 修改文件

- 新增：`backend/migrate_v280_schema.py`
- 修改：`backend/config.py`（v2.8.0）、`deploy/docker-compose.yml`（APP_VERSION 同步 v2.8.0，schema 变量维持规划值 decor_template / decor_project）

## 三、App 图标资源（并入 V2.8.0）

全站此前未配置任何图标（public 目录为空、浏览器标签页 404、iOS 添加到主屏幕只能拿网页截图当图标）。本次补齐：

- `frontend-vue/public/apple-touch-icon.png`（180×180）：iOS 主屏标准图标——房子轮廓 + 绿色对勾、深蓝黑底（#0f172a），与台账深色风格呼应，主系统/台账通用；不透明 RGB（iOS 不支持 alpha）
- `frontend-vue/public/favicon-32x32.png` / `favicon-16x16.png`：浏览器标签页图标
- `frontend-vue/index.html` 补 3 行 link 声明（16/32/180）

> 加桌面指引：Safari 打开地址并登录好 → 底部分享按钮 → 「添加到主屏幕」。已添加过的旧图标是截图，删除后重新添加一次即可换为正式图标。

## 四、顶栏显示 display_name（V2.8.0）

**问题**：display_name 登录时存入库里，但界面顶栏（主系统徽标、台账用户名）只会显示登录账号 username——`/api/auth/me` 只从 JWT（不含 display_name）回 id+username，前端 store 也只取 username。

**修复**（口径维持原约定：**记录人/操作日志仍记 username**，保证留痕口径一致，仅顶栏展示变化）：

- 后端：两处 `/me`（`routers/auth.py`、`routers/payouts.py`）登录态下查库取最新 display_name 一并返回；查库失败回退 username，不影响会话判断。display_name 不进 JWT——**直接改库后刷新页面即可见，无需重新登录、无需重签 token**
- 前端：`stores/auth.js` 与 `payout/payoutStore.js` 的 displayName 计算属性改为 `display_name || username`，checkSession 透传 display_name；`PayoutView.vue` 顶栏改用 displayName；主系统 `DefaultLayout.vue` 用的就是 store 的 displayName，无需改动
- `package.json` 版本号 2.7.0 → 2.8.0（顶栏版本徽标来源于此，与后端对齐）

> 由于 /me 实时查库，你之前在库里改好的 display_name，升级后刷新页面（或退出重进）即生效，无需任何再次修改。

> AI生成
