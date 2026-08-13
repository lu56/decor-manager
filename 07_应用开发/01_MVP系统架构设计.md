---
AIGC:
  ContentProducer: '001191110102MAD55U9H0F10002'
  ContentPropagator: '001191110102MAD55U9H0F10002'
  Label: '1'
  ProduceID: 'eabb5d74-fa47-4661-8df8-7ac371ffd2a9'
  PropagateID: 'eabb5d74-fa47-4661-8df8-7ac371ffd2a9'
  ReservedCode1: '3f0da106-2a18-4ce6-89be-897e985e2a65'
  ReservedCode2: '3f0da106-2a18-4ce6-89be-897e985e2a65'
---

# MVP系统架构设计

> 版本：v1.0 | 创建日期：2026-08-08
> 所属目录：`07_应用开发/`
> 依据：`00_PROJECT_RULES.md` v0.2.2、`06_数据库设计/` v1.0、`09_业务场景验证/02_MVP功能范围确认.md`

---

## 一、技术栈

| 层面 | 选型 | 版本 | 说明 |
|------|------|------|------|
| 后端框架 | FastAPI | 0.110+ | 异步Python Web框架，自动生成OpenAPI文档 |
| 数据库 | PostgreSQL | 15+ | 复用现有zgstat基础设施 |
| 向量扩展 | pgvector | 0.5+ | 知识检索用，MVP阶段不启用但预留 |
| 数据库驱动 | asyncpg | 0.29+ | 异步PostgreSQL驱动，性能优于psycopg2 |
| 前端 | HTML + Vanilla JS | — | 不引入框架，Fetch API调用后端 |
| 部署 | Docker | — | 单容器，部署在PVE |
| 认证 | 固定API Key | — | X-API-Key请求头，中间件校验 |

### 不引入的技术

| 排除项 | 理由 |
|--------|------|
| ORM（SQLAlchemy/Tortoise） | MVP表少逻辑简单，asyncpg原生SQL更直接可控 |
| 前端框架（Vue/React） | 管理界面优先，纯HTML/JS够用 |
| Redis | 单用户无缓存需求 |
| Celery | 无异步任务需求，MVP不含定时推送 |
| Nginx | FastAPI+Uvicorn直接服务，Docker内端口映射 |

---

## 二、目录结构

```
decor-assistant/
│
├── main.py                      # FastAPI应用入口
├── config.py                    # 配置管理（环境变量读取）
├── database.py                  # 数据库连接池管理
│
├── middleware/
│   └── auth.py                  # API Key认证中间件
│
├── routers/                     # API路由层（按业务模块划分）
│   ├── __init__.py
│   ├── projects.py              # 项目管理路由
│   ├── stages.py                # 阶段管理路由
│   ├── tasks.py                 # 任务管理路由
│   ├── checklists.py            # 验收检查路由
│   ├── issues.py                # 问题管理路由
│   ├── templates.py             # 模板数据查询路由
│   └── init.py                  # 初始化路由（模板导入/项目实例化）
│
├── services/                    # 业务逻辑层
│   ├── __init__.py
│   ├── project_service.py       # 项目CRUD + 实例化逻辑
│   ├── stage_service.py         # 阶段状态流转 + 依赖校验
│   ├── task_service.py          # 任务状态机 + 前置条件校验
│   ├── checklist_service.py     # 验收检查 + Round管理
│   ├── issue_service.py         # Issue创建 + 闭环联动
│   ├── template_service.py      # 模板数据查询
│   └── init_service.py          # 模板导入 + 项目实例化核心逻辑
│
├── models/                      # 数据模型（Pydantic Schema）
│   ├── __init__.py
│   ├── project.py               # Project请求/响应模型
│   ├── stage.py                 # Stage Instance请求/响应模型
│   ├── task.py                  # Task Instance请求/响应模型
│   ├── checklist.py             # Checklist Result请求/响应模型
│   ├── issue.py                 # Issue请求/响应模型
│   └── common.py                # 通用响应模型
│
├── static/                      # 前端静态文件
│   ├── css/
│   │   └── main.css             # 全局样式
│   ├── js/
│   │   ├── api.js               # API调用封装（Fetch + API Key）
│   │   ├── home.js              # 首页逻辑
│   │   ├── project.js           # 项目档案页逻辑
│   │   ├── plan.js              # 装修计划页逻辑
│   │   ├── checklist.js         # 验收检查页逻辑
│   │   └── issue.js             # 问题闭环页逻辑
│   └── pages/
│       ├── index.html           # 首页（项目概览）
│       ├── project.html         # 项目档案
│       ├── plan.html            # 装修计划（阶段+任务）
│       ├── checklist.html       # 验收检查
│       └── issue.html           # 问题闭环
│
├── data/                        # 模板初始化数据
│   ├── stages.json              # 13个阶段模板数据
│   ├── tasks.json               # 75个任务模板数据
│   ├── checklists.json          # 62个检查项模板数据
│   └── dependencies.json        # 阶段依赖关系数据
│
├── sql/                         # SQL脚本
│   ├── 01_create_schemas.sql    # 创建Schema + 扩展
│   ├── 02_create_tables.sql     # 建表DDL
│   ├── 03_create_indexes.sql    # 索引DDL
│   └── 04_seed_templates.sql    # 模板数据INSERT（备用，也可用JSON导入）
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example                 # 环境变量模板
```

---

## 三、分层架构

```
┌─────────────────────────────────────────────────────┐
│                    前端（浏览器）                      │
│    纯 HTML/JS + Fetch API，localStorage 存 API Key    │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP JSON
                       ▼
┌─────────────────────────────────────────────────────┐
│                  FastAPI 应用层                       │
│  ┌─────────────────────────────────────────────┐    │
│  │            中间件层（Middleware）              │    │
│  │  · API Key 认证（X-API-Key 头校验）           │    │
│  │  · 请求日志                                  │    │
│  │  · CORS                                      │    │
│  └─────────────────────────────────────────────┘    │
│  ┌─────────────────────────────────────────────┐    │
│  │            路由层（Routers）                  │    │
│  │  · /api/projects      项目管理                │    │
│  │  · /api/stages        阶段管理                │    │
│  │  · /api/tasks         任务管理                │    │
│  │  · /api/checklists    验收检查                │    │
│  │  · /api/issues        问题管理                │    │
│  │  · /api/templates     模板查询                │    │
│  │  · /api/init          初始化操作              │    │
│  │  · /  (StaticFiles)   前端静态文件            │    │
│  └─────────────────────────────────────────────┘    │
│  ┌─────────────────────────────────────────────┐    │
│  │            服务层（Services）                 │    │
│  │  · 业务逻辑（状态机校验、联动规则）            │    │
│  │  · 数据库操作（asyncpg 原生SQL）              │    │
│  │  · 实例化引擎（模板→实例复制+ID映射）         │    │
│  └─────────────────────────────────────────────┘    │
│  ┌─────────────────────────────────────────────┐    │
│  │            模型层（Models / Pydantic）        │    │
│  │  · 请求体验证                                │    │
│  │  · 响应体序列化                              │    │
│  │  · 枚举值校验                                │    │
│  └─────────────────────────────────────────────┘    │
└──────────────────────┬──────────────────────────────┘
                       │ asyncpg
                       ▼
┌─────────────────────────────────────────────────────┐
│                  PostgreSQL 15+                      │
│  ┌─────────────────┬──────────────────┬───────────┐ │
│  │ decor_template  │  decor_project   │ decor_rag │ │
│  │  模板定义层      │   用户实例层      │ 知识检索层 │ │
│  │  (4张表,只读)    │  (10张表,读写)   │ (复用已有) │ │
│  └─────────────────┴──────────────────┴───────────┘ │
└─────────────────────────────────────────────────────┘
```

### 层间职责

| 层 | 职责 | 禁止 |
|----|------|------|
| Router | 路由匹配、请求分发、HTTP状态码返回 | 不直接写SQL |
| Service | 业务逻辑、状态机校验、SQL执行、联动触发 | 不处理HTTP细节 |
| Model | 请求/响应数据验证、序列化 | 不含业务逻辑 |
| Middleware | 认证、日志、CORS | 不含业务逻辑 |

---

## 四、模块划分

### 4.1 模块与MVP功能对应

| 模块 | 对应MVP优先级 | 核心职责 |
|------|-------------|---------|
| projects | P0 | 项目CRUD + 创建时触发实例化 |
| stages | P0 | 阶段列表 + 状态流转 + 依赖校验 |
| tasks | P0 | 任务列表 + 状态机 + 前置校验 + 施工记录 |
| checklists | P0 | 验收检查 + Round管理 + 判定逻辑 |
| issues | P1 | Issue CRUD + 闭环流转 + Task联动 |
| templates | P0 | 模板查询（阶段/任务/检查项/依赖） |
| init | P0 | 模板数据导入 + 项目实例化引擎 |

### 4.2 模块间依赖关系

```
init ──────────────────┐
  │                    │
  │ 导入模板            │ 实例化引擎
  ▼                    ▼
templates           projects ←─── 创建时调用init实例化
  │                    │
  │ 模板查询            │ 项目CRUD
  ▼                    ▼
  ├── stages ←─────────┤
  │     │              │
  │     │ 依赖校验       │
  │     ▼              │
  ├── tasks ←──────────┤
  │     │              │
  │     │ 状态机         │
  │     ▼              │
  └── checklists ←─────┤
        │              │
        │ 不通过触发     │
        ▼              │
      issues ──────────┘
        │
        │ 闭环联动
        ▼
      tasks（恢复验收）
```

> 箭头表示调用方向。projects创建时调用init的实例化引擎；checklists验收不通过时调用issues创建Issue；issues关闭时回调tasks恢复状态。

---

## 五、数据库连接管理

### 5.1 连接池

- 使用 asyncpg.create_pool 创建连接池
- 池大小：min=2, max=10（单用户足够）
- 每次请求从池中获取连接，用完归还
- 事务通过 pool.acquire() + conn.transaction() 管理

### 5.2 连接配置

| 参数 | 值 | 说明 |
|------|-----|------|
| host | 环境变量 DB_HOST | 从.env读取 |
| port | 环境变量 DB_PORT | 默认15432 |
| database | 环境变量 DB_NAME | zgstat |
| user | 环境变量 DB_USER | hi_zigong |
| password | 环境变量 DB_PASSWORD | 从.env读取 |
| ssl | disable | 本地连接 |

---

## 六、认证机制

### 6.1 API Key 认证流程

```
客户端请求
  │
  │ HTTP Header: X-API-Key: xxxxxxxx
  ▼
┌─────────────────────┐
│  auth 中间件          │
│  读取 X-API-Key 头    │
│  与环境变量比对        │
│  ├─ 匹配 → 放行       │
│  └─ 不匹配 → 401      │
└─────────────────────┘
```

### 6.2 前端处理

- 首次访问弹出输入框，用户输入API Key
- 存入 localStorage，后续请求自动携带
- API Key 不匹配时前端跳转登录页

### 6.3 免认证路由

| 路由 | 说明 |
|------|------|
| GET / | 静态首页HTML |
| GET /login.html | 登录页 |
| GET /api/health | 健康检查 |

---

## 七、前端架构

### 7.1 页面组织

5个核心页面，均为单HTML文件 + 对应JS文件：

| 页面 | HTML | JS | 职责 |
|------|------|-----|------|
| 首页 | index.html | home.js | 项目概览、当前阶段、待处理事项 |
| 项目档案 | project.html | project.js | 项目信息编辑、房屋信息、预算范围 |
| 装修计划 | plan.html | plan.js | 阶段列表、任务列表、任务详情、状态流转 |
| 验收检查 | checklist.html | checklist.js | 检查项列表、逐项检查、验收判定 |
| 问题闭环 | issue.html | issue.js | Issue列表、Issue详情、状态流转 |

### 7.2 前端通用机制

| 机制 | 实现方式 |
|------|----------|
| API调用封装 | api.js 统一封装Fetch，自动附带X-API-Key头 |
| 页面导航 | 顶部导航栏，纯链接跳转（无SPA路由） |
| 数据渲染 | JS动态生成DOM，拼接HTML字符串 |
| 状态管理 | 无全局状态，每次操作重新拉取数据 |
| 错误处理 | API返回非200时弹出alert提示 |

### 7.3 不引入的前端技术

| 排除项 | 理由 |
|--------|------|
| Vue/React | 管理界面交互简单，框架增加构建复杂度 |
| CSS框架（Tailwind等） | 手写CSS可完全控制样式，项目规模小 |
| 构建工具（Webpack/Vite） | 无需打包，HTML直接引用JS文件 |
| 组件库 | 原生HTML元素够用 |

---

## 八、错误处理规范

### 8.1 统一响应格式

成功响应：
```json
{
  "code": 0,
  "msg": "ok",
  "data": { ... }
}
```

错误响应：
```json
{
  "code": 4001,
  "msg": "前置任务未完成，无法启动",
  "data": null
}
```

### 8.2 错误码定义

| 范围 | 含义 |
|------|------|
| 0 | 成功 |
| 1000~1999 | 认证/权限错误 |
| 2000~2999 | 参数校验错误 |
| 3000~3999 | 业务逻辑错误（状态流转非法、前置未满足等） |
| 4000~4999 | 数据库操作错误 |
| 5000~5999 | 系统错误 |

### 8.3 关键业务错误码

| 错误码 | 场景 | HTTP状态码 |
|--------|------|-----------|
| 1001 | API Key缺失 | 401 |
| 1002 | API Key无效 | 401 |
| 2001 | 必填参数缺失 | 422 |
| 2002 | 枚举值非法 | 422 |
| 3001 | 前置任务未完成，无法启动 | 400 |
| 3002 | 前置阶段未完成，无法启动 | 400 |
| 3003 | 任务状态流转非法 | 400 |
| 3004 | Issue未全部关闭，任务不可恢复 | 400 |
| 3005 | 同轮次检查已存在 | 400 |
| 4001 | 记录不存在 | 404 |
| 4002 | 外键引用不存在 | 400 |

---

## 九、配置管理

### 9.1 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| DB_HOST | 数据库主机 | localhost |
| DB_PORT | 数据库端口 | 15432 |
| DB_NAME | 数据库名 | zgstat |
| DB_USER | 数据库用户 | hi_zigong |
| DB_PASSWORD | 数据库密码 | （无默认，必须配置） |
| API_KEY | 认证密钥 | （无默认，必须配置） |
| DB_POOL_MIN | 连接池最小连接数 | 2 |
| DB_POOL_MAX | 连接池最大连接数 | 10 |
| CORS_ORIGINS | 允许的CORS来源 | * |

### 9.2 .env.example

```
DB_HOST=localhost
DB_PORT=15432
DB_NAME=zgstat
DB_USER=hi_zigong
DB_PASSWORD=your_password_here
API_KEY=your_api_key_here
DB_POOL_MIN=2
DB_POOL_MAX=10
CORS_ORIGINS=*
```

---

## 十、部署架构

### 10.1 Docker部署

```
┌─────────────────────────────────┐
│         Docker Container         │
│                                  │
│  ┌───────────────────────────┐  │
│  │   Uvicorn (FastAPI)       │  │
│  │   0.0.0.0:8000            │  │
│  │   workers=2               │  │
│  └─────────────┬─────────────┘  │
│                │                 │
│  ┌─────────────┴─────────────┐  │
│  │   Static Files            │  │
│  │   / → static/pages/       │  │
│  └───────────────────────────┘  │
│                                  │
└──────────────┬──────────────────┘
               │
               │ TCP 15432
               ▼
┌─────────────────────────────────┐
│     PostgreSQL (PVE 宿主机)      │
│  zgstat 数据库                   │
│  decor_template / decor_project  │
│  decor_rag (已有)                │
└─────────────────────────────────┘
```

### 10.2 Dockerfile 设计要点

- 基础镜像：python:3.12-slim
- 安装依赖：requirements.txt（fastapi, uvicorn, asyncpg, pydantic）
- 暴露端口：8000
- 启动命令：uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2

### 10.3 docker-compose.yml 设计要点

- 单服务：decor-assistant
- 端口映射：8000:8000
- 环境变量：从.env文件读取
- 不含PostgreSQL服务（复用PVE宿主机现有数据库）
- 重启策略：unless-stopped

---

## 十一、与已有系统的关系

| 已有系统 | 关系 | 说明 |
|----------|------|------|
| zgstat PostgreSQL | 共库分Schema | 复用数据库实例，新建decor_template/decor_project两个Schema |
| decor_rag 已有表 | 只读引用 | MVP阶段不读写，仅预留知识关联URL |
| RAG检索引擎V1.0 | 独立运行 | MVP不集成，V1.1+接入 |
| 豆包API | 不集成 | MVP无AI功能，V1.1+接入 |
| Docker on PVE | 共部署环境 | 新增一个容器，与现有服务并存 |

---

> AI生成