

# MVP开发启动说明

> 版本：v1.0 | 创建日期：2026-08-08
> 所属目录：`07_应用开发/`
> 项目版本：新房装修数字管家项目 v0.3.2
> 依据：`00_PROJECT_RULES.md` v0.3.2 + `07_应用开发/` 01~06 全部设计文档

---

## 一、项目版本与当前状态

| 项 | 值 |
|----|-----|
| 项目名称 | 新房装修数字管家项目 |
| 规则文件版本 | v0.3.2 |
| 当前阶段 | 阶段2：MVP编码开发 |

### 前置阶段完成情况

| 阶段 | 产出 | 状态 |
|------|------|------|
| 阶段0 | `01_装修生命周期模型/` 5份文档（13阶段/75任务/62检查项/11依赖/9里程碑） | ✅ |
| 阶段0.5 | `05_装修项目管理模型/` 7份文档（Project/Stage/Task/Material/Budget/Issue/模板实例关系） | ✅ |
| 阶段0.8 | `09_业务场景验证/` 3份文档（用户流程/MVP范围/操作流程） | ✅ |
| 阶段1 | `06_数据库设计/` 4份文档（3 Schema/14表/ER模型/评审PASS） | ✅ |
| 阶段1.5 | `07_应用开发/` 01~05 共5份文档（架构/API 37接口/页面 5页面/初始化数据/开发计划） | ✅ |
| 阶段1.8 | `07_应用开发/06_开发环境初始化与代码骨架设计.md`（Docker/SQL/代码骨架/环境检查C1~C10） | ✅ |
| 目录治理 | v0.3.1 编号01~10唯一无冲突 + v0.3.2 根目录统一命名 | ✅ |

---

## 二、MVP目标

### 2.1 核心目标

完成装修管理的主业务闭环，让用户可以从创建项目到验收检查全流程跑通：

```
Project（创建项目）
    ↓
Stage Instance（实例化13个装修阶段）
    ↓
Task Instance（实例化75个装修任务，含前置条件映射）
    ↓
Checklist（62个验收检查项，提交后自动判定通过/不通过）
    ↓
Issue（验收不通过自动创建问题，整改闭环后重新验收）
```

### 2.2 闭环验证路径

MVP交付时必须跑通以下完整路径：

1. 首次部署 → 健康检查 → 导入模板数据
2. 创建项目 → 自动实例化13阶段+75任务
3. 启动阶段S01 → 启动任务 → 追加施工日志 → 提交验收
4. 验收检查全通过 → 任务完成
5. 验收检查不通过 → 自动创建Issue → 整改 → 复核关闭 → 重新验收
6. 阶段完成 → current_stage推进 → 进度统计更新

> 该路径来自 `05_MVP开发计划.md` 第九节，是D5端到端联调的验收依据。

---

## 三、开发范围

### 3.1 本阶段包含

| 模块 | 说明 | 编码依据 |
|------|------|----------|
| FastAPI后端 | Python 3.12 + FastAPI + asyncpg，模块化 routers/services/models | `01_MVP系统架构设计.md` |
| PostgreSQL数据库 | 3 Schema（decor_template/decor_project/decor_rag）/ 14表 / 索引 | `06_数据库设计/` |
| Docker部署 | Dockerfile + docker-compose.yml，单容器部署在PVE | `06_开发环境初始化与代码骨架设计.md` |
| 项目创建 | 创建项目 + 自动实例化13阶段+75任务（单事务） | `02_API接口设计.md` §1 + `04_初始化数据设计.md` |
| 阶段实例化与管理 | 阶段列表/详情/启动/完成，依赖校验（strong/inspection/weak） | `02_API接口设计.md` §2 |
| 任务管理 | 6态状态机流转、前置条件校验、施工日志追加、标记不适用、整改重提 | `02_API接口设计.md` §3 |
| 验收检查 | 检查项查询、提交判定（自动pass/fail）、检查历史、Round管理 | `02_API接口设计.md` §4 |
| 问题闭环 | 验收不通过自动创建Issue、手动创建、5态流转、闭环联动 | `02_API接口设计.md` §5 |
| 基础前端页面 | 5个核心页面（首页/项目档案/装修计划/验收检查/问题闭环）+ 登录页 | `03_MVP页面设计.md` |
| 模板数据导入 | 4个JSON（13阶段/75任务/62检查项/11依赖）→ 数据库 | `04_初始化数据设计.md` |
| API Key认证 | X-API-Key请求头，中间件校验 | `01_MVP系统架构设计.md` |

### 3.2 本阶段不包含

| 排除项 | 原因 | 后续阶段 |
|--------|------|----------|
| AI问答 | 需豆包doubao-pro-32k接入，MVP优先管理闭环 | 阶段3 |
| RAG自动推送 | 需pgvector检索+触发逻辑，MVP不含知识检索 | 阶段3 |
| 材料管理 | P2优先级，MVP先跑通核心验收闭环 | 阶段4 |
| 预算管理 | P2优先级，budget_payments表已建但无接口 | 阶段4 |
| 移动端适配 | 桌面优先，纯HTML/JS无需响应式 | 阶段5 |
| 多用户/多租户 | 面向单一用户/家庭场景，固定API Key | 不做 |
| 模板维护界面 | 模板数据通过JSON导入，无管理后台 | 阶段4 |

### 3.3 接口范围

| 优先级 | 接口数 | 内容 | 开发阶段 |
|--------|--------|------|----------|
| P0 | 24个 | 项目5 + 阶段5 + 任务11 + 验收3 + 健康检查1 + 导入1 + 状态1 + 模板2 | D1~D4 |
| P1 | 13个 | Issue 8 + 模板查询（补充） | D4~D5 |
| **合计** | **37个** | | D1~D5 |

> 完整接口定义见 `02_API接口设计.md`。

---

## 四、开发顺序

### 4.1 五阶段总览

```
D1 基础设施
  │
  ▼
D2 初始化数据
  │
  ▼
D3 Project / Stage
  │
  ▼
D4 Task / Checklist / Issue
  │
  ▼
D5 前端联调
```

### 4.2 各阶段目标与产出

| 阶段 | 名称 | 目标 | 主要产出 | 预计工作量 |
|------|------|------|----------|-----------|
| D1 | 基础设施 | 项目骨架可运行，数据库就绪，认证生效 | main.py / config.py / database.py / middleware/auth.py / Dockerfile / docker-compose.yml / sql/*.sql | 0.5天 |
| D2 | 初始化数据 | 4个模板JSON导入数据库，模板查询接口可用 | data/*.json / init_service.py / template_service.py / routers/init.py / routers/templates.py | 1天 |
| D3 | Project / Stage | 创建项目+自动实例化，阶段列表/启动/完成+依赖校验 | project_service.py / stage_service.py / routers/projects.py / routers/stages.py | 1天 |
| D4 | Task / Checklist / Issue | 任务6态状态机+验收检查自动判定+Issue自动创建与闭环 | task_service.py / checklist_service.py / issue_service.py / routers/tasks.py / routers/checklists.py / routers/issues.py | 2天 |
| D5 | 前端联调 | 5页面全部完成，端到端全流程跑通 | static/css/main.css / static/js/*.js / static/pages/*.html | 2天 |

> 合计约6.5个工作日。D4为核心难点（验收检查+Issue联动是最复杂业务逻辑），D5依赖前4阶段全部就绪。

### 4.3 关键路径

```
D1 → D2 → D3 → D4(任务状态机) → D4(验收检查+Issue联动) → D5(联调)
```

关键路径上任何延误都影响交付。D4的验收检查提交逻辑（Round计算→批量INSERT→自动判定→联动Task状态→自动创建Issue）是整个MVP最核心的复杂链路。

### 4.4 可并行的工作

| 可并行项 | 前提 | 说明 |
|----------|------|------|
| 前端骨架（导航栏+样式+api.js） | D1完成 | 不依赖具体业务接口 |
| JSON模板数据生成 | 无 | 纯数据整理，可提前 |
| Pydantic模型定义 | D3完成 | 模型定义不依赖逻辑实现 |

### 4.5 编码依据文档索引

| 文档 | 用途 | 位置 |
|------|------|------|
| `01_MVP系统架构设计.md` | 技术栈、目录结构、分层架构、部署配置 | `07_应用开发/01_` |
| `02_API接口设计.md` | 37个接口的请求/响应格式、业务逻辑、错误码 | `07_应用开发/02_` |
| `03_MVP页面设计.md` | 5个页面的布局、交互、数据来源、操作按钮表 | `07_应用开发/03_` |
| `04_初始化数据设计.md` | 模板JSON结构、导入流程、Project实例化5步骤 | `07_应用开发/04_` |
| `05_MVP开发计划.md` | D1~D5任务拆解、验收标准、风险对策、端到端流程 | `07_应用开发/05_` |
| `06_开发环境初始化与代码骨架设计.md` | backend/frontend完整目录树、Docker方案、SQL脚本、代码骨架、环境检查C1~C10 | `07_应用开发/06_` |

---

## 五、开发约束

### 5.1 设计文档冻结

| 约束 | 说明 |
|------|------|
| **不修改01~06设计文档** | `01_装修生命周期模型/` ~ `06_数据库设计/` 下的设计文档在本阶段冻结，不修改 |
| **如发现模型问题，先记录不直接改代码** | 编码中如发现业务模型/数据模型有问题，记录到问题清单（见5.4），不直接修改代码绕过 |
| **数据库变更必须同步06_数据库设计** | 如确实需要加字段/改约束，必须先更新 `06_数据库设计/` 对应文档，再写代码 |
| **新增功能必须符合00_PROJECT_RULES** | 任何功能新增需对照 `00_PROJECT_RULES.md` 第3节业务管理原则四项检查，且不违反项目边界 |

### 5.2 技术约束

| 约束 | 说明 |
|------|------|
| 后端语言统一Python | 不引入Node.js/其他语言，FastAPI单语言架构 |
| 不引入ORM | 使用asyncpg原生SQL，参数化查询（$1, $2...） |
| 不引入前端框架 | 纯HTML + Vanilla JS，Fetch API调用后端 |
| 追加型表只INSERT | checklist_results / task_logs / issue_logs / budget_payments 禁止UPDATE和DELETE |
| 跨Schema外键无DDL约束 | decor_project 引用 decor_template 的外键由应用层校验 |
| 中文文件写入用Node.js | UTF-8编码，禁用PowerShell Set-Content（GBK乱码） |
| 环境变量管理敏感信息 | API Key、数据库连接串等从.env读取，严禁硬编码 |

### 5.3 编码规范

| 类型 | 规范 | 示例 |
|------|------|------|
| Python文件 | snake_case | `project_service.py` |
| Python函数 | snake_case | `async def create_project()` |
| Pydantic类 | PascalCase | `class ProjectCreateRequest(BaseModel)` |
| JS文件 | 与HTML页面对应 | `plan.js` → `plan.html` |
| JS函数 | camelCase | `function loadStageList()` |
| CSS类 | kebab-case | `.task-card`, `.stage-list-item` |
| SQL | 显式Schema前缀 | `decor_project.stage_instances` |
| SQL | 参数化查询，禁止拼接 | `WHERE id = $1` |

### 5.4 编码过程问题记录

编码过程中如发现设计文档的问题或遗漏，记录格式如下，累积后统一评审：

```
| 编号 | 发现日期 | 问题描述 | 涉及文档 | 临时处理 | 状态 |
|------|----------|----------|----------|----------|------|
| Q001 | 2026-08-xx | xxx | 06_数据库设计/02_核心表设计.md | 记录待评审 | 待处理 |
```

> 临时处理原则：记录问题，按现有设计继续编码，不擅自改设计。问题清单在D5结束后统一评审处理。

---

## 六、验收检查提交核心流程（D4重点）

以下是最核心的业务逻辑链路，编码时必须严格实现：

```
POST /api/tasks/{id}/checklists/submit
  │
  ├── 1. 查询 max(check_round) → 新轮次 = max + 1（首次为1）
  ├── 2. 对每个检查项 INSERT checklist_results（追加型，不UPDATE不DELETE）
  ├── 3. 自动判定：
  │      · 全部 pass 或 not_applicable → verification_result = "pass"
  │      · 任一 fail → verification_result = "fail"
  ├── 4. 联动Task状态：
  │      · pass → task.status = "completed" + INSERT task_log(action="completed")
  │      · fail → task.status = "in_rework" + INSERT task_log(action="rework_started")
  └── 5. fail时自动创建Issue：
         · INSERT issues（status="pending", issue_type="inspection"）
         · INSERT issue_log(action="created", content含失败检查项详情）
         · severity 根据任务risk_level映射（high→severe / medium→normal / low→minor）
```

---

## 七、启动检查清单

正式编码前确认以下前置条件全部就绪：

| 编号 | 检查项 | 确认方式 |
|------|--------|----------|
| C1 | 设计文档01~06全部就位 | `07_应用开发/` 下6个.md文件存在 |
| C2 | 数据库设计评审通过 | `06_数据库设计/04_数据库设计评审.md` 已PASS |
| C3 | PostgreSQL可连接 | zgstat库（端口15432）通过SSH隧道可访问 |
| C4 | Docker环境可用 | PVE上Docker可正常运行 |
| C5 | Python 3.12环境可用 | 本地或容器内python --version ≥ 3.12 |
| C6 | 模板数据源就绪 | `01_装修生命周期模型/` 5份文档完整（13阶段/75任务/62检查项） |
| C7 | 项目规则已读 | `00_PROJECT_RULES.md` v0.3.2 已确认 |
| C8 | 目录结构已治理 | 01~10编号唯一无冲突 |
| C9 | 代码骨架方案已读 | `06_开发环境初始化与代码骨架设计.md` 环境检查C1~C10 |
| C10 | 开发计划已读 | `05_MVP开发计划.md` D1~D5任务拆解和验收标准 |

> 确认全部就绪后，从D1第一阶段开始编码。每个阶段完成后对照 `05_MVP开发计划.md` 对应章节的验收标准逐项检查，全部通过后进入下一阶段。

---

> 本文档为阶段2编码开发的入口指南，不包含代码实现。编码依据以01~06设计文档为准。

> AI生成