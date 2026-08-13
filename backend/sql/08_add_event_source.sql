-- ============================================================
-- 08_add_event_source.sql
-- D8.5.1 系统融合 — events 表新增 source/ref_id 字段 + 幂等索引
-- Schema：decor_project（生产），本地验证用 hi_zigong
-- 依据：D8.5 系统融合设计评审报告 — 第四章 4.2/4.4
-- ============================================================

-- ============================================================
-- 1. 新增字段
-- ============================================================

-- source: 事件来源（manual=手动 / auto_checklist=验收自动 / auto_issue=问题自动）
ALTER TABLE decor_project.events
ADD COLUMN IF NOT EXISTS source VARCHAR(30) DEFAULT 'manual';

-- ref_id: 关联业务ID（auto_checklist → checklist_result_id; auto_issue → issue_id）
ALTER TABLE decor_project.events
ADD COLUMN IF NOT EXISTS ref_id UUID;

-- ============================================================
-- 2. 幂等唯一索引（部分唯一索引）
--    同一来源 + 同一 ref_id 只能生成一条事件
-- ============================================================

-- 验收自动事件幂等：同一 ref_id 只允许一条 auto_checklist 事件
CREATE UNIQUE INDEX IF NOT EXISTS idx_events_auto_checklist_ref
ON decor_project.events (ref_id)
WHERE source = 'auto_checklist';

-- 问题自动事件幂等：同一 ref_id 只允许一条 auto_issue 事件
CREATE UNIQUE INDEX IF NOT EXISTS idx_events_auto_issue_ref
ON decor_project.events (ref_id)
WHERE source = 'auto_issue';

-- ============================================================
-- 3. 辅助索引（ref_id 查询用，非唯一）
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_events_ref_id
ON decor_project.events (ref_id)
WHERE ref_id IS NOT NULL;

-- ============================================================
-- 4. 确认
-- ============================================================

SELECT 'events.source' AS column_name, 'added' AS status;
SELECT 'events.ref_id' AS column_name, 'added' AS status;
SELECT 'idx_events_auto_checklist_ref' AS index_name, 'created' AS status;
SELECT 'idx_events_auto_issue_ref' AS index_name, 'created' AS status;
