-- ============================================================
-- 07_create_expense_records.sql
-- D8.4 费用档案 — expense_records 表
-- Schema：decor_project（生产），本地验证用 hi_zigong
-- 依据：D8 开发任务 — 费用档案模块
-- ============================================================

-- 费用记录表
CREATE TABLE IF NOT EXISTS decor_project.expense_records (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    event_id        UUID REFERENCES decor_project.events(id) ON DELETE SET NULL,       -- 关联事件（可选）
    material_id     UUID REFERENCES decor_project.material_records(id) ON DELETE SET NULL, -- 关联材料（可选）
    category        VARCHAR(50) NOT NULL,          -- 材料费/人工费/设计费/家具费/家电费/其他费用
    name            VARCHAR(200) NOT NULL,          -- 费用名称
    amount          NUMERIC(12,2) NOT NULL,         -- 金额（>=0）
    payment_date    DATE,                           -- 付款日期
    payee           VARCHAR(200),                   -- 付款对象/供应商
    payment_method  VARCHAR(50),                    -- 支付方式：现金/微信/支付宝/银行卡/其他
    status          VARCHAR(20) NOT NULL DEFAULT '待支付', -- 待支付/已支付
    remark          TEXT,                           -- 备注
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

-- 约束：金额 >= 0（执行脚本会检查并添加，避免 IF NOT EXISTS 语法不兼容）
-- ALTER TABLE decor_project.expense_records ADD CONSTRAINT chk_expense_amount CHECK (amount >= 0);

-- 索引
CREATE INDEX IF NOT EXISTS idx_expense_project ON decor_project.expense_records(project_id);
CREATE INDEX IF NOT EXISTS idx_expense_event ON decor_project.expense_records(event_id);
CREATE INDEX IF NOT EXISTS idx_expense_material ON decor_project.expense_records(material_id);
CREATE INDEX IF NOT EXISTS idx_expense_category ON decor_project.expense_records(category);
CREATE INDEX IF NOT EXISTS idx_expense_status ON decor_project.expense_records(status);
CREATE INDEX IF NOT EXISTS idx_expense_payment_date ON decor_project.expense_records(payment_date DESC);

-- 确认
SELECT 'expense_records' AS table_name, 'created' AS status;
