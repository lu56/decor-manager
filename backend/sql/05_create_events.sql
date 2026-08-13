-- ============================================================
-- 05_create_events.sql
-- D8.2 装修事件档案 — decor_events 表 + image_assets 增加 event_id
-- Schema：decor_project（生产），本地验证用 hi_zigong
-- 依据：D8 开发任务 — 装修事件档案模块
-- ============================================================

-- 事件表
CREATE TABLE IF NOT EXISTS decor_project.events (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    stage_id        UUID,                          -- 关联阶段实例（可空）
    task_id         UUID,                          -- 关联任务实例（可空）
    event_type      VARCHAR(50) NOT NULL,          -- 施工记录/材料购买/材料收货/验收记录/问题记录/费用记录
    title           VARCHAR(200) NOT NULL,         -- 事件标题
    description     TEXT,                          -- 事件描述（可空）
    event_time      TIMESTAMPTZ NOT NULL DEFAULT now(), -- 事件发生时间
    created_at      TIMESTAMPTZ DEFAULT now()
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_events_project ON decor_project.events(project_id);
CREATE INDEX IF NOT EXISTS idx_events_stage ON decor_project.events(stage_id);
CREATE INDEX IF NOT EXISTS idx_events_task ON decor_project.events(task_id);
CREATE INDEX IF NOT EXISTS idx_events_type ON decor_project.events(event_type);
CREATE INDEX IF NOT EXISTS idx_events_time ON decor_project.events(event_time DESC);

-- image_assets 增加 event_id 列
ALTER TABLE decor_project.image_assets ADD COLUMN IF NOT EXISTS event_id UUID REFERENCES decor_project.events(id) ON DELETE SET NULL;

-- event_id 索引
CREATE INDEX IF NOT EXISTS idx_image_assets_event ON decor_project.image_assets(event_id);

-- 确认
SELECT 'events' AS table_name, 'created' AS status;
SELECT 'image_assets.event_id' AS column_name, 'added' AS status;
