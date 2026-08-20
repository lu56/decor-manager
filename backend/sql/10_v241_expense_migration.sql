-- ============================================================
-- 10_v241_expense_migration.sql
-- V2.4.1 费用档案升级 — expense_records → expense_items + expense_payments
-- Schema：decor_project
-- 基线：V2.3.0（commit cac674a）
-- 依据：V2.4.1 开发影响分析报告 + V2.4.1 数据库迁移执行方案 V2.0 + 上线前技术审查报告
-- P0 修复：P0-1 事务保护 / P0-3 一致性校验视图 / P0-4 payment_date NULL 兜底
-- 执行者：DBA（hi_zigong 用户）
-- ============================================================

BEGIN;

-- ============================================================
-- 0. 环境检查
-- ============================================================

-- 检查 pgcrypto 扩展（gen_random_uuid 依赖）
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 检查 schema 存在（如果不存在则报错终止）
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = 'decor_project') THEN
        RAISE EXCEPTION 'Schema decor_project 不存在，请先执行 01_create_schemas.sql';
    END IF;
END $$;

-- 检查源表存在
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables
                   WHERE table_schema = 'decor_project' AND table_name = 'expense_records') THEN
        RAISE EXCEPTION '源表 decor_project.expense_records 不存在，无法迁移';
    END IF;
END $$;

-- ============================================================
-- 1. 迁移前数据备份 + 快照记录
-- ============================================================

-- 1.1 创建全量备份表（保留旧表全部历史字段）
DROP TABLE IF EXISTS decor_project.expense_records_v241_backup;
CREATE TABLE decor_project.expense_records_v241_backup AS
SELECT * FROM decor_project.expense_records;

-- 1.2 创建迁移日志表（如不存在）
CREATE TABLE IF NOT EXISTS decor_project.migration_log (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    migration_name      VARCHAR(100) NOT NULL,
    before_count        INTEGER,
    before_amount       NUMERIC(12,2),
    after_count         INTEGER,
    after_amount        NUMERIC(12,2),
    after_payments_count INTEGER,
    after_check_passed  BOOLEAN,
    rollback_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT now()
);

-- 1.3 记录迁移前快照
INSERT INTO decor_project.migration_log (migration_name, before_count, before_amount)
SELECT
    'v241_expense_migration',
    COUNT(*),
    COALESCE(SUM(amount), 0)
FROM decor_project.expense_records;

-- ============================================================
-- 2. 创建新表 expense_items
-- ============================================================

CREATE TABLE IF NOT EXISTS decor_project.expense_items (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    event_id        UUID REFERENCES decor_project.events(id) ON DELETE SET NULL,
    material_id     UUID REFERENCES decor_project.material_records(id) ON DELETE SET NULL,
    name            VARCHAR(100),
    category        VARCHAR(50),
    budget_amount   NUMERIC(12,2) NOT NULL DEFAULT 0,
    paid_amount     NUMERIC(12,2) NOT NULL DEFAULT 0,
    refund_amount   NUMERIC(12,2) NOT NULL DEFAULT 0,
    status          VARCHAR(20) NOT NULL DEFAULT '预算中',
    remark          TEXT,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now(),
    CONSTRAINT chk_expense_items_budget CHECK (budget_amount >= 0),
    CONSTRAINT chk_expense_items_paid   CHECK (paid_amount >= 0),
    CONSTRAINT chk_expense_items_refund  CHECK (refund_amount >= 0),
    CONSTRAINT chk_expense_items_refund_le_paid CHECK (refund_amount <= paid_amount)
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_expense_items_project  ON decor_project.expense_items(project_id);
CREATE INDEX IF NOT EXISTS idx_expense_items_event    ON decor_project.expense_items(event_id);
CREATE INDEX IF NOT EXISTS idx_expense_items_material ON decor_project.expense_items(material_id);
CREATE INDEX IF NOT EXISTS idx_expense_items_category ON decor_project.expense_items(category);
CREATE INDEX IF NOT EXISTS idx_expense_items_status   ON decor_project.expense_items(status);

-- ============================================================
-- 3. 数据迁移：expense_records → expense_items
-- ============================================================

-- 迁移规则：
--   amount           → budget_amount
--   status='待支付'  → status='预算中', paid_amount=0
--   status='已支付'  → status='已完成', paid_amount=原amount
--   refund_amount    → 全部为 0
--   payment_date / payment_method 不写入此表（迁移到 expense_payments）
--   id 直接迁移（保持 UUID 不变）

INSERT INTO decor_project.expense_items (
    id, project_id, event_id, material_id,
    name, category,
    budget_amount, paid_amount, refund_amount,
    status, remark,
    created_at, updated_at
)
SELECT
    id,
    project_id,
    event_id,
    material_id,
    name,
    category,
    amount,                                                    -- budget_amount = 原 amount
    CASE WHEN status = '已支付' THEN amount ELSE 0 END,       -- paid_amount
    0,                                                         -- refund_amount（全部为0）
    CASE WHEN status = '已支付' THEN '已完成' ELSE '预算中' END,  -- status 映射
    remark,
    created_at,
    updated_at
FROM decor_project.expense_records;

-- ============================================================
-- 4. 创建新表 expense_payments
-- ============================================================

CREATE TABLE IF NOT EXISTS decor_project.expense_payments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    expense_item_id UUID NOT NULL REFERENCES decor_project.expense_items(id) ON DELETE CASCADE,
    amount          NUMERIC(12,2) NOT NULL,
    payment_phase   VARCHAR(20) NOT NULL DEFAULT '历史付款',
    payment_date    DATE,
    payment_method  VARCHAR(50),
    is_refund       BOOLEAN NOT NULL DEFAULT false,
    remark          TEXT,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now(),
    CONSTRAINT chk_payment_amount CHECK (amount > 0)
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_expense_payments_project ON decor_project.expense_payments(project_id);
CREATE INDEX IF NOT EXISTS idx_expense_payments_item    ON decor_project.expense_payments(expense_item_id);
CREATE INDEX IF NOT EXISTS idx_expense_payments_date    ON decor_project.expense_payments(payment_date DESC);

-- ============================================================
-- 5. 历史付款流水生成（仅 status='已支付' 的记录）
-- ============================================================

-- 迁移规则：
--   每条已支付记录生成一条 expense_payments
--   payment_phase = '历史付款'（不伪造为'全款'）
--   is_refund = false
--   payment_date 使用 COALESCE 兜底（P0-4 修复：禁止 NULL）

INSERT INTO decor_project.expense_payments (
    project_id, expense_item_id, amount, payment_phase,
    payment_date, payment_method, is_refund, remark,
    created_at, updated_at
)
SELECT
    ei.project_id,
    ei.id,                                   -- expense_item_id = expense_items.id（与旧 id 一致）
    ei.paid_amount,                          -- 付款金额 = 已支付金额
    '历史付款',                               -- payment_phase 固定为"历史付款"
    COALESCE(er.payment_date, er.created_at::date),  -- P0-4: 禁止 NULL
    er.payment_method,                       -- 保留原支付方式
    false,                                   -- is_refund = false
    'V2.4.1迁移：从 expense_records 迁移的历史付款',
    er.created_at,
    er.updated_at
FROM decor_project.expense_items ei
JOIN decor_project.expense_records er ON er.id = ei.id
WHERE ei.paid_amount > 0;

-- ============================================================
-- 6. 创建 events 部分唯一索引（防重复，source='expense_payment'）
-- ============================================================

CREATE UNIQUE INDEX IF NOT EXISTS idx_events_expense_payment_ref
ON decor_project.events (source, ref_id)
WHERE source = 'expense_payment';

-- ============================================================
-- 7. 创建一致性校验视图 v_expense_items_check（P0-3 / P1-9）
-- ============================================================

-- 用途：检查 expense_items 的缓存字段 paid_amount/refund_amount
--       是否与 expense_payments 流水表一致
-- 期望：查询结果为 0 行（无不一致记录）

CREATE OR REPLACE VIEW decor_project.v_expense_items_check AS
SELECT
    ei.id,
    ei.name,
    ei.paid_amount   AS cached_paid,
    COALESCE(
        (SELECT SUM(ep.amount) FROM decor_project.expense_payments ep
         WHERE ep.expense_item_id = ei.id AND ep.is_refund = false), 0
    ) AS actual_paid,
    ei.refund_amount AS cached_refund,
    COALESCE(
        (SELECT SUM(ep.amount) FROM decor_project.expense_payments ep
         WHERE ep.expense_item_id = ei.id AND ep.is_refund = true), 0
    ) AS actual_refund
FROM decor_project.expense_items ei
WHERE
    ei.paid_amount != COALESCE(
        (SELECT SUM(ep.amount) FROM decor_project.expense_payments ep
         WHERE ep.expense_item_id = ei.id AND ep.is_refund = false), 0
    )
    OR ei.refund_amount != COALESCE(
        (SELECT SUM(ep.amount) FROM decor_project.expense_payments ep
         WHERE ep.expense_item_id = ei.id AND ep.is_refund = true), 0
    );

-- ============================================================
-- 8. 旧表保护：改名 expense_records → expense_records_v230_backup
-- ============================================================

-- 先删除旧表可能残留的索引名冲突（如已存在同名 backup 表）
-- 注意：ALTER TABLE RENAME 会自动带走索引和外键约束
ALTER TABLE IF EXISTS decor_project.expense_records
    RENAME TO expense_records_v230_backup;

-- ============================================================
-- 9. 迁移校验输出
-- ============================================================

-- 9.1 记录数校验
SELECT '=== 记录数校验 ===' AS section;

SELECT
    '原 expense_records' AS source,
    COUNT(*) AS cnt
FROM decor_project.expense_records_v230_backup
UNION ALL
SELECT
    '新 expense_items',
    COUNT(*)
FROM decor_project.expense_items
UNION ALL
SELECT
    '新 expense_payments',
    COUNT(*)
FROM decor_project.expense_payments;

-- 9.2 金额校验
SELECT '=== 金额校验 ===' AS section;

SELECT
    '原 amount SUM' AS metric,
    COALESCE(SUM(amount), 0) AS val
FROM decor_project.expense_records_v230_backup
UNION ALL
SELECT
    '新 budget_amount SUM',
    COALESCE(SUM(budget_amount), 0)
FROM decor_project.expense_items
UNION ALL
SELECT
    '新 paid_amount SUM',
    COALESCE(SUM(paid_amount), 0)
FROM decor_project.expense_items
UNION ALL
SELECT
    '新 refund_amount SUM',
    COALESCE(SUM(refund_amount), 0)
FROM decor_project.expense_items
UNION ALL
SELECT
    '新 payments 金额 SUM（非退款）',
    COALESCE(SUM(amount), 0)
FROM decor_project.expense_payments
WHERE is_refund = false
UNION ALL
SELECT
    '原 已支付 amount SUM',
    COALESCE(SUM(amount), 0)
FROM decor_project.expense_records_v230_backup
WHERE status = '已支付';

-- 9.3 一致性校验（期望 0 行）
SELECT '=== 一致性校验（期望 0 行）===' AS section;

SELECT COUNT(*) AS inconsistent_count
FROM decor_project.v_expense_items_check;

-- 9.4 付款流水一致性校验
SELECT '=== 付款流水一致性校验 ===' AS section;

SELECT ei.id, ei.name, ei.paid_amount,
       COALESCE(SUM(CASE WHEN ep.is_refund = false THEN ep.amount ELSE 0 END), 0) AS payments_sum
FROM decor_project.expense_items ei
LEFT JOIN decor_project.expense_payments ep ON ep.expense_item_id = ei.id
GROUP BY ei.id, ei.name, ei.paid_amount
HAVING ei.paid_amount != COALESCE(SUM(CASE WHEN ep.is_refund = false THEN ep.amount ELSE 0 END), 0);

-- 9.5 状态映射校验
SELECT '=== 状态分布 ===' AS section;

SELECT status, COUNT(*) AS cnt
FROM decor_project.expense_items
GROUP BY status;

-- ============================================================
-- 10. 写入迁移后校验记录到 migration_log（审计闭环）
-- ============================================================

UPDATE decor_project.migration_log
SET after_count       = sub.ei_count,
    after_amount      = sub.ei_budget_sum,
    after_payments_count = sub.ep_count,
    after_check_passed   = (sub.check_count = 0)
FROM (
    SELECT
        (SELECT COUNT(*) FROM decor_project.expense_items) AS ei_count,
        (SELECT COALESCE(SUM(budget_amount), 0) FROM decor_project.expense_items) AS ei_budget_sum,
        (SELECT COUNT(*) FROM decor_project.expense_payments) AS ep_count,
        (SELECT COUNT(*) FROM decor_project.v_expense_items_check) AS check_count
) sub
WHERE migration_name = 'v241_expense_migration'
  AND after_count IS NULL;

-- ============================================================
-- 11. 迁移完成确认
-- ============================================================

SELECT 'v241_expense_migration' AS migration,
       'completed' AS status,
       now() AS completed_at;

COMMIT;
