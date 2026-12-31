# CHANGELOG V3.0.1

> 版本号：V3.0.1 ｜ 状态：小版本迭代——首页「装修费用全景」+ 两个线上 BUG 修复
> 原则：不重构数据模型（仅 stages 表加 1 列）、复用现有接口与统计能力、不动付款退款口径、不影响历史数据与 schema 隔离。

## 一、新功能：装修费用全景（首页改版）

打开台账首页即可看清整个装修各环节的费用分布，全景取代统计成为首页主视觉。

### 数据模型（仅加 1 列）

- `decor_payout_stages` 新增 `progress_status` 列（`未开始` / `进行中`，默认 `未开始`）
- 新迁移脚本 `migrate_v301_payout_panorama.py`：幂等、支持 `dry` 试运行与 `revert` 回退

### 口径说明（核心设计）

**费用状态与装修进度状态分开管理**：

- 「已发生支出」= 存在有效付款记录，**系统自动判定**，不可手动设置
- 「进行中 / 未开始」= 装修施工进度，**用户手动**在环节卡右上角徽标点击切换
- 两者互不干扰：已付款但尚未开工、已开工但还没付款，都能如实表达

### 前端

- 概览页（DashboardView）重写：
  - 顶部六项统计压缩为紧凑统计条 + 预算使用率细条（原 ECharts 占比环图移除，统计页仍保留全部图表）
  - 新增「装修费用全景」主模块：环节总数 / 已发生支出环节数 / 尚无费用记录环节数 / 累计付款 / 累计退款 / 实际净支出 六项汇总
  - 14 个预置阶段卡网格（桌面 3 列、平板 2 列、手机 1 列）：阶段名、净支出大数字、付款、退款、记录数、占比
  - 无费用的环节显示 0.00 元 + 「尚无费用记录」徽标，**不隐藏**；有付款的环节显示「已发生支出」徽标
- 费用列表环节直达：概览点环节卡 → `/payout/expenses?stage_id=xxx`，列表顶部显示该环节统计头（付款 / 退款 / 净支出 / 记录数），支持「返回全景」与「新增本环节费用」（弹窗自动预填所属阶段）

### 后端

- `list_stages` / `update_stage` / `dashboard`（stages 节）均返回 `progress_status`
- `update_stage` 校验：`progress_status` 仅允许 `未开始` / `进行中`，其余值拒绝

## 二、BUG 修复（线上问题）

1. **移动端付款弹窗排版错位**：手机原生 date 控件固有宽度撑破左列压住金额输入框。修复：`.po-grid-2 > *` 与输入控件系列增加 `min-width: 0`，已实测两控件边界零重叠。
2. **统计页 500 报错**：月度趋势 SQL 手误 `SUM(ref)` 应为 `SUM(refund)`，导致 asyncpg `UndefinedColumnError`。修复后统计页恢复正常。
3. （已先行推送 `b46b733`）`migrate_v300_payout_v2.py` dry 模式在表未建时即查询导致报错，正式迁移不受影响。

## 三、界面精修（同期迭代，随本版一并发布）

1. **iOS 主屏图标**：`apple-touch-icon.png` 换为方案 C——暖米白底 + 陶土实心剪影小房子（门洞镂空）。**两值化渲染，全图仅 2 色、零渐变零发光**（已像素级验证）；`favicon-32x32/16x16` 同步换为同款（替换旧版深底绿勾图标）。
2. **冷启动回概览页**：新会话初次进入（iOS 主屏图标、外部链接等 `navigate` 型导航）若落在台账子页（统计/费用/设置/详情），自动跳回「费用概览」；站内刷新（`reload`）保留当前页。解决「打开应用默认落在统计页」——原因为添加主屏图标时停留在统计页，图标记住了该地址。
2. **首页「一屏账本」化（方案一）**：顶部合并为一行 4 数字（实际净支出 / 累计付款 / 累计退款 / 待付款），总预算并入预算使用率细条；环节行精简为图标 + 环节名 + 金额 + 进度徽标四元素，去掉行内小字、占比与比例条（明细在环节详情与统计页查看）；0 费用环节金额灰色 0.00；底部只留「记一笔费用 / 导出 Excel」一行小按钮。每行左侧环节专属小图标（15 个手绘线稿：设计图纸/锤子/闪电/水滴/梯子/滚筒刷/门/花洒/汤锅/灯泡/WiFi/沙发/树/纸箱/账本，`StageIcon.vue`），「进行中」环节图标高亮为陶土色。**金额下方小字三态显示付款进度**（一眼可见还有多少未支付）：有未付 → 陶土色「待付 X」（合同−已付）；全付清 → 绿色「已付清」；无费用行淡灰「无费用」。
3. **「最近费用变动」与「最近票据凭证」移出首页**：并排收纳至「统计」页末尾；首页不再展示流水与凭证。
4. **登录页精简**：副标题去掉「奶油中古风」字样；不再展示忘记密码的 NAS 重置命令。

## 修改文件

- 后端新增：`migrate_v301_payout_panorama.py`
- 后端修改：`services/payout_v2_service.py`（BUG②修复 + progress_status 三处）、`routers/payouts_v2.py`（StageUpdateReq 加字段与校验）、`config.py`（v3.0.1）
- 前端新增：`components/StageIcon.vue`（环节图标）
- 前端修改：`views/DashboardView.vue`（全景清单式重写）、`views/ExpenseListView.vue`（环节直达）、`views/StatsView.vue`（收纳最近费用变动）、`views/PayoutLogin.vue`（登录页精简）、`components/ExpenseDialog.vue`（preset 预填）、`styles/payout-theme.scss`（BUG① min-width 修复）、`package.json`（3.0.1）
- 静态资源：`public/apple-touch-icon.png`（iOS 主屏图标）
- `deploy/docker-compose.yml`：APP_VERSION v3.0.1

## NAS 更新（含数据库迁移，约 3 分钟）

```bash
cd /volume1/docker/decor-manager

# 1. 拉新镜像（绕开 latest 缓存，构建号以交付说明为准）
docker pull viplu56/decor-manager:<新构建号>
docker tag viplu56/decor-manager:<新构建号> viplu56/decor-manager:latest
docker-compose up -d --force-recreate

# 2. 数据库迁移（加 progress_status 列，秒级）
docker exec decor-assistant python migrate_v301_payout_panorama.py dry    # 试运行看计划
docker exec decor-assistant python migrate_v301_payout_panorama.py       # 正式执行
```

> 该迁移只做 `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`，幂等可重复执行；`revert` 可删列回退（列内无其他依赖）。

## 验证清单

- 首页为「一屏账本」：顶部一行 4 数字 + 预算细条 + 纯环节清单 + 快捷按钮行；每行左侧图标正常，0 费用环节金额灰色 0.00
- 点环节行金额旁徽标：「未开始 ↔ 进行中」切换成功，且不触发页面跳转
- 点「水电工程」类有费用的环节行：进入费用列表，仅显示该环节费用，顶部统计头数字与明细一致
- 环节详情点「新增本环节费用」：弹窗「装修阶段」已预填当前环节
- 「统计」页末尾并排出现「最近费用变动」与「最近票据凭证」；首页不再有这两个模块
- 登录页副标题无「奶油中古风」字样，无忘记密码命令
- iPhone 上用 Safari「添加到主屏幕」：图标为奶油底小房子；打开后首页环节清单、付款弹窗两列均不重叠
- 统计页正常打开（不再 500），月度趋势图有数据
- 回退：`python migrate_v301_payout_panorama.py revert`

> AI生成
