# CHANGELOG V3.0.0

> 版本号：V3.0.0 ｜ 状态：支出台账子系统大版本——升级为「家庭装修费用管理系统」
> 原则：不推倒重建。在原子系统上迭代：架构、登录、鉴权、图片能力全部复用，旧 items/records 数据原样保留并复制迁移。

## 一、数据模型（新表族，与旧表并行不覆盖）

- `decor_payout_stages` 装修阶段（可增删改排停用，UNIQUE name）
- `decor_payout_categories` 费用分类（归属阶段，可增删改排停用）
- `decor_payout_expenses` 费用/合同（名称、阶段、分类、商家、合同金额、日期、备注、记录人）
- `decor_payout_payments` 多次付款（类型：定金/预付款/首付款/进度款/中期款/尾款/追加款/其他；金额、日期、方式、备注）
- `decor_payout_refunds` 退款及收入（单列记录，不改原始支出，可关联费用或独立）
- `decor_payout_images` 扩展 `owner_type/owner_id`：同一张图片表现在可挂"旧支付记录（record）/ 新费用（expense）/ 退款（refund）"
- 预置 14 个装修阶段 + 105 个费用分类（详见 migrate 脚本 PRESET_STAGES，与需求文档逐字一致）
- **旧数据兼容**：升级时把旧 items/records 复制迁移进新模型（归入「历史账（升级前）」阶段，remark 标注升级前预估条目），旧凭证图 owner 转挂新费用；幂等标记 `v3_migrated_items` 防重复迁移；旧三表从不删改，revert 一键回退

核心口径：**实际净支出 = 累计实际付款 − 累计退款**；合同金额 ≠ 实际支出；待付款 = 合同 − 已付。

## 二、后端（routers/payouts_v2.py + services/payout_v2_service.py）

前缀 `/api/payout/v2`（auth 中间件整体放行 /api/payout，路由内 payout_session Cookie 鉴权，与主系统零关联）：

- 阶段/分类 CRUD（删除保护：有历史费用时拒绝并提示改用停用）
- 费用 CRUD + 组合筛选（阶段/分类/状态/商家/关键词/日期区间/排序）、详情聚合
- 付款/退款 CRUD（多笔付款自动汇总已付/待付/进度；退款单列）
- 图片：owner 模式上传（payout/{expense|refund}/{id}/ 文件夹隔离），读取复用 v2.7 路由
- 仪表盘聚合：六项统计 + 预算使用率 + 阶段统计（占比）+ 状态金额分布 + 最近变动 + 最近凭证
- 统计页数据：分类明细聚合、月度付款/退款趋势、待付款清单
- Excel 三 Sheet 导出（费用总表/付款明细/退款明细，米色系表头，金额两位小数）

## 三、前端（奶油中古风 Creamy Vintage）

- `payout/styles/payout-theme.scss`：完整设计令牌（暖米白 #F7F3EC 底、奶油白卡片、奶咖主色、陶土强调、低饱和绿/红、18px 圆角、柔和阴影）；作用域 `.payout-app`，主系统零污染
- `layout/PayoutLayout.vue` 新布局：顶栏（品牌+导航+用户）+ 桌面内联导航 + 手机底部 Tab（概览/费用/统计/设置）
- `/payout` 概览 DashboardView：六宫格统计卡、预算使用率进度条（超支变陶土红）、阶段占比环形图（ECharts）、付款状态分布、最近费用变动（付款/退款/新增）、最近票据凭证九宫格
- `/payout/expenses` 列表：多条件筛选（阶段/分类/状态/日期区间/排序/关键词）+ 卡片行（四金额 + 付款进度条）+ 新建/编辑弹窗（ExpenseDialog）
- `/payout/expenses/:id` 详情：全信息 + 五金额 + 付款进度；付款/退款各自增删改 + 凭证图集（上传/预览/删除）全屏查看
- `/payout/stats` 统计：阶段条形图、月度趋势双线、预算构成环图、分类排行 Top12、待付款表
- `/payout/settings` 设置：总预算编辑、阶段/分类管理（增/改/删/排序值/停用启用，删除保护）、数据管理（导出/说明）
- 登录页奶油化，保留首账号初始化流程；忘了密码提示 reset_password.py
- 移动端：底部导航 + 全页面响应式；`100dvh`、safe-area、触摸目标 ≥40px

## 四、V2.8.1 顺带说明（合并入本期）

- 修复付款流水 SQL 漏查 operator 列；操作人统一显示 display_name（存 username 口径不变）

## 修改文件

- 后端新增：`migrate_v300_payout_v2.py`、`services/payout_v2_service.py`、`routers/payouts_v2.py`
- 后端修改：`main.py`（注册 v2 路由）、`config.py`（v3.0.0，schema 注释更新）
- 前端新增：`payout/styles/payout-theme.scss`、`layout/PayoutLayout.vue`、`views/{DashboardView,ExpenseListView,ExpenseDetailView,StatsView,SettingsView}.vue`、`components/ExpenseDialog.vue`、`format.js`
- 前端修改：`payout/api.js`（v2 API + 预算读写）、`payout/views/PayoutLogin.vue`（奶油化+保留init）、`router/index.js`（/payout 子路由）、`main.js`（挂主题）、`package.json`（3.0.0）
- `deploy/docker-compose.yml`：APP_VERSION v3.0.0

## NAS 更新（含数据库迁移，5 分钟）

```bash
cd /volume1/docker/decor-manager
docker-compose pull && docker-compose up -d        # 1. 换新镜像（先跑起来，旧页面仍可用）

docker exec decor-assistant python migrate_v300_payout_v2.py dry    # 2. 试运行看计划
docker exec decor-assistant python migrate_v300_payout_v2.py        # 3. 正式建表+预置+旧数据迁移（秒级）
```

> 迁移在容器里用环境变量连库，无需手动 SQL。若之前还没执行 V2.8.0 的 schema 迁移，先跑 `migrate_v280_schema.py`（见 CHANGELOG_V2.8.0），再跑 v300。

## 验证清单

- 旧数据可见：概览/费用列表出现「历史账（升级前）」阶段条目，金额与升级前一致，旧凭证缩略图能打开
- 新建一笔费用 → 详情页记两笔付款（定金+尾款）→ 顶部已付/待付/进度自动汇总
- 记一笔退款 → 概览「累计退款」「实际净支出」变化，原支出金额不变
- 设置页加/改名/停用一个阶段和分类；删除有费用的分类被拒绝并提示
- 导出 Excel 三个 Sheet 数字与页面一致；手机打开各页布局正常、底部导航可用
- 回退：`python migrate_v300_payout_v2.py revert`（旧三表从未动过，随时可退）

> AI生成
