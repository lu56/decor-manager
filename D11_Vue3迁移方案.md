---
AIGC:
  ContentProducer: '001191110102MAD55U9H0F10002'
  ContentPropagator: '001191110102MAD55U9H0F10002'
  Label: '1'
  ProduceID: '7ac8aa48-8ce0-4e4b-b617-7a5f10a75aae'
  PropagateID: '7ac8aa48-8ce0-4e4b-b617-7a5f10a75aae'
  ReservedCode1: '383556a9-caf5-4e54-9257-222da7a02057'
  ReservedCode2: '383556a9-caf5-4e54-9257-222da7a02057'
---

# D11 前端迁移 Vue 3 方案文档

**项目：** 新房装修数字管家
**当前版本：** V1.0 (D10.1) — 纯原生 HTML/CSS/JS
**目标版本：** V2.0 (D11) — Vue 3 + Vite + Element Plus + ECharts
**编写日期：** 2026年8月13日

---

## 一、迁移背景与目标

### 1.1 当前痛点

| 问题 | 说明 |
|------|------|
| 无框架支撑 | 7,012 行原生 JS，靠 `innerHTML` 拼接 HTML 字符串，可维护性差 |
| 无组件复用 | 模态框、面包屑、统计卡片等在各页面重复手写 |
| 无响应式数据 | 数据变更需手动操作 DOM，容易遗漏 |
| 无前端路由 | 多页跳转刷新整页，体验割裂 |
| 科技感不足 | 纯手写 CSS，缺乏数据可视化、动画过渡 |
| 无热更新 | 改一行代码需手动刷新浏览器 |

### 1.2 迁移目标

- 与已有项目（天稽中枢、OmniHub）技术栈统一
- 引入 Element Plus 组件库，提升视觉品质
- 引入 ECharts 数据可视化，增强驾驶舱大屏效果
- SPA 单页应用，页面切换无刷新
- Pinia 状态管理，数据响应式更新
- Vite 热更新开发体验

### 1.3 迁移原则

- **后端 API 不动**：FastAPI 后端保持现状，仅前端重构
- **分页迁移**：按页面优先级逐步迁移，每完成一个页面即可验证
- **旧前端保留**：迁移期间 `frontend/` (旧) 与 `frontend-vue/` (新) 并存
- **可回退**：每个阶段打 Git Tag，出问题随时回退

---

## 二、技术选型

| 维度 | 选型 | 理由 |
|------|------|------|
| 框架 | Vue 3 (Composition API) | 与现有项目一致 |
| 构建工具 | Vite 5 | 极速热更新，Vue 官方推荐 |
| UI 组件库 | Element Plus | 与现有项目一致，组件丰富 |
| 图表 | ECharts 5 | 驾驶舱大屏可视化 |
| 路由 | Vue Router 4 | SPA 路由标准方案 |
| 状态管理 | Pinia | Vue 3 官方推荐 |
| HTTP 请求 | Axios | 拦截器、错误统一处理 |
| CSS 预处理 | SCSS | 变量、嵌套、主题定制 |
| 代码规范 | ESLint + Prettier | 统一代码风格 |

---

## 三、项目结构设计

```
frontend-vue/
├── index.html                      # Vite 入口 HTML
├── package.json
├── vite.config.js                  # Vite 配置（代理 /api → localhost:3500）
├── .env.development                # VITE_API_BASE=http://localhost:3500
├── .env.production                 # VITE_API_BASE=
├── src/
│   ├── main.js                     # 应用入口
│   ├── App.vue                     # 根组件
│   ├── router/
│   │   └── index.js                # 路由定义
│   ├── stores/                     # Pinia 状态管理
│   │   ├── auth.js                 # 认证状态（API Key）
│   │   ├── project.js              # 当前项目状态
│   │   └── theme.js                # 主题设置
│   ├── api/                        # API 调用层
│   │   ├── request.js              # Axios 实例 + 拦截器
│   │   ├── project.js              # 项目相关 API
│   │   ├── stage.js                # 阶段相关 API
│   │   ├── task.js                 # 任务相关 API
│   │   ├── issue.js                # 问题相关 API
│   │   ├── expense.js              # 费用相关 API
│   │   ├── event.js                # 事件相关 API
│   │   ├── material.js             # 材料相关 API
│   │   ├── image.js                # 图片相关 API
│   │   ├── checklist.js            # 验收相关 API
│   │   └── dashboard.js            # 驾驶舱相关 API
│   ├── layouts/
│   │   ├── DefaultLayout.vue       # 主布局（侧边栏 + 顶栏 + 内容区）
│   │   └── BlankLayout.vue         # 空白布局（登录页）
│   ├── components/                  # 公共组件
│   │   ├── AppSidebar.vue          # 侧边栏导航
│   │   ├── AppBreadcrumb.vue       # 面包屑
│   │   ├── AppVersionBadge.vue     # 版本号徽章
│   │   ├── StatCard.vue            # 统计卡片
│   │   ├── StatusBadge.vue         # 状态标签
│   │   ├── EmptyState.vue          # 空状态
│   │   ├── InputDialog.vue         # 通用输入对话框（替代 prompt）
│   │   ├── ConfirmDialog.vue       # 通用确认对话框
│   │   └── StageTimeline.vue       # 阶段时间线
│   ├── views/                      # 页面视图
│   │   ├── home/
│   │   │   └── IndexView.vue       # 首页
│   │   ├── project/
│   │   │   ├── CreateView.vue      # 创建项目
│   │   │   └── DetailView.vue      # 项目详情
│   │   ├── plan/
│   │   │   └── IndexView.vue       # 装修计划
│   │   ├── expense/
│   │   │   └── IndexView.vue       # 费用管理
│   │   ├── gallery/
│   │   │   └── IndexView.vue       # 图片档案
│   │   ├── issue/
│   │   │   └── IndexView.vue       # 问题管理
│   │   ├── event/
│   │   │   └── IndexView.vue       # 事件记录
│   │   ├── material/
│   │   │   └── IndexView.vue       # 材料档案
│   │   ├── checklist/
│   │   │   └── IndexView.vue       # 验收检查
│   │   ├── archive/
│   │   │   ├── IndexView.vue       # 装修档案
│   │   │   └── ReportView.vue      # 装修总结
│   │   └── about/
│   │       └── IndexView.vue       # 关于
│   ├── styles/
│   │   ├── variables.scss          # SCSS 变量（颜色、间距、字号）
│   │   ├── global.scss             # 全局样式
│   │   └── element-override.scss   # Element Plus 主题覆盖
│   └── utils/
│       ├── format.js               # 格式化工具（日期、金额、状态）
│       └── constants.js            # 常量定义（状态映射、分类配置）
└── public/
    └── favicon.ico
```

---

## 四、路由设计

```javascript
// router/index.js
const routes = [
  {
    path: '/login',
    component: BlankLayout,
    children: [{ path: '', name: 'Login', component: () => import('@/views/auth/LoginView.vue') }]
  },
  {
    path: '/',
    component: DefaultLayout,
    redirect: '/home',
    children: [
      { path: 'home', name: 'Home', component: () => import('@/views/home/IndexView.vue'), meta: { title: '首页', icon: 'HomeFilled' } },
      { path: 'project/create', name: 'ProjectCreate', component: () => import('@/views/project/CreateView.vue'), meta: { title: '创建项目' } },
      { path: 'project/:id', name: 'ProjectDetail', component: () => import('@/views/project/DetailView.vue'), meta: { title: '项目详情' } },
      { path: 'plan', name: 'Plan', component: () => import('@/views/plan/IndexView.vue'), meta: { title: '装修计划' } },
      { path: 'expense', name: 'Expense', component: () => import('@/views/expense/IndexView.vue'), meta: { title: '费用管理' } },
      { path: 'gallery', name: 'Gallery', component: () => import('@/views/gallery/IndexView.vue'), meta: { title: '图片档案' } },
      { path: 'issue', name: 'Issue', component: () => import('@/views/issue/IndexView.vue'), meta: { title: '问题管理' } },
      { path: 'event', name: 'Event', component: () => import('@/views/event/IndexView.vue'), meta: { title: '事件记录' } },
      { path: 'material', name: 'Material', component: () => import('@/views/material/IndexView.vue'), meta: { title: '材料档案' } },
      { path: 'checklist', name: 'Checklist', component: () => import('@/views/checklist/IndexView.vue'), meta: { title: '验收检查' } },
      { path: 'archive', name: 'Archive', component: () => import('@/views/archive/IndexView.vue'), meta: { title: '装修档案' } },
      { path: 'archive/report', name: 'ArchiveReport', component: () => import('@/views/archive/ReportView.vue'), meta: { title: '装修总结' } },
      { path: 'about', name: 'About', component: () => import('@/views/about/IndexView.vue'), meta: { title: '关于' } },
    ]
  }
]
```

### URL 参数迁移对照

| 旧 URL | 新路由 | 参数变化 |
|--------|--------|----------|
| `/pages/index.html` | `/home` | 无参数 |
| `/pages/project.html` | `/project/create` | 无参数 |
| `/pages/project_detail.html?id=xxx` | `/project/:id` | 路径参数 |
| `/pages/plan.html?stage_id=xxx&project_id=yyy` | `/plan?stage_id=xxx&project_id=yyy` | Query 参数 |
| `/pages/expense.html?id=xxx` | `/expense?project_id=xxx` | 统一为 project_id |
| `/pages/gallery.html?id=xxx` | `/gallery?project_id=xxx` | 统一为 project_id |
| `/pages/issue.html?id=xxx` | `/issue?project_id=xxx` | 统一为 project_id |
| `/pages/event.html?id=xxx` | `/event?project_id=xxx` | 统一为 project_id |
| `/pages/material.html?id=xxx` | `/material?project_id=xxx` | 统一为 project_id |
| `/pages/checklist.html?task_id=xxx&project_id=yyy&stage_id=zzz` | `/checklist?task_id=xxx&project_id=yyy&stage_id=zzz` | 不变 |
| `/pages/archive.html?id=xxx` | `/archive?project_id=xxx` | 统一为 project_id |
| `/pages/archive_report.html?id=xxx` | `/archive/report?project_id=xxx` | 统一为 project_id |

---

## 五、页面对照与组件拆分

### 5.1 旧 JS → 新 Vue 组件对照表

| 旧文件 | 行数 | 新组件 | 核心改动 |
|--------|------|--------|----------|
| api.js | 397 | api/*.js + utils/* | Axios 实例替代 fetch 封装；showInputDialog → InputDialog.vue |
| home.js | 841 | home/IndexView.vue | 拆分为统计概览 + 路线导航 + 今日行动 + 装修档案入口 + 项目列表 |
| project.js | 214 | project/CreateView.vue | el-form 替代手写表单 |
| project_detail.js | 1,414 | project/DetailView.vue | 最大的页面，拆为 5 个子组件 |
| plan.js | 610 | plan/IndexView.vue | 任务列表 + 状态流转操作 |
| expense.js | 567 | expense/IndexView.vue | 费用列表 + 统计图表 + CRUD 弹窗 |
| gallery.js | 502 | gallery/IndexView.vue | 图片网格 + 上传/详情弹窗 |
| issue.js | 479 | issue/IndexView.vue | 问题列表 + 状态流转 + 时间线 |
| event.js | 437 | event/IndexView.vue | 事件列表 + CRUD 弹窗 |
| material.js | 642 | material/IndexView.vue | 材料列表 + CRUD 弹窗 |
| checklist.js | 339 | checklist/IndexView.vue | 验收清单 + 结果提交 |
| archive.js | 277 | archive/IndexView.vue | 阶段/任务/时间线只读展示 |
| archive_report.js | 293 | archive/ReportView.vue | 装修总结报告 |
| **合计** | **7,012** | **13 个视图 + 9 个公共组件** | |

### 5.2 项目详情页子组件拆分（最复杂页面）

```
project/DetailView.vue
├── ProjectHeader.vue          # 项目基本信息卡片
├── DashboardStats.vue         # 驾驶舱统计（6 个 StatCard）
├── EventTrendChart.vue        # 事件趋势 mini 图表（ECharts）
├── CurrentStageCard.vue       # 当前阶段卡片
├── StageListCard.vue          # 阶段列表（可展开）
├── StageNavigationBar.vue     # 阶段路线条（可点击导航）
└── AlertCard.vue              # 风险提醒卡片
```

### 5.3 公共组件设计

#### StatCard.vue
```vue
<template>
  <el-card shadow="hover" :class="['stat-card', { clickable }]" @click="clickable && $emit('click')">
    <div class="stat-label">{{ label }}</div>
    <div class="stat-value" :style="{ color }">{{ value }}</div>
    <div v-if="subtext" class="stat-subtext">{{ subtext }}</div>
  </el-card>
</template>
```

#### InputDialog.vue（替代 showInputDialog）
```vue
<template>
  <el-dialog v-model="visible" :title="title" width="480px" @close="onClose">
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

---

## 六、视觉提升方案

### 6.1 布局架构

```
┌─────────────────────────────────────────────┐
│  顶栏：Logo + 版本号            搜索  退出   │
├──────────┬──────────────────────────────────┤
│          │                                  │
│  侧边栏  │         内容区（router-view）     │
│  导航     │                                  │
│          │                                  │
│  首页     │                                  │
│  创建项目 │                                  │
│  装修计划 │                                  │
│  费用管理 │                                  │
│  图片档案 │                                  │
│  问题管理 │                                  │
│  事件记录 │                                  │
│  材料档案 │                                  │
│  装修档案 │                                  │
│  关于     │                                  │
│          │                                  │
├──────────┴──────────────────────────────────┤
│  底栏：© 2026 装修管家    v1.0 (d10.1)      │
└─────────────────────────────────────────────┘
```

### 6.2 视觉提升要点

| 区域 | 提升方案 |
|------|----------|
| 侧边栏 | 固定左侧，渐变背景，图标+文字，当前页高亮，折叠模式 |
| 首页驾驶舱 | ECharts 环形图（进度）、柱状图（费用分布）、折线图（事件趋势）、雷达图（健康度） |
| 阶段路线 | 可交互时间线组件，点击跳转，当前阶段脉冲动画 |
| 统计卡片 | 悬浮阴影 + 微动画，数字滚动效果（CountTo） |
| 表格 | Element Plus el-table，斑马纹、固定列、排序、分页 |
| 弹窗 | el-dialog 替代手写 modal-overlay，支持拖拽 |
| 表单 | el-form 校验提示，日期选择器，下拉选择器 |
| 加载状态 | el-skeleton 骨架屏替代"加载中"文字 |
| 消息提示 | ElMessage / ElMessageBox 替代手写 error-bar |
| 响应式 | Element Plus 栅格系统，侧边栏折叠，表格横向滚动 |

### 6.3 色彩方案

```scss
// 主题色
--primary-color: #409eff;      // Element Plus 默认蓝
--success-color: #67c23a;
--warning-color: #e6a23c;
--danger-color: #f56c6c;
--info-color: #909399;

// 背景色
--bg-primary: #f5f7fa;         // 页面背景
--bg-card: #ffffff;            // 卡片背景
--bg-sidebar: #304156;         // 侧边栏深色背景

// 文字色
--text-primary: #303133;
--text-regular: #606266;
--text-secondary: #909399;
--text-placeholder: #c0c4cc;
```

---

## 七、API 调用层迁移

### 7.1 Axios 实例

```javascript
// api/request.js
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import router from '@/router'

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

// 响应拦截：统一错误处理
request.interceptors.response.use(
  response => {
    const { code, msg, data } = response.data
    if (code === 0) return data
    ElMessage.error(msg || '操作失败')
    return Promise.reject(new Error(msg))
  },
  error => {
    if (error.response?.status === 401) {
      const auth = useAuthStore()
      auth.logout()
      router.push('/login')
      return
    }
    ElMessage.error('网络连接失败，请检查网络')
    return Promise.reject(error)
  }
)
```

### 7.2 API 模块示例

```javascript
// api/project.js
import request from './request'

export const projectApi = {
  list: () => request.get('/api/projects'),
  get: (id) => request.get(`/api/projects/${id}`),
  create: (data) => request.post('/api/projects', data),
  update: (id, data) => request.put(`/api/projects/${id}`, data),
  delete: (id) => request.delete(`/api/projects/${id}`),
  getStages: (id) => request.get(`/api/projects/${id}/stages`),
  getDashboard: (id) => request.get(`/api/projects/${id}/dashboard/stats`),
}
```

---

## 八、迁移阶段划分

### D11.1 — 基础框架搭建（1天）
- [ ] Vite + Vue 3 项目初始化
- [ ] Element Plus + SCSS 主题配置
- [ ] 布局组件（DefaultLayout + AppSidebar）
- [ ] 路由配置 + 认证守卫
- [ ] Axios 封装 + Pinia store
- [ ] Vite 代理配置（/api → localhost:3500）

### D11.2 — 首页迁移（1.5天）
- [ ] home/IndexView.vue（统计概览 + 档案入口 + 项目列表）
- [ ] StageTimeline.vue（阶段路线导航）
- [ ] ECharts 费用趋势 mini 图表
- [ ] 首页 API 并行调用优化（Promise.all）

### D11.3 — 项目管理迁移（1天）
- [ ] project/CreateView.vue（创建项目表单）
- [ ] project/DetailView.vue（项目详情，拆分子组件）
- [ ] DashboardStats.vue + StageListCard.vue

### D11.4 — 核心业务页面迁移（2天）
- [ ] plan/IndexView.vue（装修计划 + 任务操作）
- [ ] expense/IndexView.vue（费用管理 + 统计图表）
- [ ] issue/IndexView.vue（问题管理 + 状态流转）
- [ ] gallery/IndexView.vue（图片档案 + 上传）

### D11.5 — 辅助页面迁移（1天）
- [ ] event/IndexView.vue（事件记录）
- [ ] material/IndexView.vue（材料档案）
- [ ] checklist/IndexView.vue（验收检查）
- [ ] archive/IndexView.vue（装修档案）
- [ ] archive/ReportView.vue（装修总结）

### D11.6 — 收尾与部署（1天）
- [ ] 移动端响应式适配
- [ ] 暗色模式预留（主题变量）
- [ | 骨架屏 + 路由过渡动画
- [ ] `npm run build` 产物部署到 backend/static/
- [ ] 旧 frontend/ 归档为 frontend-legacy/
- [ ] 全量回归测试
- [ ] Git Tag v2.0

**预估总工期：7.5 天**

---

## 九、风险与应对

| 风险 | 影响 | 应对 |
|------|------|------|
| 迁移期间旧前端仍需可用 | 中 | 新旧前端并存，后端 static/ 指向旧前端，新前端用 Vite dev server 独立运行 |
| API Key 认证迁移 | 低 | Pinia auth store + 路由守卫，逻辑与旧 checkAuth() 一致 |
| 图片上传组件复杂 | 中 | 使用 el-upload 组件，支持拖拽上传、预览、进度条 |
| ECharts 按需引入 | 低 | 使用 echarts/vue-echarts 包装按需引入核心模块 |
| 构建产物体积 | 低 | Vite 自动 Code Splitting + 路由懒加载 |

---

## 十、验收标准

- [ ] 所有 13 个页面功能与 V1.0 一致或更优
- [ ] 首页加载时间 < 1.5 秒（API 并行调用 + 骨架屏）
- [ ] 移动端 375px 正常展示
- [ ] 无控制台错误
- [ ] `npm run build` 成功，产物部署到 backend/static/
- [ ] Git Tag v2.0 可回退

---

## 附录：旧前端代码统计

| 类别 | 文件数 | 行数 |
|------|--------|------|
| JS | 13 | 7,012 |
| HTML | 14 | 549 |
| CSS | 1 | 1,349 |
| **合计** | **28** | **8,910** |

> AI生成