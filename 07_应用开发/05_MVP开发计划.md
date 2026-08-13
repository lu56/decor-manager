---
AIGC:
  ContentProducer: '001191110102MAD55U9H0F10002'
  ContentPropagator: '001191110102MAD55U9H0F10002'
  Label: '1'
  ProduceID: '312c2a41-bd4c-41fb-a6a5-eb102301aed6'
  PropagateID: '312c2a41-bd4c-41fb-a6a5-eb102301aed6'
  ReservedCode1: '7a047695-4528-4d51-8c70-b3eaece41e11'
  ReservedCode2: '7a047695-4528-4d51-8c70-b3eaece41e11'
---

# MVP开发计划

> 版本：v1.0 | 创建日期：2026-08-08
> 所属目录：`07_应用开发/`
> 依据：`01_MVP系统架构设计.md` v1.0、`02_API接口设计.md` v1.0、`03_MVP页面设计.md` v1.0、`04_初始化数据设计.md` v1.0
> 约束：本文档仅做开发计划拆分，不写代码，不设计数据库字段

---

## 一、开发阶段总览

MVP开发按 5 个递进阶段推进，每个阶段产出一个可验证的功能切片：

| 阶段 | 名称 | 目标 | 涉及模块 | 预计工作量 |
|------|------|------|----------|-----------|
| D1 | 基础设施搭建 | 项目骨架可运行、数据库就绪 | main/config/database/middleware | 0.5天 |
| D2 | 模板数据层 | 模板导入+查询、初始化数据就位 | init/templates/routers/data | 1天 |
| D3 | 项目与阶段管理 | 创建项目+实例化+阶段流转 | projects/stages/init | 1天 |
| D4 | 任务管理与验收检查 | 任务状态机+验收检查+联动Issue | tasks/checklists/issues | 2天 |
| D5 | 前端页面与联调 | 5个页面全部完成、端到端打通 | static/pages | 2天 |

> 合计约 6.5 个工作日。D4是核心难点，D5依赖前4阶段全部就绪。

### 阶段依赖关系

```
D1 基础设施
  │
  ▼
D2 模板数据层
  │
  ├──▶ D3 项目与阶段管理
  │       │
  │       └──▶ D4 任务管理与验收检查
  │                  │
  │                  └──▶ D5 前端页面与联调
  │
  └──▶ D5 的前端骨架可并行搭建（导航栏+样式+API封装）
       但功能联调必须等 D3/D4 完成
```

---

## 二、D1：基础设施搭建

### 2.1 目标

项目骨架可运行，访问 `GET /api/health` 返回数据库连接状态，API Key认证生效。

### 2.2 任务清单

| 编号 | 任务 | 产出文件 | 说明 |
|------|------|----------|------|
| D1-1 | 初始化项目结构 | 目录树（按01架构设计文档） | 创建 routers/services/models/static/data/sql 目录 |
| D1-2 | 编写 requirements.txt | requirements.txt | fastapi, uvicorn, asyncpg, pydantic, python-multipart |
| D1-3 | 编写 config.py | config.py | 读取环境变量，定义Settings类 |
| D1-4 | 编写 database.py | database.py | asyncpg连接池创建/关闭，pool获取连接的上下文管理器 |
| D1-5 | 编写认证中间件 | middleware/auth.py | 读取X-API-Key头，与环境变量比对，失败返回401 |
| D1-6 | 编写 main.py 应用入口 | main.py | FastAPI实例、中间件注册、路由注册、静态文件挂载、startup/shutdown事件 |
| D1-7 | 编写通用响应模型 | models/common.py |统一响应格式 {code, msg, data}、错误码枚举 |
| D1-8 | 编写健康检查接口 | routers/init.py (health) | GET /api/health 免认证，返回DB连接状态 |
| D1-9 | 编写 Dockerfile + docker-compose | Dockerfile, docker-compose.yml | python:3.12-slim, 端口8000 |
| D1-10 | 编写 .env.example | .env.example | 所有环境变量模板 |
| D1-11 | 编写 SQL建表脚本 | sql/01~03 | 创建Schema、建表、索引（DDL来自06_数据库设计） |

### 2.3 验收标准

| 验收项 | 验证方式 |
|--------|----------|
| 项目可启动 | `uvicorn main:app` 无报错 |
| 健康检查通过 | `GET /api/health` 返回 status=ok, database=connected |
| 认证生效 | 不带X-API-Key访问受保护接口返回401 |
| Docker可构建 | `docker compose up` 容器正常启动 |
| 数据库表已创建 | psql查询 decor_template 和 decor_project 下表存在 |

### 2.4 关键注意事项

- database.py 的连接池在 startup 事件中创建，在 shutdown 事件中关闭
- SQL脚本执行不通过应用层，由 DBA 手动在 zgstat 上执行
- CORS 中间件允许所有来源（MVP阶段）

---

## 三、D2：模板数据层

### 3.1 目标

模板数据JSON文件就位，通过 `POST /api/init/templates` 导入数据库，通过模板查询接口可读取。

### 3.2 任务清单

| 编号 | 任务 | 产出文件 | 说明 |
|------|------|----------|------|
| D2-1 | 生成 stages.json | data/stages.json | 13条阶段模板，从01_装修生命周期模型提取 |
| D2-2 | 生成 tasks.json | data/tasks.json | 75条任务模板，含prerequisites和checklist_template_ids |
| D2-3 | 生成 checklists.json | data/checklists.json | 62条检查项模板 |
| D2-4 | 生成 dependencies.json | data/dependencies.json | 11条阶段依赖 |
| D2-5 | 编写 init_service.py | services/init_service.py | 读取JSON→校验→批量INSERT，事务保证，重复导入保护 |
| D2-6 | 编写 init 路由 | routers/init.py | POST /api/init/templates, GET /api/init/status |
| D2-7 | 编写 template_service.py | services/template_service.py | 查询阶段模板列表、查询阶段下任务模板 |
| D2-8 | 编写 templates 路由 | routers/templates.py | GET /api/templates/stages, GET /api/templates/stages/{id}/tasks |
| D2-9 | 编写 Pydantic 模型 | models/（template相关） | 请求/响应Schema定义 |
| D2-10 | 模板导入校验逻辑 | init_service.py内 | ID连续性、外键引用完整性、依赖无环 |

### 3.3 验收标准

| 验收项 | 验证方式 |
|--------|----------|
| JSON文件格式正确 | 4个JSON文件可被json.loads解析 |
| 模板导入成功 | POST /api/init/templates 返回 13/75/62/11 |
| 重复导入被拒绝 | 二次调用返回 code=3005 |
| 模板查询正常 | GET /api/templates/stages 返回13条 |
| 任务模板查询正常 | GET /api/templates/stages/S05/tasks 返回7条 |
| 导入状态查询 | GET /api/init/status 返回 templates_imported=true |
| 数据校验通过 | 所有 task.stage_template_id 存在于 stage_templates，以此类推 |

### 3.4 关键注意事项

- JSON文件中的 prerequisites 和 checklist_template_ids 存储的是模板ID字符串数组
- 导入前应校验所有ID引用的完整性（参见04_初始化数据设计 9.2节校验要点）
- 模板数据是只读的，导入后不提供修改接口

---

## 四、D3：项目与阶段管理

### 4.1 目标

用户可创建装修项目，系统自动实例化13个阶段+75个任务；可查看阶段列表，执行阶段启动/完成操作。

### 4.2 任务清单

| 编号 | 任务 | 产出文件 | 说明 |
|------|------|----------|------|
| D3-1 | 编写 project_service.py | services/project_service.py | 项目CRUD、进度统计查询 |
| D3-2 | 编写 project 路由 | routers/projects.py | 5个Project接口（1.1~1.5） |
| D3-3 | 编写实例化引擎 | services/init_service.py (instantiate) | Project创建时触发，5步骤实例化流程 |
| D3-4 | 编写 stage_service.py | services/stage_service.py | 阶段列表（含依赖计算）、阶段详情、启动/完成流转 |
| D3-5 | 编写 stage 路由 | routers/stages.py | 5个Stage接口（2.1~2.5） |
| D3-6 | 依赖校验逻辑 | stage_service.py内 | 查询 stage_dependencies 计算 can_start/block_reason |
| D3-7 | 编写 Pydantic 模型 | models/project.py, models/stage.py | 请求/响应Schema |
| D3-8 | 阶段完成联动 | stage_service.py内 | 完成阶段时更新 project.current_stage_instance_id 指向下一阶段 |

### 4.3 验收标准

| 验收项 | 验证方式 |
|--------|----------|
| 创建项目成功 | POST /api/projects 返回项目ID、stage_count=13、task_count=75 |
| 实例化事务完整 | 创建失败时不残留部分数据 |
| 实例化数据正确 | stage_instances=13, task_instances=75, prerequisites已映射为实例ID |
| 项目概览查询 | GET /api/projects/{id} 返回完整项目信息+进度统计 |
| 阶段列表正确 | GET /api/projects/{id}/stages 返回13条，S01 can_start=true |
| 阶段启动 | POST /api/stages/{S01_instance_id}/start 状态变为in_progress |
| 依赖阻断 | S06（前置S05未完成）启动时返回 3002 |
| 阶段完成 | 阶段内所有Task completed/skip后可完成，current_stage推进 |
| 进度统计 | GET /api/projects/{id}/progress 返回各阶段任务完成数 |

### 4.4 关键注意事项

- 实例化的5个步骤必须在同一事务中，任一步骤失败全部回滚
- 前置条件ID映射：模板ID数组→实例ID数组，在应用层通过映射表完成
- can_start 计算需查询 stage_dependencies 表，strong/inspection 类型阻断，weak 仅提醒
- 阶段完成校验：阶段内所有 task_instances 的 status 为 completed 或 is_skip=true

---

## 五、D4：任务管理与验收检查

### 5.1 目标

任务状态机完整运转（6态流转）、施工日志追加、验收检查提交与自动判定、验收不通过自动创建Issue并联动Task。这是MVP的核心业务逻辑，也是最复杂阶段。

### 5.2 任务清单

| 编号 | 任务 | 产出文件 | 说明 |
|------|------|----------|------|
| D4-1 | 编写 task_service.py 基础 | services/task_service.py | 任务列表、任务详情（含前置条件状态、检查项模板、日志、关联Issue） |
| D4-2 | 任务状态机实现 | task_service.py内 | 6态流转校验：not_started→in_progress→pending_inspection→completed/in_rework |
| D4-3 | 前置条件校验 | task_service.py内 | 启动任务时检查 prerequisites 中所有任务实例状态为completed |
| D4-4 | 施工日志追加 | task_service.py内 | INSERT task_logs，不改变任务状态 |
| D4-5 | 标记不适用 | task_service.py内 | 设置 is_skip=true + skip_reason |
| D4-6 | 整改后重新提交 | task_service.py内 | in_rework→pending_inspection，校验关联Issue全部关闭 |
| D4-7 | 编写 task 路由 | routers/tasks.py | 11个Task接口（3.1~3.11） |
| D4-8 | 编写 checklist_service.py | services/checklist_service.py | 检查项列表（JOIN模板+最新轮次结果）、提交验收检查、检查历史 |
| D4-9 | 验收检查核心逻辑 | checklist_service.py内 | 计算check_round→批量INSERT→自动判定pass/fail→联动Task状态 |
| D4-10 | Issue自动创建 | checklist_service.py内 | 验收不通过时自动创建Issue+INSERT issue_log+Task→in_rework |
| D4-11 | 编写 checklist 路由 | routers/checklists.py | 3个Checklist接口（4.1~4.3） |
| D4-12 | 编写 issue_service.py | services/issue_service.py | Issue列表、详情、手动创建、4种状态流转（assign/submit-review/approve/reject/close） |
| D4-13 | Issue闭环联动 | issue_service.py内 | approve关闭时检查关联Task的所有Issue是否全关闭，提示可resubmit |
| D4-14 | 编写 issue 路由 | routers/issues.py | 8个Issue接口（5.1~5.8） |
| D4-15 | 编写 Pydantic 模型 | models/task.py, models/checklist.py, models/issue.py | 请求/响应Schema |

### 5.3 验收标准

| 验收项 | 验证方式 |
|--------|----------|
| 任务列表正确 | GET /api/stages/{id}/tasks 返回任务列表，含前置条件状态和检查项摘要 |
| 任务详情完整 | GET /api/tasks/{id} 返回执行内容、验收标准、前置条件、检查项模板、日志、关联Issue |
| 任务启动校验 | 前置任务未完成时启动返回 3001 |
| 状态流转正确 | not_started→in_progress→pending_inspection→completed（全部通过） |
| 暂停/恢复 | in_progress→paused→in_progress 正常流转 |
| 施工日志追加 | POST /api/tasks/{id}/logs 返回新日志记录，GET 查询可看到 |
| 标记不适用 | POST /api/tasks/{id}/skip 设置 is_skip=true |
| 检查项列表 | GET /api/tasks/{id}/checklists 返回模板检查项+最新轮次结果+下一轮次号 |
| 验收全通过 | POST submit → task_status_changed_to=completed, issues_created=[] |
| 验收不通过 | POST submit → task_status_changed_to=in_rework, issues_created有记录 |
| Issue自动创建 | 验收不通过时Issue描述包含失败的检查项信息 |
| Issue手动创建 | POST /api/projects/{id}/issues 返回含初始log |
| Issue状态流转 | pending→in_rework→pending_review→closed 全链路 |
| Issue复核驳回 | pending_review→in_rework 可重新整改 |
| Issue直接关闭 | pending→closed（unresolvable/shelved/to_warranty） |
| 整改后重新提交 | Issue全关闭后 resubmit 返回 pending_inspection |
| 整改校验 | Issue未全关闭时 resubmit 返回 3004 |
| 检查历史 | GET /api/tasks/{id}/checklists/history 返回所有轮次记录 |

### 5.4 关键注意事项

#### 5.4.1 验收检查提交的核心流程

```
POST /api/tasks/{id}/checklists/submit
  │
  ├── 1. 查询 max(check_round) WHERE task_instance_id = ? → 新轮次 = max + 1（首次为1）
  ├── 2. 对每个检查项 INSERT checklist_results（追加型，不UPDATE不DELETE）
  ├── 3. 判定逻辑：
  │      · 所有 result = pass 或 not_applicable → verification_result = "pass"
  │      · 任一 result = fail → verification_result = "fail"
  ├── 4. 联动Task状态：
  │      · pass → task.status = "completed" + INSERT task_log(action="completed")
  │      · fail → task.status = "in_rework" + INSERT task_log(action="rework_started")
  └── 5. fail时创建Issue：
         · INSERT issues（status="pending", issue_type="inspection"）
         · INSERT issue_log(action="created", content包含失败检查项详情)
         · severity 根据失败检查项数量/风险等级映射
```

#### 5.4.2 Issue严重程度映射规则

| 触发条件 | severity |
|----------|----------|
| 高风险任务（risk_level=high）验收不通过 | severe |
| 中风险任务验收不通过 | normal |
| 低风险任务验收不通过 | minor |
| 手动创建 | 由用户选择 |

#### 5.4.3 追加型表操作约束

| 表 | 允许操作 | 禁止操作 |
|----|----------|----------|
| checklist_results | INSERT only | UPDATE, DELETE |
| task_logs | INSERT only | UPDATE, DELETE |
| issue_logs | INSERT only | UPDATE, DELETE |
| budget_payments | INSERT only（P1） | UPDATE, DELETE |

---

## 六、D5：前端页面与联调

### 6.1 目标

5个核心页面全部完成，与后端API端到端联调通过，用户可完成完整的装修管理操作流程。

### 6.2 任务清单

| 编号 | 任务 | 产出文件 | 说明 |
|------|------|----------|------|
| D5-1 | 前端骨架搭建 | static/css/main.css, static/pages/*.html共用头部 | 全局样式、导航栏、API Key输入与存储 |
| D5-2 | 编写 api.js | static/js/api.js | Fetch封装：统一X-API-Key头、响应解析、错误处理 |
| D5-3 | 编写 login.html | static/pages/login.html | API Key输入页，存入localStorage |
| D5-4 | 编写首页 | index.html, home.js | 项目概览、当前阶段、进度条、待处理事项 |
| D5-5 | 编写项目档案页 | project.html, project.js | 项目信息展示/编辑、创建项目表单 |
| D5-6 | 编写装修计划页 | plan.html, plan.js | 左右分栏：阶段列表+任务列表+任务详情弹窗+操作按钮 |
| D5-7 | 编写验收检查页 | checklist.html, checklist.js | 检查项逐项检查、提交判定、结果反馈、历史查看 |
| D5-8 | 编写问题闭环页 | issue.html, issue.js | Issue列表+详情弹窗+状态流转操作+新建问题 |
| D5-9 | 页面间跳转联调 | 各JS文件 | URL参数传递（如 plan?stage=current, checklist?task=xxx） |
| D5-10 | 端到端全流程联调 | — | 从创建项目到阶段流转到任务验收到Issue闭环的完整路径 |

### 6.3 验收标准

| 验收项 | 验证方式 |
|--------|----------|
| API Key认证流程 | 首次访问提示输入，输入后存localStorage，后续请求自动携带 |
| 首页数据展示 | 项目信息、当前阶段、进度条、待处理事项正确渲染 |
| 项目创建流程 | 填写表单→提交→跳转首页→显示新项目 |
| 项目编辑流程 | 点击编辑→表单切换→保存→信息更新 |
| 阶段列表展示 | 13个阶段按sort_order排列，状态图标正确 |
| 阶段启动交互 | 点击可启动阶段→确认框→状态更新 |
| 阶段依赖提示 | 点击不可启动阶段→显示block_reason |
| 任务列表展示 | 右侧正确展示阶段下任务列表，状态图标正确 |
| 任务详情弹窗 | 点击查看详情→弹窗展示完整信息（执行内容/验收标准/前置条件/检查项/日志/Issue） |
| 任务状态操作 | 根据任务状态显示对应操作按钮，操作后状态实时更新 |
| 施工记录追加 | 弹窗填写→保存→日志列表刷新可见 |
| 验收检查流程 | 检查项逐项选择→提交→判定结果反馈→任务状态更新 |
| 验收全通过反馈 | 显示✅验收通过弹窗 |
| 验收不通过反馈 | 显示❌弹窗+自动创建的Issue信息 |
| Issue列表展示 | 按状态/严重程度/类型筛选，正确渲染 |
| Issue详情弹窗 | 展示描述/整改方案/时间线/操作按钮 |
| Issue状态流转 | 根据状态显示操作按钮，操作后状态更新 |
| 页面跳转 | 首页快捷入口→对应页面且参数正确传递 |
| 空状态展示 | 无项目/无任务/无Issue时显示引导文案 |
| 错误提示 | API返回错误时页面顶部红色提示条 |

### 6.4 关键注意事项

- 任务详情弹窗中的操作按钮根据任务状态动态显示（见03页面设计 4.5节操作按钮表）
- 验收检查页面的检查项必须每项都选择结果才能提交
- 不通过时备注为必填
- 前端无全局状态管理，每次操作后重新拉取数据刷新视图
- 页面间跳转通过URL参数传递上下文（如 ?task=uuid?stage=current）

---

## 七、API接口与开发阶段映射

| MVP优先级 | 接口数 | 开发阶段 | 说明 |
|-----------|--------|----------|------|
| P0 | 24个 | D1~D4 | P0接口分布在所有开发阶段 |
| P1 | 13个 | D4 + D5 | Issue接口在D4后端、P1页面在D5前端 |

### 各阶段对应接口

| 阶段 | 后端接口 | 接口数 |
|------|----------|--------|
| D1 | 7.3 健康检查 | 1 |
| D2 | 7.1 导入模板, 7.2 初始化状态, 6.1 阶段模板, 6.2 任务模板 | 4 |
| D3 | 1.1~1.5 项目接口, 2.1~2.5 阶段接口 | 10 |
| D4 | 3.1~3.11 任务接口, 4.1~4.3 验收检查接口, 5.1~5.8 Issue接口 | 22 |
| **合计** | | **37** |

---

## 八、开发顺序与关键路径

### 8.1 推荐开发顺序

```
Week 1
  ├─ Day 1  (D1) 基础设施搭建：项目骨架+DB连接+认证+健康检查+Docker
  ├─ Day 2  (D2) 模板数据层：JSON生成+导入逻辑+模板查询
  ├─ Day 3  (D3) 项目与阶段管理：创建项目+实例化+阶段流转
  ├─ Day 4  (D4) 任务管理基础：任务列表/详情/状态机/前置校验/施工日志
  └─ Day 5  (D4) 验收检查核心：检查项查询/提交判定/Issue自动创建/联动

Week 2
  ├─ Day 6  (D4) Issue管理：8个Issue接口+状态流转+闭环联动
  ├─ Day 7  (D5) 前端骨架+api.js+登录页+首页
  ├─ Day 8  (D5) 项目档案页+装修计划页
  ├─ Day 9  (D5) 验收检查页+问题闭环页
  └─ Day 10 (D5) 端到端联调+修复缺陷
```

### 8.2 关键路径

```
D1 → D2 → D3 → D4(任务状态机) → D4(验收检查) → D4(Issue闭环) → D5(联调)
```

关键路径上的任何延误都会影响最终交付。D4 的验收检查+Issue自动创建是最核心的复杂逻辑，需要重点关注。

### 8.3 可并行的工作

| 可并行项 | 前提 | 说明 |
|----------|------|------|
| 前端骨架（D5-1~D5-3） | D1完成 | 导航栏+样式+api.js封装不依赖具体业务接口 |
| JSON数据生成（D2-1~D2-4） | 无 | 纯数据整理工作，可提前进行 |
| Issue Pydantic模型 | D3完成 | 模型定义不依赖具体逻辑实现 |

---

## 九、验收检查的核心业务流程（端到端）

以下是最核心的完整业务链路，也是D5端到端联调的验证路径：

```
1. 首次部署
   GET /api/health → 确认系统运行
   POST /api/init/templates → 导入模板数据
   GET /api/init/status → 确认导入成功

2. 创建项目
   POST /api/projects → 创建项目+自动实例化
   GET /api/projects/{id} → 确认 13阶段/75任务

3. 启动第一阶段
   GET /api/projects/{id}/stages → 确认 S01 can_start=true
   POST /api/stages/{S01_id}/start → S01 状态变为 in_progress

4. 执行任务
   GET /api/stages/{S01_id}/tasks → 查看任务列表
   POST /api/tasks/{task1_id}/start → 启动第一个任务
   POST /api/tasks/{task1_id}/logs → 追加施工记录
   POST /api/tasks/{task1_id}/submit → 提交验收

5. 验收检查
   GET /api/tasks/{task1_id}/checklists → 查看检查项
   POST /api/tasks/{task1_id}/checklists/submit → 提交检查结果
   ├── 全通过 → task状态变为 completed ✅
   └── 不通过 → task状态变为 in_rework + 自动创建Issue ❌

6. 问题闭环（如果验收不通过）
   GET /api/projects/{id}/issues → 查看自动创建的Issue
   POST /api/issues/{id}/assign → 指派整改（pending → in_rework）
   POST /api/issues/{id}/submit-review → 提交复核（in_rework → pending_review）
   POST /api/issues/{id}/approve → 复核关闭（pending_review → closed）

7. 整改后重新验收
   POST /api/tasks/{task1_id}/resubmit → in_rework → pending_inspection
   GET /api/tasks/{task1_id}/checklists → 新一轮检查
   POST /api/tasks/{task1_id}/checklists/submit → 提交（全通过→completed）

8. 完成阶段
   POST /api/stages/{S01_id}/complete → S01 状态变为 completed
   GET /api/projects/{id} → current_stage 推进到 S02

9. 进度查看
   GET /api/projects/{id}/progress → 各阶段/任务完成统计
   首页 → 进度条和待处理事项更新
```

---

## 十、风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 实例化事务过大导致超时 | 项目创建失败 | 89条INSERT+75条UPDATE在asyncpg下毫秒级完成，风险极低；如确实慢可分批executemany |
| 验收检查提交逻辑遗漏边界case | 判定结果错误 | D4编码时编写单元测试覆盖：全通过/全不通过/部分通过/含not_applicable四种场景 |
| 前端纯JS状态管理混乱 | 页面操作后数据不一致 | 每次操作后强制重新拉取数据，不做本地状态缓存 |
| 模板JSON数据与Markdown文档不一致 | 模板数据错误 | D2生成后逐条对照01_装修生命周期模型校验 |
| asyncpg对JSONB数组处理 | 前置条件映射出错 | prerequisites存储为JSONB数组，asyncpg需用json.dumps序列化后传入 |
| 跨Schema查询性能 | 阶段列表+任务列表查询慢 | 建立索引（06_数据库设计已定义），MVP数据量小性能不是瓶颈 |
| Docker容器访问PVE宿主机数据库 | 连接失败 | docker-compose中使用host网络或配置extra_hosts指向PVE宿主机IP |
| API Key硬编码泄露 | 安全风险 | API Key从.env环境变量读取，不写入代码和Dockerfile |

---

## 十一、技术规范补充

### 11.1 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| Python文件 | snake_case | project_service.py |
| Python函数 | snake_case | async def create_project() |
| Pydantic类 | PascalCase | class ProjectCreateRequest(BaseModel) |
| JS文件 | 与HTML页面对应 | plan.js → plan.html |
| JS函数 | camelCase | function loadStageList() |
| CSS类 | kebab-case | .task-card, .stage-list-item |
| HTML id | kebab-case | #stage-list, #task-detail-modal |

### 11.2 SQL编写规范

| 规范 | 说明 |
|------|------|
| Schema前缀 | 所有SQL显式带上Schema名：decor_project.stage_instances |
| 参数化查询 | 禁止字符串拼接SQL，必须用 $1, $2... 参数化 |
| JSONB操作 | prerequisites 用 `prerequisites @> '["uuid-xxx"]'::jsonb` 查询包含 |
| 事务管理 | service层用 `async with pool.acquire() as conn: async with conn.transaction():` |
| 批量操作 | 使用 `conn.executemany(sql, records)` 批量INSERT |

### 11.3 前端规范

| 规范 | 说明 |
|------|------|
| API封装 | 所有Fetch调用通过 api.js 统一封装，禁止页面JS直接调用fetch |
| DOM操作 | 用 innerHTML 拼接HTML字符串渲染列表（项目规模小，无需虚拟DOM） |
| 事件绑定 | 用 addEventListener，事件委托到父容器 |
| 弹窗 | 用 fixed定位的div做模态框，禁止使用alert/confirm/prompt |
| URL参数 | 用 URLSearchParams 读取和构造查询参数 |

---

## 十二、交付物清单

### 12.1 代码交付物

| 文件/目录 | 说明 | 所属阶段 |
|-----------|------|----------|
| main.py | FastAPI应用入口 | D1 |
| config.py | 配置管理 | D1 |
| database.py | 数据库连接池 | D1 |
| middleware/auth.py | API Key认证 | D1 |
| routers/*.py | 7个路由文件 | D2~D4 |
| services/*.py | 7个服务文件 | D2~D4 |
| models/*.py | 6个模型文件 | D2~D4 |
| data/*.json | 4个模板数据文件 | D2 |
| sql/*.sql | 4个SQL脚本 | D1 |
| static/css/main.css | 全局样式 | D5 |
| static/js/*.js | 6个JS文件 | D5 |
| static/pages/*.html | 6个HTML文件（5页面+1登录） | D5 |
| Dockerfile | Docker构建文件 | D1 |
| docker-compose.yml | Docker Compose配置 | D1 |
| requirements.txt | Python依赖 | D1 |
| .env.example | 环境变量模板 | D1 |

### 12.2 数据库交付物

| 交付物 | 说明 | 来源 |
|--------|------|------|
| DDL脚本（01~03） | 建Schema+建表+索引 | 06_数据库设计 |
| 模板数据（JSON） | 13阶段+75任务+62检查项+11依赖 | 01_装修生命周期模型 |

---

## 十三、后续阶段衔接

### 13.1 阶段1.5交付后进入阶段2

阶段2（MVP编码开发）直接依据本计划5份文档执行编码：

| 编码依据文档 | 用途 |
|-------------|------|
| 01_MVP系统架构设计.md | 项目骨架、目录结构、技术选型、部署配置 |
| 02_API接口设计.md | 37个接口的请求/响应格式、业务逻辑 |
| 03_MVP页面设计.md | 5个页面的布局、交互、数据来源 |
| 04_初始化数据设计.md | 模板JSON结构、导入流程、实例化流程 |
| 05_MVP开发计划.md | 开发顺序、任务拆解、验收标准、风险对策 |

### 13.2 阶段2之后的演进

| 后续阶段 | 内容 | 依赖 |
|----------|------|------|
| 阶段3 | AI + RAG接入（豆包doubao-pro-32k + pgvector检索） | MVP稳定运行 |
| 阶段4 | 管理增强（P2材料管理/P2预算管理/模板维护界面） | MVP用户反馈 |
| V1.1+ | AI智能问答、施工进度智能提醒、预算超支预警 | RAG接入完成 |

---

> AI生成