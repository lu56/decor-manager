-- ============================================================
-- 02_create_tables.sql
-- 创建 14 张表（模板4 + 实例10）
-- 依据：06_开发环境初始化与代码骨架设计.md 5.4/5.5
-- 注意：跨 Schema 外键在 MVP 阶段不设 DDL 约束，由应用层校验
-- ============================================================

-- ============================================================
-- 模板表（decor_template）
-- ============================================================

-- 阶段模板表
CREATE TABLE IF NOT EXISTS decor_template.stage_templates (
    id              VARCHAR(10) PRIMARY KEY,     -- S01~S13
    name            VARCHAR(50) NOT NULL,
    description     TEXT,
    entry_condition TEXT,
    main_outputs    TEXT,
    common_risks    JSONB DEFAULT '[]'::jsonb,
    knowledge_types JSONB DEFAULT '[]'::jsonb,
    sort_order      INTEGER NOT NULL
);

-- 任务模板表
CREATE TABLE IF NOT EXISTS decor_template.task_templates (
    id                      VARCHAR(20) PRIMARY KEY,  -- T-S05-006
    stage_template_id       VARCHAR(10) NOT NULL REFERENCES decor_template.stage_templates(id),
    name                    VARCHAR(100) NOT NULL,
    execution_content       TEXT,
    acceptance_criteria     TEXT,
    prerequisites           JSONB DEFAULT '[]'::jsonb,        -- 前置任务模板ID数组
    checklist_template_ids  JSONB DEFAULT '[]'::jsonb,        -- 关联检查项模板ID数组
    knowledge_ids           JSONB DEFAULT '[]'::jsonb,        -- 知识节点ID数组
    risk_level              VARCHAR(10) DEFAULT 'medium',     -- high/medium/low
    importance              VARCHAR(10) DEFAULT 'medium',     -- high/medium/low
    is_milestone            BOOLEAN DEFAULT FALSE,
    sort_order              INTEGER NOT NULL
);

-- 检查项模板表
CREATE TABLE IF NOT EXISTS decor_template.checklist_templates (
    id                    VARCHAR(30) PRIMARY KEY,   -- C-S05-006-01
    task_template_id      VARCHAR(20) NOT NULL REFERENCES decor_template.task_templates(id),
    check_name            VARCHAR(100) NOT NULL,
    check_method          TEXT,
    acceptance_standard   TEXT,
    common_problems       TEXT,
    rectification_method  TEXT,
    knowledge_id          VARCHAR(20)               -- 单个知识节点ID，可空
);

-- 阶段依赖关系表
CREATE TABLE IF NOT EXISTS decor_template.stage_dependencies (
    id              SERIAL PRIMARY KEY,
    from_stage_id   VARCHAR(10) NOT NULL REFERENCES decor_template.stage_templates(id),
    to_stage_id     VARCHAR(10) NOT NULL REFERENCES decor_template.stage_templates(id),
    dependency_type VARCHAR(20) NOT NULL,           -- strong/inspection/weak
    description     TEXT,
    UNIQUE(from_stage_id, to_stage_id)
);

-- ============================================================
-- 实例表（decor_project）
-- 注意：跨 Schema 外键在 MVP 阶段不设 DDL 约束，由应用层校验
-- ============================================================

-- 项目表
CREATE TABLE IF NOT EXISTS decor_project.projects (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                        VARCHAR(200) NOT NULL,
    house_info                  JSONB NOT NULL,
    renovation_type             VARCHAR(20) NOT NULL,         -- full/half/labor_only/self
    renovation_goal             TEXT,
    budget_total                NUMERIC(10,2),
    budget_lower                NUMERIC(10,2),
    budget_upper                NUMERIC(10,2),
    status                      VARCHAR(20) DEFAULT 'preparing',  -- preparing/in_construction/paused/pending_movein/completed
    current_stage_instance_id   UUID,
    start_date                  DATE,
    expected_end_date           DATE,
    actual_end_date             DATE,
    created_at                  TIMESTAMPTZ DEFAULT now(),
    updated_at                  TIMESTAMPTZ DEFAULT now()
);

-- 阶段实例表
CREATE TABLE IF NOT EXISTS decor_project.stage_instances (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    template_id         VARCHAR(10) NOT NULL,       -- 对应 stage_templates.id
    name                VARCHAR(50) NOT NULL,
    status              VARCHAR(20) DEFAULT 'pending',  -- pending/in_progress/completed
    sort_order          INTEGER NOT NULL,
    planned_start       DATE,
    planned_end         DATE,
    actual_start        DATE,
    actual_end          DATE,
    responsible_person  VARCHAR(50),
    stage_outputs       JSONB DEFAULT '[]'::jsonb,
    created_at          TIMESTAMPTZ DEFAULT now(),
    updated_at          TIMESTAMPTZ DEFAULT now()
);

-- 任务实例表
CREATE TABLE IF NOT EXISTS decor_project.task_instances (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id              UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    stage_instance_id       UUID NOT NULL REFERENCES decor_project.stage_instances(id) ON DELETE CASCADE,
    template_id             VARCHAR(20) NOT NULL,   -- 对应 task_templates.id
    name                    VARCHAR(100) NOT NULL,
    status                  VARCHAR(20) DEFAULT 'not_started',  -- not_started/in_progress/paused/pending_inspection/completed/in_rework
    execution_content       TEXT,
    acceptance_criteria     TEXT,
    checklist_template_ids  JSONB DEFAULT '[]'::jsonb,
    knowledge_ids           JSONB DEFAULT '[]'::jsonb,
    prerequisites           JSONB DEFAULT '[]'::jsonb,  -- 实例ID数组（映射后）
    risk_level              VARCHAR(10) DEFAULT 'medium',
    importance              VARCHAR(10) DEFAULT 'medium',
    is_milestone            BOOLEAN DEFAULT FALSE,
    is_skip                 BOOLEAN DEFAULT FALSE,
    skip_reason             TEXT,
    pause_reason            TEXT,
    responsible_person      VARCHAR(50),
    planned_start           DATE,
    planned_end             DATE,
    actual_start            DATE,
    actual_end              DATE,
    created_at              TIMESTAMPTZ DEFAULT now(),
    updated_at              TIMESTAMPTZ DEFAULT now()
);

-- 施工日志表（追加型：仅INSERT）
CREATE TABLE IF NOT EXISTS decor_project.task_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_instance_id UUID NOT NULL REFERENCES decor_project.task_instances(id) ON DELETE CASCADE,
    action          VARCHAR(30),           -- started/paused/resumed/submitted/completed/rework_started/record_added/skipped
    from_status     VARCHAR(20),
    to_status       VARCHAR(20),
    content         TEXT,
    photo_refs      JSONB DEFAULT '[]'::jsonb,
    operator        VARCHAR(50),
    created_at      TIMESTAMPTZ DEFAULT now()
);

-- 验收检查结果表（追加型：仅INSERT）
CREATE TABLE IF NOT EXISTS decor_project.checklist_results (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_instance_id        UUID NOT NULL REFERENCES decor_project.task_instances(id) ON DELETE CASCADE,
    checklist_template_id   VARCHAR(30) NOT NULL,  -- 对应 checklist_templates.id
    check_round             INTEGER NOT NULL,       -- 验收轮次
    result                  VARCHAR(20) NOT NULL,  -- pass/fail/not_applicable
    remark                  TEXT,
    photo_refs              JSONB DEFAULT '[]'::jsonb,
    checked_by              VARCHAR(50),
    checked_at              TIMESTAMPTZ DEFAULT now()
);

-- 问题表
CREATE TABLE IF NOT EXISTS decor_project.issues (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    title               VARCHAR(200) NOT NULL,
    description         TEXT,
    issue_type          VARCHAR(20) NOT NULL,       -- inspection/construction/contract/material/legacy
    severity            VARCHAR(20) DEFAULT 'normal',  -- urgent/severe/normal/minor
    status              VARCHAR(20) DEFAULT 'pending',  -- pending/in_rework/pending_review/closed
    close_method        VARCHAR(20),                -- resolved/unresolvable/shelved/to_warranty
    close_note          TEXT,
    task_instance_id    UUID,                       -- 关联任务（可空，应用层校验）
    stage_instance_id   UUID,                       -- 关联阶段（可空）
    material_id         UUID,                       -- 关联材料（可空，P2）
    rectification_plan  TEXT,
    responsible_person  VARCHAR(50),
    discovered_by       VARCHAR(50),
    discovered_at       TIMESTAMPTZ DEFAULT now(),
    closed_at           TIMESTAMPTZ,
    photo_refs          JSONB DEFAULT '[]'::jsonb,
    created_at          TIMESTAMPTZ DEFAULT now(),
    updated_at          TIMESTAMPTZ DEFAULT now()
);

-- 问题日志表（追加型：仅INSERT）
CREATE TABLE IF NOT EXISTS decor_project.issue_logs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issue_id    UUID NOT NULL REFERENCES decor_project.issues(id) ON DELETE CASCADE,
    from_status VARCHAR(20),
    to_status   VARCHAR(20),
    action      VARCHAR(30),           -- created/assigned/submitted_review/approved/rejected/closed
    content     TEXT,
    operator    VARCHAR(50),
    created_at  TIMESTAMPTZ DEFAULT now()
);

-- 预算表（P1）
CREATE TABLE IF NOT EXISTS decor_project.budget_items (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    stage_instance_id UUID,             -- 可空（项目级预算无阶段关联）
    category        VARCHAR(50),
    planned_amount  NUMERIC(10,2),
    actual_amount   NUMERIC(10,2) DEFAULT 0,
    remark          TEXT,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

-- 预算支付记录表（追加型：仅INSERT，P1）
CREATE TABLE IF NOT EXISTS decor_project.budget_payments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    budget_item_id  UUID NOT NULL REFERENCES decor_project.budget_items(id) ON DELETE CASCADE,
    amount          NUMERIC(10,2) NOT NULL,
    pay_date        DATE,
    pay_method      VARCHAR(30),
    remark          TEXT,
    created_at      TIMESTAMPTZ DEFAULT now()
);

-- 材料表（P2）
CREATE TABLE IF NOT EXISTS decor_project.materials (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    stage_instance_id   UUID,
    task_instance_id    UUID,
    name                VARCHAR(100) NOT NULL,
    brand               VARCHAR(100),
    model               VARCHAR(100),
    spec                VARCHAR(200),
    quantity            NUMERIC(10,2),
    unit                VARCHAR(20),
    unit_price          NUMERIC(10,2),
    total_price         NUMERIC(10,2),
    purchase_date       DATE,
    supplier            VARCHAR(100),
    status              VARCHAR(20) DEFAULT 'planned',  -- planned/ordered/delivered/installed
    remark              TEXT,
    created_at          TIMESTAMPTZ DEFAULT now(),
    updated_at          TIMESTAMPTZ DEFAULT now()
);
