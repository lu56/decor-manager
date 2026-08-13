-- ============================================================
-- 06_create_material_records.sql
-- D8.3 材料档案 — material_records 表
-- Schema：decor_project（生产），本地验证用 hi_zigong
-- 依据：D8 开发任务 — 材料档案模块
-- ============================================================

-- 材料记录表
CREATE TABLE IF NOT EXISTS decor_project.material_records (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    event_id        UUID REFERENCES decor_project.events(id) ON DELETE SET NULL,  -- 关联事件（可选）
    category        VARCHAR(50) NOT NULL,          -- 瓷砖/地板/水管/电线/五金/灯具/家具/家电
    name            VARCHAR(200) NOT NULL,          -- 材料名称
    brand           VARCHAR(100),                   -- 品牌
    model           VARCHAR(100),                   -- 型号
    specification   VARCHAR(200),                   -- 规格
    supplier        VARCHAR(200),                   -- 购买渠道/供应商
    unit_price      NUMERIC(12,2),                  -- 单价
    quantity        NUMERIC(12,2),                  -- 数量
    unit            VARCHAR(20),                    -- 单位（片/米/套/桶/个等）
    total_price     NUMERIC(12,2),                  -- 总价（可自动计算或手动填写）
    purchase_date   DATE,                           -- 购买日期
    status          VARCHAR(20) NOT NULL DEFAULT '待购买',  -- 待购买/已购买/已收货/已安装
    remark          TEXT,                           -- 备注
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_material_project ON decor_project.material_records(project_id);
CREATE INDEX IF NOT EXISTS idx_material_event ON decor_project.material_records(event_id);
CREATE INDEX IF NOT EXISTS idx_material_category ON decor_project.material_records(category);
CREATE INDEX IF NOT EXISTS idx_material_status ON decor_project.material_records(status);
CREATE INDEX IF NOT EXISTS idx_material_purchase_date ON decor_project.material_records(purchase_date DESC);

-- 确认
SELECT 'material_records' AS table_name, 'created' AS status;
