# CHANGELOG V2.6.0

> 版本号：V2.6.0 ｜ 状态：独立支出台账子系统

## 新增：装修支出台账（完全独立子系统）

与现有装修管家**零逻辑关联、零数据共享**，仅共用同一容器与数据库实例。

### 独立性设计
- 独立登录页 `/payout/login`，独立账号表 `decor_payout_users`（与主系统 users 互不相通）
- 独立会话 Cookie `payout_session`（与主系统 `decor_session` 互不干扰，各自登录各自退出）
- 独立 axios 实例 + 独立 pinia store，不 import 主系统任何 store/组件
- 现有 APIKeyMiddleware 对 `/api/payout/*` 整体放行，鉴权由 payouts 路由内自理
- 主系统路由守卫跳过 payout 路由（meta.payout）

### 功能
- 顶部汇总卡：总预算（页面铅笔可改，存 settings 表）/ 总需支出 / 已支付 / 总预算剩余（负数红色警示）
- 条目管理：新建/修改/删除（项目名、总需支出、是否预估、备注），序号自动递增
- 支付记录：条目行展开查看逐笔明细，记一笔（金额+日期，默认今天）/修改/删除
- 查询：项目名关键词搜索（300ms 防抖）
- 金额显示复刻现场习惯：`256,000（25.6万）`；预估条目带"预估"前缀
- Excel 导出（浏览器直接下载）：
  - Sheet1「装修支出表」复刻现场版式（标题+序号/项目/总需支出/总预算剩余/已支付/剩余未付/笔数/备注，冻结表头）
  - Sheet2「支付明细」逐笔流水（项目/金额/支付日期/备注/记录人）
- 记录人留痕：所有创建操作写入 operator
- 登录限速：失败 5 次锁 5 分钟

### 数据库（migrate_v260_payout.py / sql/13）
- `decor_payout_items` 条目（seq/name/total_amount/is_estimate/remark/operator）
- `decor_payout_records` 支付（item_id FK 级联删除/amount/payment_date/remark/operator）
- `decor_payout_users` 台账独立用户
- `decor_payout_settings` KV 设置（budget_total 默认 650000）

### 现有系统改动（仅增量）
- `main.py`：import + include payouts.router（2 行）
- `middleware/auth.py`：`/api/payout/*` 前缀放行（1 处规则，保持隔离的手段）
- `requirements.txt`：+openpyxl
- `router/index.js`：+2 条 payout 路由 + 守卫 meta 判断

## 已验证
- 后端全部文件语法编译通过
- TestClient 实测：`/api/payout/auth/me` 匿名 200；`/api/payout/items` 未登录 401（独立鉴权生效）
- `build_export` 假数据实测生成 Excel（6.4KB）双 Sheet 正常
- 前端 Vite build 零错误

## NAS 部署步骤
1. `docker-compose pull && docker-compose up -d`
2. `docker exec decor-assistant python migrate_v260_payout.py hi_zigong`
3. 访问 `http://NAS_IP:4000/payout` → 独立登录页 → 初始化台账账号 → 录入数据

> AI生成
