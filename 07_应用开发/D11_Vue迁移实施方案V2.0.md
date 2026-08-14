---
AIGC:
  ContentProducer: '001191110102MAD55U9H0F10002'
  ContentPropagator: '001191110102MAD55U9H0F10002'
  Label: '1'
  ProduceID: '5cba249b-befb-4a22-9797-8433d47fc086'
  PropagateID: '5cba249b-befb-4a22-9797-8433d47fc086'
  ReservedCode1: 'b127b1b4-feee-4fd2-8752-70b861f57a75'
  ReservedCode2: 'b127b1b4-feee-4fd2-8752-70b861f57a75'
---

# D11 Vue3 前端迁移实施方案 V2.0

| 项目 | 内容 |
|------|------|
| 项目名称 | 新房装修数字管家 |
| 文档编号 | D11 |
| 文档类型 | 实施方案（修订版） |
| 当前版本 | V1.0 (D10.1) — 原生 HTML/CSS/JS |
| 目标版本 | V2.0 (D11) — Vue 3 + Vite + Element Plus |
| 编制日期 | 2026-08-14 |
| 编制人 | 星辰超级智能体 (TeleAgent) |
| 前置文档 | D10.0 V1.0发布报告 / D10.1 缺陷修复报告 / D11.0 架构评审报告 |
| 方案状态 | 待确认，确认后开始编码 |

---

## 目录

1. [迁移目标](#1-迁移目标)
2. [V1.0 已有功能清单（继承不重评）](#2-v10-已有功能清单继承不重评)
3. [技术选型](#3-技术选型)
4. [项目结构](#4-项目结构)
5. [路由设计](#5-路由设计)
6. [页面迁移顺序与功能映射](#6-页面迁移顺序与功能映射)
7. [组件设计](#7-组件设计)
8. [首次使用流程](#8-首次使用流程)
9. [数据库兼容检查](#9-数据库兼容检查)
10. [后端 API 兼容](#10-后端-api-兼容)
11. [移动端优化](#11-移动端优化)
12. [开发阶段与验收标准](#12-开发阶段与验收标准)
13. [V1.0 已知遗留项处理](#13-v10-已知遗留项处理)

---

## 1. 迁移目标

### 1.1 定位

这是一个**个人装修管理工具**，单用户使用，后端 FastAPI + PostgreSQL 已稳定运行。本次迁移只做前端架构升级，不新增业务功能。

### 1.2 核心目标

| 目标 | 说明 |
|------|------|
| 组件化复用 | 消除 222 个函数中的重复 DOM 操作，模态框/面包屑/统计卡片等抽为公共组件 |
| 响应式数据 | 告别 innerHTML 手动拼接，数据驱动渲染 |
| 前端路由 | 统一页面跳转，彻底消除 URL 参数拼接错误（D10.1 P0 根因） |
| 视觉提升 | Element Plus 组件库替代手写 CSS，ECharts 增强驾驶舱可视化 |
| 开发体验 | Vite 热更新，SCSS 变量管理 |

### 1.3 明确不做的事

- 不新增业务功能
- 不修改后端代码（66 个 API 端点完全冻结）
- 不修改数据库（零表/字段/扩展变更）
- 不引入企业级设计模式（composables/ 目录、路由守卫、Nginx 配置等）
- 不重构已有 UI 交互逻辑（V1.0 已验证的交互保持不变）

---

## 2. V1.0 已有功能清单（继承不重评）

D10.0 完成体验优化并通过 76/76 验收，D10.1 修复 11 个缺陷并通过 19/19 验收。以下功能在 Vue 版中**必须 100% 覆盖，不需重新评审**。

### 2.1 页面清单

| # | 页面 | 旧文件 | 核心功能 | 行数 |
|---|------|--------|----------|------|
| 1 | 首页 | home.js + index.html | 项目列表、仪表盘摘要、6个档案入口、首次使用引导 | 860 |
| 2 | 创建项目 | project.js + project.html | 房屋信息表单、装修类型、预算 | 217 |
| 3 | 项目详情 | project_detail.js + project_detail.html | 20+ 卡片动态渲染、阶段导航、驾驶舱统计、事件趋势图 | 1436 |
| 4 | 装修计划 | plan.js + plan.html | 阶段任务列表、任务状态流转（4状态）、模态框输入 | 617 |
| 5 | 费用管理 | expense.js + expense.html | 费用CRUD、分类汇总、关联事件/材料 | 567 |
| 6 | 图片档案 | gallery.js + gallery.html | 图片上传、分类浏览、缩略图 | 502 |
| 7 | 问题管理 | issue.js + issue.html | 问题列表、状态流转（4状态）、日志记录、双输入框模态 | 479 |
| 8 | 事件记录 | event.js + event.html | 事件时间线、类型筛选、CRUD | 437 |
| 9 | 材料档案 | material.js + material.html | 材料清单、采购状态、价格追踪 | 642 |
| 10 | 验收检查 | checklist.js + checklist.html | 验收清单、多轮检查、结果标记 | 339 |
| 11 | 装修档案 | archive.js + archive.html | 阶段/任务/时间线只读展示 | 277 |
| 12 | 装修总结 | archive_report.js + archive_report.html | 报告生成、数据汇总展示 | 293 |
| 13 | 关于 | about.html | 系统信息、功能列表、开发历程 | — |
| | **合计** | 13 JS + 14 HTML + 1 CSS | | **6,776** |

### 2.2 D10.0 已完成体验优化（必须继承）

| 优化项 | V1.0 实现 | Vue 迁移对应 |
|--------|-----------|-------------|
| 首次使用引导 | renderEmptyState() → 欢迎页 + 3步指引 + 创建按钮 | EmptyState.vue 的 onboarding 模式 |
| 空状态统一 | empty-state-enhanced 格式（图标+标题+说明+操作按钮） | EmptyState.vue 标准模式 |
| 错误状态增强 | renderErrorState() → 图标+标题+说明+重试按钮 | EmptyState.vue error 模式 |
| safeNumber 防NaN | safeNumber() 函数 | utils/format.js 中保留 |
| formatMoney 防NaN | formatMoney() 替代 toFixed() | utils/format.js 中保留 |
| 移动端375px断点 | @media (max-width: 375px) 完整覆盖 | SCSS 响应式 mixin |
| 后端并行优化 | asyncio.gather 并行调用 | 后端已完成，前端照常调用 |

### 2.3 D10.1 已修复缺陷（迁移时不可复现）

| 等级 | 问题 | 迁移注意 |
|------|------|----------|
| P0 | 阶段导航 URL 参数错误 (`id`→`project_id`, `stage`→`stage_id`) | Vue Router 路径参数天然解决 |
| P1 | 当前阶段卡片显示 template_id → 改为完成进度 | 迁移时直接显示 progress |
| P2 | issue.js URL 参数兼容 (`project_id \|\| id`) | Vue Router 统一为 `:project_id` 路径参数 |
| P2 | 首页缺少问题管理入口（5→6列） | 迁移时直接6列 |
| P2 | 版本号 v9.2 → v1.0 | 迁移时设为 v2.0 |
| P2 | 7处 prompt() 替换为 showInputDialog | Element Plus el-dialog / ElMessageBox 替代 |
| P2 | 面包屑在容器外 | 迁移时面包屑组件放在布局内 |
| P3 | CSS 重复媒体查询 | SCSS 结构天然避免 |
| P3 | "新建项目"→"创建项目" | 迁移时直接用"创建项目" |

---

## 3. 技术选型

| 维度 | 选型 | 理由 |
|------|------|------|
| 框架 | Vue 3 (Composition API) | 与已有项目（天稽中枢、OmniHub）技术栈统一 |
| 构建工具 | Vite 5 | 极速热更新，Vue 官方推荐 |
| UI 组件库 | Element Plus | 与现有项目一致，组件丰富 |
| 图表 | ECharts 5 | 驾驶舱可视化（事件趋势、费用分布） |
| 路由 | Vue Router 4 | SPA 路由标准方案 |
| 状态管理 | Pinia | Vue 3 官方推荐，管理当前项目状态 |
| HTTP 请求 | Axios | 拦截器统一加 X-API-Key，统一错误处理 |
| CSS 预处理 | SCSS | 变量、嵌套、响应式 mixin |
| 代码规范 | ESLint + Prettier | 统一代码风格 |

---

## 4. 项目结构

```
frontend-vue/
├── index.html                      # Vite 入口
├── package.json
├── vite.config.js                  # 代理 /api → localhost:3500
├── .env.development                # VITE_API_BASE=http://localhost:3500
├── .env.production                 # VITE_API_BASE=
├── src/
│   ├── main.js                     # 应用入口
│   ├── App.vue                     # 根组件
│   ├── router/
│   │   └── index.js                # 路由定义
│   ├── stores/
│   │   ├── auth.js                 # API Key 认证状态
│   │   └── project.js              # 当前项目状态（跨页面共享）
│   ├── api/                        # API 调用层
│   │   ├── request.js              # Axios 实例 + 拦截器
│   │   ├── project.js
│   │   ├── stage.js
│   │   ├── task.js
│   │   ├── issue.js
│   │   ├── expense.js
│   │   ├── event.js
│   │   ├── material.js
│   │   ├── image.js
│   │   ├── checklist.js
│   │   └── dashboard.js
│   ├── layouts/
│   │   └── DefaultLayout.vue       # 主布局（顶栏 + 侧边栏 + 内容区）
│   ├── components/                  # 公共组件
│   │   ├── AppSidebar.vue          # 侧边栏导航
│   │   ├── AppBreadcrumb.vue       # 面包屑
│   │   ├── StatCard.vue            # 统计卡片
│   │   ├── StatusBadge.vue         # 状态标签
│   │   ├── EmptyState.vue          # 空状态（onboarding/empty/error 三模式）
│   │   ├── InputDialog.vue         # 通用输入对话框（替代 showInputDialog）
│   │   └── StageTimeline.vue       # 阶段时间线/路线导航
│   ├── views/                      # 页面视图
│   │   ├── HomeView.vue
│   │   ├── project/
│   │   │   ├── CreateView.vue
│   │   │   └── DetailView.vue
│   │   ├── PlanView.vue
│   │   ├── ExpenseView.vue
│   │   ├── GalleryView.vue
│   │   ├── IssueView.vue
│   │   ├── EventView.vue
│   │   ├── MaterialView.vue
│   │   ├── ChecklistView.vue
│   │   ├── archive/
│   │   │   ├── IndexView.vue
│   │   │   └── ReportView.vue
│   │   └── AboutView.vue
│   ├── styles/
│   │   ├── variables.scss          # SCSS 变量（颜色、间距、断点）
│   │   └── global.scss             # 全局样式
│   └── utils/
│       ├── format.js               # formatMoney, safeNumber, formatDate 等
│       └── constants.js            # 状态映射、分类配置
└── public/
    └── favicon.ico
```

### 4.1 与 D11.0 报告目录结构差异

| D11.0 报告设计 | V2.0 方案 | 理由 |
|---------------|-----------|------|
| `composables/` 目录（useApi.js、useProject.js） | **删除** | 个人工具不需要组合式函数抽象层，API 调用直接在组件中使用 |
| `stores/theme.js` 主题store | **删除** | 不需要暗色模式，用户明确不喜欢暗色主题 |
| `layouts/BlankLayout.vue` 空白布局 | **删除** | 认证仅 X-API-Key，不需要独立登录页布局 |
| `components/AppVersionBadge.vue` | **合并到** AppSidebar | 版本号直接显示在侧边栏底部，无需独立组件 |
| `components/ConfirmDialog.vue` | **删除** | 用 Element Plus ElMessageBox.confirm 替代 |
| 路由守卫（beforeEach 检查认证） | **删除** | 单用户个人工具，X-API-Key 在 Axios 拦截器中统一处理即可 |
| Nginx 配置示例 | **删除** | 个人工具用 Vite 代理 + Docker 即可 |

---

## 5. 路由设计

```javascript
// router/index.js
const routes = [
  { path: '/', redirect: '/home' },
  { path: '/home', name: 'Home', component: () => import('@/views/HomeView.vue'), meta: { title: '首页' } },
  { path: '/project/create', name: 'ProjectCreate', component: () => import('@/views/project/CreateView.vue'), meta: { title: '创建项目' } },
  { path: '/project/:id', name: 'ProjectDetail', component: () => import('@/views/project/DetailView.vue'), meta: { title: '项目详情' } },
  { path: '/plan', name: 'Plan', component: () => import('@/views/PlanView.vue'), meta: { title: '装修计划' } },
  { path: '/expense', name: 'Expense', component: () => import('@/views/ExpenseView.vue'), meta: { title: '费用管理' } },
  { path: '/gallery', name: 'Gallery', component: () => import('@/views/GalleryView.vue'), meta: { title: '图片档案' } },
  { path: '/issue', name: 'Issue', component: () => import('@/views/IssueView.vue'), meta: { title: '问题管理' } },
  { path: '/event', name: 'Event', component: () => import('@/views/EventView.vue'), meta: { title: '事件记录' } },
  { path: '/material', name: 'Material', component: () => import('@/views/MaterialView.vue'), meta: { title: '材料档案' } },
  { path: '/checklist', name: 'Checklist', component: () => import('@/views/ChecklistView.vue'), meta: { title: '验收检查' } },
  { path: '/archive', name: 'Archive', component: () => import('@/views/archive/IndexView.vue'), meta: { title: '装修档案' } },
  { path: '/archive/report', name: 'ArchiveReport', component: () => import('@/views/archive/ReportView.vue'), meta: { title: '装修总结' } },
  { path: '/about', name: 'About', component: () => import('@/views/AboutView.vue'), meta: { title: '关于' } },
]
```

### 5.1 URL 参数迁移对照

V1.0 多个页面用 `?id=xxx` 传项目ID，部分页面用 `?project_id=xxx`，D10.1 还加了 `|| getQueryParam('id')` 兼容。Vue Router 统一为路径参数或 query 参数：

| 旧 URL | 新路由 | 参数说明 |
|--------|--------|----------|
| `/pages/index.html` | `/home` | 无参数 |
| `/pages/project.html` | `/project/create` | 无参数 |
| `/pages/project_detail.html?id=xxx` | `/project/:id` | 路径参数，天然消除参数名混乱 |
| `/pages/plan.html?stage_id=xxx&project_id=yyy` | `/plan?stage_id=xxx&project_id=yyy` | Query 参数不变 |
| `/pages/expense.html?id=xxx` | `/expense?project_id=xxx` | 统一为 project_id |
| `/pages/gallery.html?id=xxx` | `/gallery?project_id=xxx` | 统一为 project_id |
| `/pages/issue.html?id=xxx` | `/issue?project_id=xxx` | 统一为 project_id（消除 `id \|\| project_id` 兼容代码） |
| `/pages/event.html?id=xxx` | `/event?project_id=xxx` | 统一为 project_id |
| `/pages/material.html?id=xxx` | `/material?project_id=xxx` | 统一为 project_id |
| `/pages/checklist.html?task_id=xxx&project_id=yyy&stage_id=zzz` | `/checklist?task_id=xxx&project_id=yyy&stage_id=zzz` | 不变 |
| `/pages/archive.html?id=xxx` | `/archive?project_id=xxx` | 统一为 project_id |
| `/pages/archive_report.html?id=xxx` | `/archive/report?project_id=xxx` | 统一为 project_id |

> **关键收益**：D10.1 P0 问题（阶段导航 URL 参数名错误）和 P2 问题（issue.js 需要双参数兼容）在 Vue Router 方案下天然消失，不再可能发生。

---

## 6. 页面迁移顺序与功能映射

### 6.1 迁移批次

| 批次 | 阶段 | 页面 | 理由 |
|------|------|------|------|
| P0 | D11.1 | 脚手架 + 布局 + 路由 + API层 | 所有页面的基础设施 |
| P0 | D11.2 | 首页 + 创建项目 | 最常用的入口页面，验证框架可用性 |
| P1 | D11.3 | 项目详情 | 最复杂页面（1436行/20+卡片），拆分子组件 |
| P1 | D11.4 | 装修计划 + 问题管理 | 有状态流转逻辑，验证交互迁移 |
| P2 | D11.5 | 费用 + 图片 + 事件 + 材料 | CRUD 页面，模式相似可批量迁移 |
| P2 | D11.6 | 验收 + 档案 + 总结 + 关于 | 只读或低复杂度页面，快速收尾 |
| 收尾 | D11.7 | 全量回归 + 构建部署 | 最终验收 |

### 6.2 旧 JS → Vue 组件功能映射

#### 首页 (home.js 860行 → HomeView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderEmptyState() | 首次使用引导（欢迎页+3步+创建按钮） | `<EmptyState mode="onboarding">` |
| renderErrorState() | 错误状态（图标+说明+重试） | `<EmptyState mode="error">` |
| renderDashboard() | 仪表盘摘要（4统计卡片） | `v-for` StatCard + ECharts mini图 |
| renderProjectList() | 项目卡片列表 | `v-for` + el-card |
| renderArchiveEntrance() | 6个档案入口网格 | `v-for` + el-row/el-col |
| loadHomeData() | 串行API → 改并行 | Promise.all |
| initHomePage() | 页面初始化 | onMounted |

#### 创建项目 (project.js 217行 → CreateView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| initForm() | 表单初始化 | reactive 表单对象 |
| handleSubmit() | 表单提交 | el-form + validate + API |
| 房屋信息/装修类型/预算字段 | 手写input | el-form-item + el-input/el-select/el-input-number |

#### 项目详情 (project_detail.js 1436行 → DetailView.vue + 子组件)

| 旧函数 | 功能 | Vue 子组件 |
|--------|------|-----------|
| renderProjectHeader() | 项目基本信息 | ProjectHeader.vue |
| renderDashboardStats() | 6个统计卡片 | DashboardStats.vue (StatCard ×6) |
| renderEventTrendChart() | 事件趋势柱状图 | EventTrendChart.vue (ECharts) |
| renderCurrentStage() | 当前阶段卡片（显示进度，非template_id） | CurrentStageCard.vue |
| renderStageList() | 阶段列表（可展开） | StageListCard.vue |
| renderStageNavigation() | 阶段路线导航条 | StageNavigationBar.vue |
| renderAlertCard() | 风险提醒 | AlertCard.vue |
| loadProjectDetail() | 8个API调用 | onMounted + Promise.all |

#### 装修计划 (plan.js 617行 → PlanView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderTaskList() | 任务列表 | el-table 或 v-for |
| handlePause() | 暂停任务 → InputDialog | `<InputDialog>` 或 ElMessageBox.prompt |
| handleSubmit() | 提交验收 → InputDialog | 同上 |
| handleResubmit() | 整改重新提交 → InputDialog | 同上 |
| updateTaskStatus() | 任务状态流转 | API 调用 + 响应式更新 |
| renderEmptyState() | 空状态 | `<EmptyState>` |

#### 问题管理 (issue.js 479行 → IssueView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderIssueList() | 问题列表 | el-table |
| handleAssign() | 指派整改（双输入框） | `<InputDialog :dual="true">` |
| handleSubmitReview() | 提交复核 | `<InputDialog>` |
| handleReject() | 驳回整改 | `<InputDialog>` |
| renderTimeline() | 状态变更日志 | el-timeline |
| getQueryParam('project_id') | URL参数(原需双兼容) | route.query.project_id |

#### 费用管理 (expense.js 567行 → ExpenseView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderExpenseList() | 费用列表 | el-table + 分类筛选 |
| renderCategorySummary() | 分类汇总 | ECharts 饼图 |
| handleAdd/Edit/Delete() | CRUD | el-dialog 表单 |
| formatMoney() | 金额格式化 | utils/format.js |

#### 图片档案 (gallery.js 502行 → GalleryView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderGallery() | 图片网格 | el-row + 缩略图 |
| handleUpload() | 图片上传 | el-upload |
| handleDelete() | 删除图片 | ElMessageBox.confirm |
| handlePreview() | 查看大图 | el-image-viewer |

#### 事件记录 (event.js 437行 → EventView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderTimeline() | 事件时间线 | el-timeline |
| handleAdd/Edit/Delete() | CRUD | el-dialog 表单 |
| filterByType() | 类型筛选 | el-select |

#### 材料档案 (material.js 642行 → MaterialView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderMaterialList() | 材料列表 | el-table |
| handleAdd/Edit/Delete() | CRUD | el-dialog 表单 |
| updateProcurementStatus() | 采购状态变更 | el-tag + 下拉切换 |

#### 验收检查 (checklist.js 339行 → ChecklistView.vue)

| 旧函数 | 功能 | Vue 实现方式 |
|--------|------|-------------|
| renderChecklist() | 验收清单 | el-table + 多轮检查 |
| submitResult() | 结果标记 | el-button + API |
| loadChecklist() | 加载验收数据 | onMounted |

#### 装修档案 (archive.js 277行 → archive/IndexView.vue)

只读展示，渲染阶段/任务/时间线。el-collapse + el-timeline。

#### 装修总结 (archive_report.js 293行 → archive/ReportView.vue)

报告生成与展示。el-descriptions + el-card 汇总数据。

#### 关于 (about.html → AboutView.vue)

系统信息展示。el-card + el-descriptions。

---

## 7. 组件设计

### 7.1 公共组件清单

| 组件 | 用途 | Props | 对应 V1.0 |
|------|------|-------|-----------|
| AppSidebar | 侧边栏导航 | 无（路由驱动） | 14个HTML的nav元素 |
| AppBreadcrumb | 面包屑 | items: Array | 各页面包包屑div |
| StatCard | 统计卡片 | label, value, color, subtext, clickable | home.js renderDashboard |
| StatusBadge | 状态标签 | status, type | 各页面手写badge |
| EmptyState | 空状态 | mode(onboarding/empty/error), icon, title, desc, actionText, actionIcon | renderEmptyState + renderErrorState |
| InputDialog | 通用输入对话框 | title, label, placeholder, label2, placeholder2, visible | api.js showInputDialog() |
| StageTimeline | 阶段时间线 | stages, currentStageId | project_detail.js renderStageNavigation |

### 7.2 关键组件设计

#### EmptyState.vue — 三模式空状态

```vue
<template>
  <div class="empty-state" :class="mode">
    <div class="empty-icon">{{ icon }}</div>
    <h3 class="empty-title">{{ title }}</h3>
    <p class="empty-desc">{{ description }}</p>
    <el-button v-if="actionText" type="primary" @click="$emit('action')">
      {{ actionText }}
    </el-button>
  </div>
</template>
```

三种模式覆盖 V1.0 所有空状态场景：
- **onboarding**：首次使用欢迎页（D10.0 renderEmptyState）
- **empty**：暂无数据（D10.0 empty-state-enhanced）
- **error**：加载异常（D10.0 renderErrorState）

#### InputDialog.vue — 替代 showInputDialog

```vue
<template>
  <el-dialog v-model="visible" :title="title" width="480px">
    <el-form>
      <el-form-item :label="label">
        <el-input v-model="value1" type="textarea" :placeholder="placeholder" :rows="3" />
      </el-form-item>
      <el-form-item v-if="label2" :label="label2">
        <el-input v-model="value2" :placeholder="placeholder2" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" @click="onConfirm" :disabled="!value1">确认</el-button>
    </template>
  </el-dialog>
</template>
```

单输入框模式：`label2` 为空
双输入框模式：`label2` 有值（用于问题管理的指派整改：整改计划 + 负责人）

#### StatCard.vue — 统计卡片

```vue
<template>
  <el-card shadow="hover" :class="{ clickable }" @click="clickable && $emit('click')">
    <div class="stat-label">{{ label }}</div>
    <div class="stat-value" :style="{ color }">{{ value }}</div>
    <div v-if="subtext" class="stat-subtext">{{ subtext }}</div>
  </el-card>
</template>
```

### 7.3 项目详情子组件拆分

project_detail.js 是最大文件（1436行/25函数/8个API），拆分为：

```
project/DetailView.vue          # 容器组件，管理数据加载和分发
├── ProjectHeader.vue           # 项目基本信息卡片
├── DashboardStats.vue          # 驾驶舱统计（6个StatCard）
├── EventTrendChart.vue         # 事件趋势 mini 图表（ECharts）
├── CurrentStageCard.vue        # 当前阶段卡片（显示完成进度%）
├── StageListCard.vue           # 阶段列表（可展开/折叠）
├── StageNavigationBar.vue      # 阶段路线导航条（点击跳转装修计划）
└── AlertCard.vue               # 风险提醒卡片
```

---

## 8. 首次使用流程

### 8.1 V1.0 已有实现（D10.0）

home.js 中 `renderEmptyState()` 已实现引导式欢迎页面：
- 大号图标 + "欢迎使用装修数字管家"
- 3步操作引导（创建项目 → 设置阶段 → 记录过程）
- "创建装修项目"主按钮

### 8.2 Vue 版迁移方案

HomeView.vue 中根据项目列表是否为空，切换两种状态：

```vue
<template>
  <!-- 有项目：显示仪表盘 + 项目列表 -->
  <div v-if="projects.length > 0">
    <DashboardStats :data="dashboardData" />
    <ProjectList :projects="projects" />
    <ArchiveEntrance :project-id="currentProjectId" />
  </div>

  <!-- 无项目：首次使用引导（继承D10.0设计） -->
  <EmptyState
    v-else
    mode="onboarding"
    icon="🏠"
    title="欢迎使用装修数字管家"
    description="从头到尾管理你的装修全流程"
    action-text="创建装修项目"
    @action="router.push('/project/create')"
  />
</template>
```

**不重复造轮子**：首次使用引导的文案、步骤、按钮行为与 V1.0 保持一致，只是从 innerHTML 拼接改为 Vue 组件渲染。

---

## 9. 数据库兼容检查

### 9.1 验证结论（已执行 PG 查询脚本确认）

| 检查项 | 结果 | 说明 |
|--------|------|------|
| PostgreSQL 版本 | 15.2 | 满足所有 SQL 语法需求 |
| Schema | hi_zigong | 18张装修管家表，542行数据 |
| 扩展 | 仅 plpgsql | 无 pgcrypto，但 gen_random_uuid() 为 PG13+ 内核内置，不需要扩展 |
| CREATE EXTENSION 权限 | 无 | **本次迁移不需要任何扩展** |
| asyncpg 驱动 | 0.29.0 | 纯异步驱动，后端已稳定 |
| 表结构变更 | **零变更** | 前端迁移不涉及数据库 |

### 9.2 结论

**数据库完全兼容，无需任何变更。** 前端从原生JS迁移到Vue，所有数据交互通过现有66个API端点完成，不直接接触数据库。

---

## 10. 后端 API 兼容

### 10.1 后端冻结声明

后端 Python 代码**不做任何修改**。66 个 API 端点保持现状，前端做适配。

### 10.2 API 统一约定

| 约定 | 说明 |
|------|------|
| 返回格式 | `{ code: 0, msg: "...", data: ... }`（code=0 为成功） |
| 认证 | 请求头 `X-API-Key: <你的生产API密钥>` |
| 基础URL | 开发环境 `http://localhost:3500`，生产环境同源 |
| 错误码 | 401 → API Key 失效，其他 → 业务错误 |

### 10.3 Axios 封装

```javascript
// api/request.js
const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '',
  timeout: 30000,
})

// 请求拦截：自动加 X-API-Key
request.interceptors.request.use(config => {
  const auth = useAuthStore()
  if (auth.apiKey) {
    config.headers['X-API-Key'] = auth.apiKey
  }
  return config
})

// 响应拦截：统一解包 { code, msg, data }
request.interceptors.response.use(
  response => {
    const { code, msg, data } = response.data
    if (code === 0) return data
    ElMessage.error(msg || '操作失败')
    return Promise.reject(new Error(msg))
  },
  error => {
    ElMessage.error('网络连接失败，请检查网络')
    return Promise.reject(error)
  }
)
```

### 10.4 API 模块划分

按业务域拆分，与后端路由模块一一对应：

| API 模块 | 对应后端路由 | 主要接口 |
|----------|-------------|----------|
| api/project.js | projects.py | CRUD + 阶段列表 + 仪表盘 |
| api/stage.js | stages.py | 阶段详情 + 当前阶段设置 |
| api/task.js | tasks.py | 任务CRUD + 状态流转 |
| api/issue.js | issues.py | 问题CRUD + 状态流转 + 日志 |
| api/expense.js | expenses.py | 费用CRUD + 分类汇总 |
| api/event.js | events.py | 事件CRUD |
| api/material.js | materials.py | 材料CRUD + 采购状态 |
| api/image.js | images.py | 图片上传/删除/列表 |
| api/checklist.js | checklists.py | 验收清单 + 结果 |
| api/dashboard.js | dashboard.py | 仪表盘统计 + 事件趋势 |

---

## 11. 移动端优化

### 11.1 V1.0 已有基础（D10.0）

CSS 已覆盖 3 个断点：768px、480px、375px。D10.0 新增的 375px 极小屏断点覆盖导航栏紧凑化、统计卡片2列、网格单列、图片画廊单列、空状态适配。

### 11.2 Vue 版迁移方案

| V1.0 实现 | Vue 版实现 |
|-----------|-----------|
| `@media (max-width: 768px/480px/375px)` | SCSS mixin `@include respond-to('mobile')` |
| 导航栏水平滚动 | 侧边栏可折叠（el-menu collapse） |
| 统计卡片2列 | el-row :gutter + :xs="12" |
| 表格横向滚动 | el-table 横向滚动条 |
| 模态框全屏 | el-dialog :fullscreen 对小屏 |

### 11.3 移动端验收要求

- 375px 宽度下无横向滚动
- 所有可操作元素触摸友好（最小44px高度）
- 表格在小屏横向滚动或自动切换为卡片视图
- 弹窗在小屏全屏展示

---

## 12. 开发阶段与验收标准

### D11.1 — 脚手架与基础设施（1天）

**目标**：可运行的空壳项目，布局和路由就绪。

**任务清单**：
- [ ] Vite + Vue 3 项目初始化
- [ ] Element Plus + SCSS 配置
- [ ] DefaultLayout.vue（侧边栏 + 顶栏 + 内容区）
- [ ] AppSidebar.vue（10个导航项 + 版本号）
- [ ] AppBreadcrumb.vue
- [ ] Vue Router 配置（14条路由）
- [ ] Pinia stores（auth.js + project.js）
- [ ] Axios 封装（request.js + 拦截器）
- [ ] Vite 代理配置（/api → localhost:3500）
- [ ] API 模块骨架（10个文件，函数签名定义，返回空数据）
- [ ] utils/format.js（safeNumber、formatMoney、formatDate）
- [ ] utils/constants.js（状态映射、分类配置）

**验收标准**：
- [ ] `npm run dev` 启动成功，浏览器可访问
- [ ] 侧边栏导航10项可见，点击可切换路由
- [ ] 面包屑随路由变化
- [ ] Axios 拦截器自动加 X-API-Key
- [ ] 访问任意路由不报错（空页面即可）
- [ ] `npm run build` 成功

### D11.2 — 首页 + 创建项目（1天）

**目标**：最常用的入口页面可用，验证数据流跑通。

**任务清单**：
- [ ] HomeView.vue
  - [ ] EmptyState.vue（onboarding 模式 — 首次使用引导）
  - [ ] StatCard.vue
  - [ ] 项目卡片列表（有项目时）
  - [ ] 6个档案入口网格
  - [ ] API 并行调用（Promise.all）
- [ ] EmptyState.vue 公共组件（三模式完整实现）
- [ ] StatCard.vue 公共组件
- [ ] project/CreateView.vue
  - [ ] el-form 表单（房屋信息/装修类型/预算）
  - [ ] 表单校验
  - [ ] 创建成功跳转详情

**验收标准**：
- [ ] 无项目时显示引导页（3步指引 + 创建按钮）
- [ ] 有项目时显示仪表盘 + 项目列表 + 6个档案入口
- [ ] 点击"创建装修项目"跳转到创建页
- [ ] 创建表单可正常填写并提交
- [ ] 创建成功后跳转到项目详情页
- [ ] 首页 API 并行调用（非串行）

### D11.3 — 项目详情（1.5天）

**目标**：最复杂页面完成迁移，拆分子组件。

**任务清单**：
- [ ] project/DetailView.vue（容器组件，8个API并行调用）
- [ ] ProjectHeader.vue（项目基本信息）
- [ ] DashboardStats.vue（6个StatCard）
- [ ] EventTrendChart.vue（ECharts 事件趋势柱状图）
- [ ] CurrentStageCard.vue（显示完成进度%，非template_id）
- [ ] StageListCard.vue（阶段列表可展开）
- [ ] StageNavigationBar.vue（阶段路线导航，点击跳转 /plan?stage_id=xxx&project_id=xxx）
- [ ] AlertCard.vue（风险提醒）
- [ ] StageTimeline.vue 公共组件

**验收标准**：
- [ ] 项目基本信息正确展示
- [ ] 6个统计卡片数据正确
- [ ] 事件趋势图正常渲染
- [ ] 当前阶段卡片显示"完成进度: XX%"（不显示 template_id）
- [ ] 阶段路线导航点击跳转到装修计划，URL参数为 `stage_id` + `project_id`
- [ ] 阶段列表可展开/折叠
- [ ] 风险提醒卡片正确显示

### D11.4 — 装修计划 + 问题管理（1天）

**目标**：有状态流转逻辑的页面完成迁移。

**任务清单**：
- [ ] PlanView.vue
  - [ ] 任务列表渲染
  - [ ] 任务状态流转（4状态：未开始/进行中/暂停/已完成）
  - [ ] InputDialog.vue（暂停原因/验收摘要/整改摘要）
  - [ ] 空状态（无匹配/暂无任务）
- [ ] IssueView.vue
  - [ ] 问题列表
  - [ ] 状态流转（4状态：待指派/整改中/待复核/已关闭）
  - [ ] InputDialog.vue 双输入框模式（指派整改：整改计划+负责人）
  - [ ] 状态变更日志时间线
  - [ ] 空状态
- [ ] InputDialog.vue 公共组件（单/双输入框模式）
- [ ] StatusBadge.vue 公共组件

**验收标准**：
- [ ] 装修计划任务列表正确显示
- [ ] 任务状态流转操作正常（暂停/提交验收/整改重提）
- [ ] 所有输入弹窗使用 InputDialog，无原生 prompt()
- [ ] 问题管理列表正确显示
- [ ] 指派整改使用双输入框（整改计划+负责人一次填完）
- [ ] 问题状态变更日志时间线正确展示
- [ ] URL 参数统一为 project_id（不需要 id 兼容）

### D11.5 — 费用 + 图片 + 事件 + 材料（1.5天）

**目标**：CRUD 类型页面批量迁移。

**任务清单**：
- [ ] ExpenseView.vue
  - [ ] 费用列表 + 分类筛选
  - [ ] ECharts 分类汇总饼图
  - [ ] CRUD 弹窗（el-dialog + el-form）
  - [ ] formatMoney 金额格式化
  - [ ] 空状态（"录入费用"操作按钮）
- [ ] GalleryView.vue
  - [ ] 图片网格
  - [ ] el-upload 上传
  - [ ] el-image-viewer 大图查看
  - [ ] 删除确认（ElMessageBox.confirm）
  - [ ] 空状态（"上传照片"操作按钮）
- [ ] EventView.vue
  - [ ] el-timeline 事件时间线
  - [ ] 类型筛选
  - [ ] CRUD 弹窗
  - [ ] 空状态
- [ ] MaterialView.vue
  - [ ] 材料列表
  - [ ] CRUD 弹窗
  - [ ] 采购状态变更
  - [ ] 空状态

**验收标准**：
- [ ] 四个页面 CRUD 操作正常
- [ ] 费用分类汇总饼图正确渲染
- [ ] 图片上传/查看/删除正常
- [ ] 事件时间线正确展示
- [ ] 材料采购状态可变更
- [ ] 金额显示使用 formatMoney（无 NaN 风险）
- [ ] 所有空状态使用 EmptyState 组件
- [ ] 所有删除操作有确认弹窗
- [ ] 无原生 prompt()/confirm()

### D11.6 — 验收 + 档案 + 总结 + 关于（0.5天）

**目标**：低复杂度页面快速收尾。

**任务清单**：
- [ ] ChecklistView.vue（验收清单 + 结果标记）
- [ ] archive/IndexView.vue（只读展示，el-collapse + el-timeline）
- [ ] archive/ReportView.vue（装修总结报告，el-descriptions + el-card）
- [ ] AboutView.vue（系统信息，版本 v2.0，开发历程）

**验收标准**：
- [ ] 验收清单可查看、结果可标记
- [ ] 装修档案只读展示正确
- [ ] 装修总结报告数据正确
- [ ] 关于页面显示 v2.0 版本号

### D11.7 — 全量回归 + 构建部署（1天）

**目标**：全量功能验证，构建产物可部署。

**任务清单**：
- [ ] 14个页面逐页面功能对比 V1.0
- [ ] 移动端 375px 适配检查
- [ ] 控制台无错误
- [ ] `npm run build` 成功
- [ ] 构建产物部署到 backend/static/（替换旧前端）
- [ ] Docker 重新构建
- [ ] 旧 frontend/ 重命名为 frontend-legacy/（不删除，可回退）
- [ ] Git Tag v2.0

**验收标准**：
- [ ] 所有 13 个页面功能与 V1.0 一致或更优
- [ ] 首页加载时间 < 1.5 秒
- [ ] 移动端 375px 无横向滚动
- [ ] 无控制台错误
- [ ] 构建产物部署后后端正常服务
- [ ] Git Tag v2.0 可回退到 v1.0

### 总工期预估

| 阶段 | 工期 |
|------|------|
| D11.1 脚手架 | 1天 |
| D11.2 首页+创建 | 1天 |
| D11.3 项目详情 | 1.5天 |
| D11.4 计划+问题 | 1天 |
| D11.5 费用+图片+事件+材料 | 1.5天 |
| D11.6 验收+档案+总结+关于 | 0.5天 |
| D11.7 回归+构建 | 1天 |
| **合计** | **7.5天** |

---

## 13. V1.0 已知遗留项处理

| V1.0 遗留项 | 处理方式 |
|------------|----------|
| 图片上传/删除的文件-DB 一致性 (P1) | Vue 版使用 el-upload，上传成功/失败状态更可控；但仍属后端逻辑范畴，本次不修 |
| event_service 每行3子查询 (P3) | 后端优化，不在本次范围 |
| auth.py 未复用 error() 函数 (P3) | 后端代码，本次冻结不修改 |
| dashboard 响应约3.5s (P3) | 后端已用 asyncio.gather 优化，前端 Promise.all 再次并行，预计本地部署 <1s |
| project_detail.js 动态DOM跳动 | Vue 响应式渲染天然消除此问题 |
| 关于页内容偏简 | Vue 版 AboutView 增加版本更新日志、Vue 迁移说明 |

---

## 附录：D11.0 报告过度设计项删除清单

| D11.0 报告内容 | V2.0 处理 | 理由 |
|---------------|-----------|------|
| composables/ 目录（useApi.js、useProject.js） | 删除 | 个人工具不需要组合式函数抽象层 |
| 路由守卫（beforeEach 认证检查） | 删除 | 单用户工具，X-API-Key 在 Axios 拦截器统一处理 |
| stores/theme.js 主题store + 暗色模式 | 删除 | 用户明确不喜欢暗色主题 |
| layouts/BlankLayout.vue + LoginView.vue | 删除 | 不需要独立登录页 |
| components/AppVersionBadge.vue | 合并到 AppSidebar | 独立组件多余 |
| components/ConfirmDialog.vue | 用 ElMessageBox 替代 | Element Plus 内置功能足够 |
| Nginx 配置示例 | 删除 | 个人工具不需要 Nginx 方案 |
| 风险矩阵（8项） | 删除 | 个人工具项目过度 |
| 43项验收标准 | 精简为每阶段3-5项核心验收 | 聚焦关键功能验证 |
| 12章节1891行评审报告 | 精简为本方案 | 实施方案不需要1891行评审，聚焦可执行内容 |

---

> 本方案为 D11 Vue3 前端迁移的实施指导文档。确认后开始 D11.1 编码。

> AI生成

> AI生成