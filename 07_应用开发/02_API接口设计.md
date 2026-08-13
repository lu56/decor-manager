---
AIGC:
  ContentProducer: '001191110102MAD55U9H0F10002'
  ContentPropagator: '001191110102MAD55U9H0F10002'
  Label: '1'
  ProduceID: 'e56190d1-df80-4a85-a918-66df7003dc31'
  PropagateID: 'e56190d1-df80-4a85-a918-66df7003dc31'
  ReservedCode1: '0d9c3e9c-727a-41aa-8833-e24f9b2692bd'
  ReservedCode2: '0d9c3e9c-727a-41aa-8833-e24f9b2692bd'
---

# API接口设计

> 版本：v1.0 | 创建日期：2026-08-08
> 所属目录：`07_应用开发/`
> 依据：`06_数据库设计/02_核心表设计.md` v1.0、`09_业务场景验证/03_核心用户操作流程.md`
> 约定：所有接口返回统一JSON格式，所有接口需 X-API-Key 认证（除标注免认证外）

---

## 通用约定

### 统一响应格式

```json
// 成功
{ "code": 0, "msg": "ok", "data": { ... } }

// 列表
{ "code": 0, "msg": "ok", "data": { "list": [...], "total": 75 } }

// 错误
{ "code": 3001, "msg": "前置任务未完成，无法启动", "data": null }
```

### 分页约定

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| page | int | 1 | 页码 |
| page_size | int | 20 | 每页条数（最大100） |

### 请求头

| 头部 | 必填 | 说明 |
|------|------|------|
| X-API-Key | 是 | 认证密钥 |
| Content-Type | 是（POST/PUT） | application/json |

---

## 一、Project 接口

### 1.1 创建项目

`POST /api/projects`

创建装修项目，自动触发实例化（生成13个Stage Instance + 75个Task Instance）。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 项目名称 |
| house_info | object | 是 | 房屋信息 |
| house_info.community | string | 是 | 小区名称 |
| house_info.building | string | 是 | 楼栋单元 |
| house_info.room_no | string | 是 | 房号 |
| house_info.gross_area | number | 是 | 建筑面积 m² |
| house_info.net_area | number | 是 | 套内面积 m² |
| house_info.layout | string | 是 | 户型，如"三室两厅两卫" |
| house_info.floor | int | 否 | 楼层 |
| house_info.facing | string | 否 | 朝向 |
| house_info.delivery_status | string | 否 | 毛坯/精装改造/二手翻新 |
| renovation_type | string | 是 | full/half/labor_only/self |
| renovation_goal | string | 否 | 装修目标 |
| budget_total | number | 是 | 预算总额 |
| budget_lower | number | 否 | 预算下限 |
| budget_upper | number | 是 | 预算上限 |
| start_date | string | 是 | 开始日期 YYYY-MM-DD |
| expected_end_date | string | 是 | 预计完成日期 YYYY-MM-DD |

**响应 data：**

```json
{
  "id": "uuid-xxx",
  "name": "天府新区XXX小区3栋1单元801装修",
  "status": "preparing",
  "current_stage_instance_id": null,
  "stage_count": 13,
  "task_count": 75,
  "created_at": "2026-08-08T20:00:00+08:00"
}
```

### 1.2 查询项目概览

`GET /api/projects/{project_id}`

**响应 data：**

```json
{
  "id": "uuid-xxx",
  "name": "天府新区XXX小区3栋1单元801装修",
  "house_info": { ... },
  "renovation_type": "half",
  "renovation_goal": "简约实用，控制30万以内",
  "budget_total": 280000,
  "budget_lower": 250000,
  "budget_upper": 320000,
  "status": "in_construction",
  "current_stage": {
    "id": "uuid-stage",
    "name": "水电施工",
    "status": "in_progress"
  },
  "start_date": "2026-09-01",
  "expected_end_date": "2026-12-01",
  "actual_end_date": null,
  "progress": {
    "stage_completed": 3,
    "stage_total": 13,
    "task_completed": 28,
    "task_total": 75,
    "task_in_progress": 2,
    "task_pending_inspection": 1,
    "task_in_rework": 0
  },
  "pending_items": {
    "pending_inspection_count": 1,
    "unclosed_issue_count": 0,
    "over_budget_count": 0
  }
}
```

### 1.3 编辑项目信息

`PUT /api/projects/{project_id}`

**请求体：** 可修改字段（name, house_info, renovation_type, renovation_goal, budget_*, start_date, expected_end_date）

**响应 data：** 更新后的项目信息（同1.2）

### 1.4 更新项目状态

`PATCH /api/projects/{project_id}/status`

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| status | string | 是 | preparing/in_construction/paused/pending_movein/completed |

**响应 data：** 同1.2

### 1.5 查询项目进度统计

`GET /api/projects/{project_id}/progress`

**响应 data：**

```json
{
  "stages": [
    {
      "id": "uuid-s01",
      "name": "收房验房",
      "status": "completed",
      "sort_order": 1,
      "task_total": 7,
      "task_completed": 7,
      "task_skipped": 0
    },
    {
      "id": "uuid-s05",
      "name": "水电施工",
      "status": "in_progress",
      "sort_order": 5,
      "task_total": 7,
      "task_completed": 4,
      "task_skipped": 0
    }
  ],
  "overall": {
    "task_total": 75,
    "task_completed": 28,
    "task_skipped": 2,
    "completion_rate": 0.373
  }
}
```

---

## 二、Stage Instance 接口

### 2.1 查询阶段列表

`GET /api/projects/{project_id}/stages`

**查询参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| status | string | 按状态筛选（可选） |

**响应 data：**

```json
{
  "list": [
    {
      "id": "uuid-s01",
      "template_id": "S01",
      "name": "收房验房",
      "status": "completed",
      "sort_order": 1,
      "planned_start": "2026-09-01",
      "planned_end": "2026-09-03",
      "actual_start": "2026-09-01",
      "actual_end": "2026-09-03",
      "responsible_person": "业主",
      "task_total": 7,
      "task_completed": 7,
      "task_skipped": 0,
      "can_start": true,
      "block_reason": null
    },
    {
      "id": "uuid-s06",
      "template_id": "S06",
      "name": "防水施工",
      "status": "pending",
      "sort_order": 6,
      "planned_start": null,
      "planned_end": null,
      "actual_start": null,
      "actual_end": null,
      "responsible_person": null,
      "task_total": 5,
      "task_completed": 0,
      "task_skipped": 0,
      "can_start": false,
      "block_reason": "前置阶段 S05 水电施工 未完成验收"
    }
  ],
  "total": 13
}
```

> `can_start` 和 `block_reason` 由服务层查询 stage_dependencies 计算得出。

### 2.2 查询阶段详情

`GET /api/stages/{stage_instance_id}`

**响应 data：**

```json
{
  "id": "uuid-s05",
  "project_id": "uuid-xxx",
  "template_id": "S05",
  "name": "水电施工",
  "status": "in_progress",
  "sort_order": 5,
  "planned_start": "2026-09-15",
  "planned_end": "2026-09-25",
  "actual_start": "2026-09-15",
  "actual_end": null,
  "responsible_person": "张师傅",
  "stage_outputs": [],
  "dependencies": [
    {
      "from_stage": "S04 拆改施工",
      "dependency_type": "strong",
      "satisfied": true
    }
  ]
}
```

### 2.3 启动阶段

`POST /api/stages/{stage_instance_id}/start`

校验前置阶段依赖是否满足，满足则将状态从 `pending` 变更为 `in_progress`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| responsible_person | string | 否 | 负责人 |
| planned_start | string | 否 | 计划开始日期 |

**响应 data：** 同2.2（更新后的阶段详情）

**错误码：**

| 错误码 | 说明 |
|--------|------|
| 3002 | 前置阶段未完成，无法启动 |
| 3003 | 阶段状态非法（非pending不可启动） |

### 2.4 完成阶段

`POST /api/stages/{stage_instance_id}/complete`

校验阶段内全部Task为 completed 或 is_skip=true，满足则将状态变更为 `completed`，并更新 project.current_stage_instance_id 指向下一阶段。

**响应 data：** 同2.2

**错误码：**

| 错误码 | 说明 |
|--------|------|
| 3002 | 阶段内存在未完成的任务 |

### 2.5 更新阶段信息

`PUT /api/stages/{stage_instance_id}`

**请求体：** 可修改字段（planned_start, planned_end, responsible_person, stage_outputs）

**响应 data：** 同2.2

---

## 三、Task Instance 接口

### 3.1 查询任务列表

`GET /api/stages/{stage_instance_id}/tasks`

**查询参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| status | string | 按状态筛选（可选） |

**响应 data：**

```json
{
  "list": [
    {
      "id": "uuid-task-001",
      "template_id": "T-S05-006",
      "name": "水管打压测试",
      "status": "pending_inspection",
      "risk_level": "high",
      "importance": "high",
      "is_milestone": false,
      "is_skip": false,
      "responsible_person": "张师傅",
      "planned_start": "2026-09-20",
      "planned_end": "2026-09-20",
      "actual_start": "2026-09-20",
      "actual_end": null,
      "prerequisites_status": {
        "all_satisfied": true,
        "unsatisfied": []
      },
      "checklist_summary": {
        "total": 3,
        "latest_pass": 2,
        "latest_fail": 1
      }
    }
  ],
  "total": 7
}
```

### 3.2 查询任务详情

`GET /api/tasks/{task_instance_id}`

**响应 data：**

```json
{
  "id": "uuid-task-001",
  "project_id": "uuid-xxx",
  "stage_instance_id": "uuid-s05",
  "template_id": "T-S05-006",
  "name": "水管打压测试",
  "status": "pending_inspection",
  "execution_content": "1. 封堵所有水管出水口\n2. 连接打压泵注水排气\n3. 加压至0.8MPa保压30分钟\n4. 业主到场共同验收",
  "acceptance_criteria": "保压30分钟，压降≤0.05MPa，各接头无渗漏",
  "prerequisites": [
    {
      "task_instance_id": "uuid-task-prereq-1",
      "task_name": "水管安装",
      "task_status": "completed",
      "satisfied": true
    }
  ],
  "checklist_templates": [
    {
      "id": "C-S05-006-01",
      "check_name": "压力值",
      "check_method": "打压泵保压30分钟读数",
      "acceptance_standard": "压降≤0.05MPa"
    },
    {
      "id": "C-S05-006-02",
      "check_name": "接头渗漏",
      "check_method": "保压期间目视检查全部接头",
      "acceptance_standard": "无渗漏、无湿润"
    }
  ],
  "knowledge_ids": ["KN-0102", "KN-0103"],
  "risk_level": "high",
  "importance": "high",
  "is_milestone": false,
  "is_skip": false,
  "skip_reason": null,
  "pause_reason": null,
  "responsible_person": "张师傅",
  "planned_start": "2026-09-20",
  "planned_end": "2026-09-20",
  "actual_start": "2026-09-20",
  "actual_end": null,
  "recent_logs": [
    {
      "id": "uuid-log-1",
      "action": "submitted",
      "from_status": "in_progress",
      "to_status": "pending_inspection",
      "content": "打压测试完成，保压30分钟压降0.02MPa",
      "operator": "张师傅",
      "created_at": "2026-09-20T09:35:00+08:00"
    }
  ],
  "related_issues": [
    {
      "id": "uuid-issue-1",
      "title": "水管打压压降超标",
      "status": "closed",
      "severity": "severe"
    }
  ]
}
```

### 3.3 启动任务

`POST /api/tasks/{task_instance_id}/start`

校验前置任务全部完成，满足则状态 `not_started` → `in_progress`，同时 INSERT task_log。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| responsible_person | string | 否 | 负责人 |
| planned_start | string | 否 | 计划开始日期 |
| remark | string | 否 | 启动备注 |

**响应 data：** 同3.2（更新后）

**错误码：**

| 错误码 | 说明 |
|--------|------|
| 3001 | 前置任务未完成 |
| 3003 | 任务状态非法 |

### 3.4 暂停任务

`POST /api/tasks/{task_instance_id}/pause`

状态 `in_progress` → `paused`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| pause_reason | string | 是 | 暂停原因 |

**响应 data：** 同3.2

### 3.5 恢复任务

`POST /api/tasks/{task_instance_id}/resume`

状态 `paused` → `in_progress`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| remark | string | 否 | 恢复备注 |

**响应 data：** 同3.2

### 3.6 提交验收

`POST /api/tasks/{task_instance_id}/submit`

状态 `in_progress` → `pending_inspection`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| execution_summary | string | 是 | 执行说明 |
| photo_refs | string[] | 否 | 照片引用 |

**响应 data：** 同3.2

### 3.7 标记不适用

`POST /api/tasks/{task_instance_id}/skip`

设置 `is_skip=true`，记录原因，不改变status（保持not_started或当前状态）。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| skip_reason | string | 是 | 不适用原因 |

**响应 data：** 同3.2

### 3.8 追加施工记录

`POST /api/tasks/{task_instance_id}/logs`

向 task_logs 追加一条施工记录（不改变任务状态）。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| content | string | 是 | 施工记录描述 |
| photo_refs | string[] | 否 | 照片引用 |
| operator | string | 是 | 操作人 |

**响应 data：**

```json
{
  "id": "uuid-log-new",
  "action": "record_added",
  "content": "弹线定位完成",
  "photo_refs": ["photo-001.jpg"],
  "operator": "张师傅",
  "created_at": "2026-09-15T14:00:00+08:00"
}
```

### 3.9 查询施工日志

`GET /api/tasks/{task_instance_id}/logs`

**响应 data：**

```json
{
  "list": [
    {
      "id": "uuid-log-1",
      "action": "started",
      "from_status": null,
      "to_status": "in_progress",
      "content": "开始施工",
      "photo_refs": [],
      "operator": "张师傅",
      "created_at": "2026-09-20T08:30:00+08:00"
    },
    {
      "id": "uuid-log-2",
      "action": "record_added",
      "from_status": null,
      "to_status": null,
      "content": "弹线定位完成",
      "photo_refs": ["photo-001.jpg"],
      "operator": "张师傅",
      "created_at": "2026-09-20T09:00:00+08:00"
    }
  ],
  "total": 2
}
```

### 3.10 任务从异常整改恢复待验收

`POST /api/tasks/{task_instance_id}/resubmit`

状态 `in_rework` → `pending_inspection`。校验关联Issue全部关闭。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| execution_summary | string | 是 | 整改后执行说明 |
| photo_refs | string[] | 否 | 整改照片 |

**响应 data：** 同3.2

**错误码：**

| 错误码 | 说明 |
|--------|------|
| 3004 | 关联Issue未全部关闭，不可重新提交 |

### 3.11 更新任务信息

`PUT /api/tasks/{task_instance_id}`

可修改 name, execution_content, acceptance_criteria, responsible_person, planned_start, planned_end（均为从模板复制后用户可编辑字段）。

**响应 data：** 同3.2

---

## 四、Checklist Result 接口

### 4.1 查询任务的检查项列表

`GET /api/tasks/{task_instance_id}/checklists`

查询任务关联的检查项模板，同时返回每项的最新轮次检查结果。

**响应 data：**

```json
{
  "list": [
    {
      "checklist_template_id": "C-S05-006-01",
      "check_name": "压力值",
      "check_method": "打压泵保压30分钟读数",
      "acceptance_standard": "压降≤0.05MPa",
      "common_problems": "压降超标",
      "rectification_method": "排查漏点，修补或更换接头",
      "knowledge_id": "KN-0102",
      "latest_result": {
        "check_round": 1,
        "result": "fail",
        "remark": "压降0.12MPa超标",
        "photo_refs": ["photo-fail-001.jpg"],
        "checked_by": "业主",
        "checked_at": "2026-09-20T09:00:00+08:00"
      },
      "history_count": 1
    },
    {
      "checklist_template_id": "C-S05-006-02",
      "check_name": "接头渗漏",
      "check_method": "保压期间目视检查全部接头",
      "acceptance_standard": "无渗漏、无湿润",
      "common_problems": "三通接头微渗",
      "rectification_method": "更换接头重新热熔",
      "knowledge_id": "KN-0103",
      "latest_result": {
        "check_round": 1,
        "result": "fail",
        "remark": "厨房三通接头处有水珠",
        "photo_refs": [],
        "checked_by": "业主",
        "checked_at": "2026-09-20T09:00:00+08:00"
      },
      "history_count": 1
    }
  ],
  "total": 3,
  "task_status": "in_rework",
  "next_check_round": 2
}
```

### 4.2 提交验收检查

`POST /api/tasks/{task_instance_id}/checklists/submit`

一次性提交所有检查项的检查结果，系统自动判定通过/不通过，联动任务状态。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| checked_by | string | 是 | 检查人 |
| results | array | 是 | 检查结果列表 |

results 子结构：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| checklist_template_id | string | 是 | 检查项模板ID |
| result | string | 是 | pass/fail/not_applicable |
| remark | string | 否 | 备注（fail时必填问题描述） |
| photo_refs | string[] | 否 | 照片引用 |

**业务逻辑：**
1. 查询当前 max(check_round) + 1 作为新 check_round
2. 对每个检查项 INSERT checklist_results（追加型）
3. 判定：全部 pass 或 not_applicable → Task → completed
4. 判定：任一 fail → Task → in_rework + 自动创建 Issue + INSERT issue_log

**响应 data：**

```json
{
  "check_round": 2,
  "results": [
    {
      "id": "uuid-cr-1",
      "checklist_template_id": "C-S05-006-01",
      "result": "pass",
      "remark": "压降0.02MPa合格",
      "checked_by": "业主",
      "checked_at": "2026-09-20T16:00:00+08:00"
    },
    {
      "id": "uuid-cr-2",
      "checklist_template_id": "C-S05-006-02",
      "result": "pass",
      "remark": "无渗漏",
      "checked_by": "业主",
      "checked_at": "2026-09-20T16:00:00+08:00"
    }
  ],
  "verification_result": "pass",
  "task_status_changed_to": "completed",
  "issues_created": []
}
```

**不通过时响应 data：**

```json
{
  "check_round": 1,
  "results": [ ... ],
  "verification_result": "fail",
  "task_status_changed_to": "in_rework",
  "issues_created": [
    {
      "id": "uuid-issue-new",
      "title": "水管打压测试验收不通过",
      "description": "检查项 C-S05-006-01 压力值：压降0.12MPa超标",
      "severity": "severe",
      "issue_type": "inspection"
    }
  ]
}
```

### 4.3 查询检查历史

`GET /api/tasks/{task_instance_id}/checklists/history`

**查询参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| checklist_template_id | string | 指定检查项（可选） |

**响应 data：**

```json
{
  "list": [
    {
      "id": "uuid-cr-1",
      "checklist_template_id": "C-S05-006-01",
      "check_name": "压力值",
      "check_round": 1,
      "result": "fail",
      "remark": "压降0.12MPa超标",
      "photo_refs": ["photo-fail-001.jpg"],
      "checked_by": "业主",
      "checked_at": "2026-09-20T09:00:00+08:00"
    },
    {
      "id": "uuid-cr-2",
      "checklist_template_id": "C-S05-006-01",
      "check_name": "压力值",
      "check_round": 2,
      "result": "pass",
      "remark": "压降0.02MPa合格",
      "photo_refs": [],
      "checked_by": "业主",
      "checked_at": "2026-09-20T16:00:00+08:00"
    }
  ],
  "total": 2
}
```

---

## 五、Issue 接口

### 5.1 查询 Issue 列表

`GET /api/projects/{project_id}/issues`

**查询参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| status | string | 按状态筛选（可选） |
| severity | string | 按严重程度筛选（可选） |
| issue_type | string | 按类型筛选（可选） |
| task_instance_id | string | 按关联任务筛选（可选） |

**响应 data：**

```json
{
  "list": [
    {
      "id": "uuid-issue-1",
      "title": "水管打压压降超标",
      "issue_type": "inspection",
      "severity": "severe",
      "status": "closed",
      "task_instance_id": "uuid-task-001",
      "task_name": "水管打压测试",
      "stage_instance_id": "uuid-s05",
      "stage_name": "水电施工",
      "discovered_by": "业主",
      "discovered_at": "2026-09-20T09:00:00+08:00",
      "closed_at": "2026-09-20T16:00:00+08:00"
    }
  ],
  "total": 1
}
```

### 5.2 查询 Issue 详情

`GET /api/issues/{issue_id}`

**响应 data：**

```json
{
  "id": "uuid-issue-1",
  "project_id": "uuid-xxx",
  "title": "水管打压压降超标",
  "description": "S05水电施工阶段，水管打压测试保压30分钟后压降0.12MPa，超过标准0.05MPa。经排查为厨房冷水管三通接头处微渗。",
  "issue_type": "inspection",
  "severity": "severe",
  "status": "closed",
  "close_method": "resolved",
  "close_note": "更换接头后重新打压合格",
  "task_instance_id": "uuid-task-001",
  "task_name": "水管打压测试",
  "stage_instance_id": "uuid-s05",
  "stage_name": "水电施工",
  "material_id": null,
  "rectification_plan": "1.拆除厨房冷水管三通接头\n2.更换接头并重新热熔连接\n3.重新打压测试至压降≤0.05MPa",
  "responsible_person": "张师傅",
  "discovered_by": "业主",
  "discovered_at": "2026-09-20T09:00:00+08:00",
  "closed_at": "2026-09-20T16:00:00+08:00",
  "photo_refs": ["issue-001.jpg", "issue-002.jpg"],
  "logs": [
    {
      "id": "uuid-log-1",
      "from_status": null,
      "to_status": "pending",
      "action": "created",
      "content": "Issue自动创建（验收不通过）",
      "operator": "系统",
      "created_at": "2026-09-20T09:00:00+08:00"
    },
    {
      "id": "uuid-log-2",
      "from_status": "pending",
      "to_status": "in_rework",
      "action": "assigned",
      "content": "整改方案：更换三通接头",
      "operator": "业主",
      "created_at": "2026-09-20T10:00:00+08:00"
    },
    {
      "id": "uuid-log-3",
      "from_status": "in_rework",
      "to_status": "pending_review",
      "action": "submitted_review",
      "content": "已更换接头，重新热熔连接",
      "operator": "张师傅",
      "created_at": "2026-09-20T14:00:00+08:00"
    },
    {
      "id": "uuid-log-4",
      "from_status": "pending_review",
      "to_status": "closed",
      "action": "approved",
      "content": "重新打压测试压降0.02MPa合格",
      "operator": "业主",
      "created_at": "2026-09-20T16:00:00+08:00"
    }
  ]
}
```

### 5.3 手动创建 Issue

`POST /api/projects/{project_id}/issues`

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| title | string | 是 | 问题标题 |
| description | string | 是 | 问题描述 |
| issue_type | string | 是 | inspection/construction/contract/material/legacy |
| severity | string | 是 | urgent/severe/normal/minor |
| task_instance_id | string | 否 | 关联任务（可选） |
| stage_instance_id | string | 否 | 关联阶段（可选） |
| material_id | string | 否 | 关联材料（可选） |
| photo_refs | string[] | 否 | 照片引用 |
| discovered_by | string | 是 | 发现人 |

**响应 data：** 同5.2（新建的Issue详情，含初始log）

### 5.4 指派整改

`POST /api/issues/{issue_id}/assign`

状态 `pending` → `in_rework`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| rectification_plan | string | 是 | 整改方案 |
| responsible_person | string | 是 | 整改负责人 |

**响应 data：** 同5.2

### 5.5 提交复核

`POST /api/issues/{issue_id}/submit-review`

状态 `in_rework` → `pending_review`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| content | string | 是 | 整改记录 |
| photo_refs | string[] | 否 | 整改照片 |
| operator | string | 是 | 操作人 |

**响应 data：** 同5.2

### 5.6 复核关闭

`POST /api/issues/{issue_id}/approve`

状态 `pending_review` → `closed`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| close_note | string | 否 | 关闭说明 |
| operator | string | 是 | 操作人 |

**响应 data：** 同5.2

> 同时检查关联Task的所有Issue是否全部关闭，如全部关闭则提示前端可重新提交验收。

### 5.7 复核驳回

`POST /api/issues/{issue_id}/reject`

状态 `pending_review` → `in_rework`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| content | string | 是 | 驳回原因 |
| operator | string | 是 | 操作人 |

**响应 data：** 同5.2

### 5.8 直接关闭（无法解决/搁置/转质保）

`POST /api/issues/{issue_id}/close`

状态 `pending` → `closed`（不需整改的情况）。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| close_method | string | 是 | unresolvable/shelved/to_warranty |
| close_note | string | 是 | 关闭说明 |
| operator | string | 是 | 操作人 |

**响应 data：** 同5.2

---

## 六、Template 接口

### 6.1 查询阶段模板

`GET /api/templates/stages`

**响应 data：**

```json
{
  "list": [
    {
      "id": "S01",
      "name": "收房验房",
      "description": "确认房屋交付质量",
      "sort_order": 1,
      "task_count": 7
    }
  ],
  "total": 13
}
```

### 6.2 查询任务模板

`GET /api/templates/stages/{stage_template_id}/tasks`

**响应 data：**

```json
{
  "list": [
    {
      "id": "T-S05-006",
      "name": "水管打压测试",
      "risk_level": "high",
      "importance": "high",
      "is_milestone": false,
      "sort_order": 6,
      "checklist_count": 3
    }
  ],
  "total": 7
}
```

---

## 七、Init 接口

### 7.1 导入模板数据

`POST /api/init/templates`

从 data/ 目录的JSON文件导入模板数据到 decor_template Schema。仅在首次部署时调用。

**响应 data：**

```json
{
  "stage_templates": 13,
  "task_templates": 75,
  "checklist_templates": 62,
  "stage_dependencies": 11
}
```

### 7.2 查询模板导入状态

`GET /api/init/status`

**响应 data：**

```json
{
  "templates_imported": true,
  "stage_count": 13,
  "task_count": 75,
  "checklist_count": 62,
  "dependency_count": 11,
  "project_count": 1
}
```

### 7.3 健康检查

`GET /api/health` （免认证）

**响应 data：**

```json
{
  "status": "ok",
  "database": "connected",
  "version": "v1.0"
}
```

---

## 八、接口清单汇总

| 编号 | 方法 | 路径 | 说明 | MVP优先级 |
|------|------|------|------|-----------|
| 1.1 | POST | /api/projects | 创建项目（含实例化） | P0 |
| 1.2 | GET | /api/projects/{id} | 查询项目概览 | P0 |
| 1.3 | PUT | /api/projects/{id} | 编辑项目 | P0 |
| 1.4 | PATCH | /api/projects/{id}/status | 更新项目状态 | P1 |
| 1.5 | GET | /api/projects/{id}/progress | 进度统计 | P0 |
| 2.1 | GET | /api/projects/{id}/stages | 阶段列表 | P0 |
| 2.2 | GET | /api/stages/{id} | 阶段详情 | P0 |
| 2.3 | POST | /api/stages/{id}/start | 启动阶段 | P0 |
| 2.4 | POST | /api/stages/{id}/complete | 完成阶段 | P0 |
| 2.5 | PUT | /api/stages/{id} | 更新阶段 | P1 |
| 3.1 | GET | /api/stages/{id}/tasks | 任务列表 | P0 |
| 3.2 | GET | /api/tasks/{id} | 任务详情 | P0 |
| 3.3 | POST | /api/tasks/{id}/start | 启动任务 | P0 |
| 3.4 | POST | /api/tasks/{id}/pause | 暂停任务 | P0 |
| 3.5 | POST | /api/tasks/{id}/resume | 恢复任务 | P0 |
| 3.6 | POST | /api/tasks/{id}/submit | 提交验收 | P0 |
| 3.7 | POST | /api/tasks/{id}/skip | 标记不适用 | P0 |
| 3.8 | POST | /api/tasks/{id}/logs | 追加施工记录 | P0 |
| 3.9 | GET | /api/tasks/{id}/logs | 查询施工日志 | P0 |
| 3.10 | POST | /api/tasks/{id}/resubmit | 整改后重新提交 | P0 |
| 3.11 | PUT | /api/tasks/{id} | 更新任务 | P1 |
| 4.1 | GET | /api/tasks/{id}/checklists | 检查项列表 | P0 |
| 4.2 | POST | /api/tasks/{id}/checklists/submit | 提交验收检查 | P0 |
| 4.3 | GET | /api/tasks/{id}/checklists/history | 检查历史 | P1 |
| 5.1 | GET | /api/projects/{id}/issues | Issue列表 | P1 |
| 5.2 | GET | /api/issues/{id} | Issue详情 | P1 |
| 5.3 | POST | /api/projects/{id}/issues | 手动创建Issue | P1 |
| 5.4 | POST | /api/issues/{id}/assign | 指派整改 | P1 |
| 5.5 | POST | /api/issues/{id}/submit-review | 提交复核 | P1 |
| 5.6 | POST | /api/issues/{id}/approve | 复核关闭 | P1 |
| 5.7 | POST | /api/issues/{id}/reject | 复核驳回 | P1 |
| 5.8 | POST | /api/issues/{id}/close | 直接关闭 | P1 |
| 6.1 | GET | /api/templates/stages | 阶段模板 | P0 |
| 6.2 | GET | /api/templates/stages/{id}/tasks | 任务模板 | P0 |
| 7.1 | POST | /api/init/templates | 导入模板 | P0 |
| 7.2 | GET | /api/init/status | 初始化状态 | P0 |
| 7.3 | GET | /api/health | 健康检查 | P0 |

**合计：37个接口**（P0: 24个，P1: 13个）

---

> AI生成