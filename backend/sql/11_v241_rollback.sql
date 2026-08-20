-- ============================================================
-- 11_v241_rollback.sql
-- V2.4.1 费用档案升级 — 回滚脚本（恢复 V2.3.0）生产级修订版
-- Schema：decor_project
-- 基线：V2.3.0（commit cac674a）
-- 执行者：DBA（hi_zigong 用户）
--
-- 修订说明（vs 初版）：
--   1. events 删除：改为 ref_id 关联 expense_payments 精确删除，不误删运行期新事件
--   2. 重复回滚保护：expense_records 已存在时报错阻止
--   3. migration_log 不删除，改为 UPDATE 记录回滚状态
--   4. 删除顺序优化：先删 events（需关联 expense_payments）→ 再删表
--   5. 完整恢复校验：count/金额/状态分布一致性比对
-- ============================================================

BEGIN;

-- ============================================================
-- Step 0: 环境检查
-- ============================================================

-- 0.1 重复回滚保护：如果 expense_records 已存在，说明回滚已完成或环境异常
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables
               WHERE table_schema = 'decor_project' AND table_name = 'expense_records') THEN
        RAISE EXCEPTION 'decor_project.expense_records 已存在，请确认是否重复回滚。如确需回滚请先排查环境。';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.tables
                   WHERE table_schema = 'decor_project' AND table_name = 'expense_items') THEN
        RAISE EXCEPTION 'decor_project.expense_items 不存在，无需回滚';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM information_schema.tables
                   WHERE table_schema = 'decor_project' AND table_name = 'expense_records_v230_backup') THEN
        RAISE EXCEPTION '备份表 decor_project.expense_records_v230_backup 不存在，无法恢复';
    END IF;
END $$;

-- ============================================================
-- Step 1: 删除迁移产生的 events（精确删除，不误删运行期新事件）
-- ============================================================

-- 只删除 ref_id 关联到 expense_payments 的付款/退款事件
-- 必须在 DROP expense_payments 之前执行（因为需要关联查询）
-- 运行期间用户手动创建的 source='expense_payment' 事件也会被删除，
-- 但这些事件的 ref_id 一定指向已存在的 expense_payments 记录，
-- 回滚场景下这些流水同样需要清除，所以逻辑正确
DELETE FROM decor_project.events e
USING decor_project.expense_payments ep
WHERE e.ref_id = ep.id
  AND e.source = 'expense_payment';

-- 删除 source='expense' 的孤儿事件（ref_id 指向 expense_items）
-- 必须在 DROP expense_items 之前执行
-- 回滚后 expense_items 表将被删除，这些事件的 ref_id 将变为悬空引用
DELETE FROM decor_project.events e
WHERE e.source = 'expense'
  AND e.ref_id IN (SELECT ei.id FROM decor_project.expense_items ei);

-- ============================================================
-- Step 2: 删除 events 部分唯一索引
-- ============================================================

DROP INDEX IF EXISTS decor_project.idx_events_expense_payment_ref;

-- ============================================================
-- Step 3: 删除一致性校验视图
-- ============================================================

DROP VIEW IF EXISTS decor_project.v_expense_items_check;

-- ============================================================
-- Step 4: 删除 expense_payments 表
-- ============================================================

DROP TABLE IF EXISTS decor_project.expense_payments;

-- ============================================================
-- Step 5: 删除 expense_items 表
-- ============================================================

DROP TABLE IF EXISTS decor_project.expense_items;

-- ============================================================
-- Step 6: 恢复旧表名：expense_records_v230_backup → expense_records
-- ============================================================

ALTER TABLE decor_project.expense_records_v230_backup
    RENAME TO expense_records;

-- 索引随表 RENAME 自动恢复原名：
--   idx_expense_project       → 保持
--   idx_expense_event         → 保持
--   idx_expense_material      → 保持
--   idx_expense_category      → 保持
--   idx_expense_status        → 保持
--   idx_expense_payment_date  → 保持

-- ============================================================
-- Step 7: 更新 migration_log（保留审计记录，不删除）
-- ============================================================

-- rollback_at 字段已在 migration 创建时定义（migration.sql 1.2），无需再 ADD COLUMN
-- 更新迁移记录状态为 rollback
UPDATE decor_project.migration_log
SET rollback_at = now()
WHERE migration_name = 'v241_expense_migration'
  AND rollback_at IS NULL;

-- ============================================================
-- Step 8: 完整回滚验证
-- ============================================================

-- 8.1 expense_records 表恢复验证
SELECT '=== Step 8.1: expense_records 恢复验证 ===' AS section;

SELECT
    CASE WHEN EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'decor_project' AND table_name = 'expense_records'
    ) THEN '✅ expense_records 已恢复' ELSE '❌ expense_records 未恢复' END AS result;

-- 8.2 新表已删除验证
SELECT '=== Step 8.2: 新表删除验证 ===' AS section;

SELECT
    CASE WHEN NOT EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'decor_project' AND table_name = 'expense_items'
    ) THEN '✅ expense_items 已删除' ELSE '❌ expense_items 仍存在' END AS expense_items_status
UNION ALL
SELECT
    CASE WHEN NOT EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'decor_project' AND table_name = 'expense_payments'
    ) THEN '✅ expense_payments 已删除' ELSE '❌ expense_payments 仍存在' END
UNION ALL
SELECT
    CASE WHEN NOT EXISTS (
        SELECT 1 FROM information_schema.views
        WHERE table_schema = 'decor_project' AND table_name = 'v_expense_items_check'
    ) THEN '✅ v_expense_items_check 已删除' ELSE '❌ 视图仍存在' END;

-- 8.3 数据一致性比对：expense_records vs expense_records_v241_backup
SELECT '=== Step 8.3: 数据一致性验证 ===' AS section;

SELECT
    CASE
        WHEN er_cnt = bk_cnt THEN '✅ count 一致 (' || er_cnt || ')'
        ELSE '❌ count 不一致 (expense_records=' || er_cnt || ', backup=' || bk_cnt || ')'
    END AS count_match,
    CASE
        WHEN er_amt = bk_amt THEN '✅ amount SUM 一致 (' || er_amt || ')'
        ELSE '❌ amount SUM 不一致 (expense_records=' || er_amt || ', backup=' || bk_amt || ')'
    END AS amount_match
FROM (
    SELECT
        (SELECT COUNT(*) FROM decor_project.expense_records) AS er_cnt,
        (SELECT COUNT(*) FROM decor_project.expense_records_v241_backup) AS bk_cnt,
        (SELECT COALESCE(SUM(amount), 0) FROM decor_project.expense_records) AS er_amt,
        (SELECT COALESCE(SUM(amount), 0) FROM decor_project.expense_records_v241_backup) AS bk_amt
) v;

-- 8.4 状态分布验证
SELECT '=== Step 8.4: 状态分布 ===' AS section;

SELECT status, COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS amount
FROM decor_project.expense_records
GROUP BY status;

-- ============================================================
-- Step 9: 回滚完成确认
-- ============================================================

SELECT 'v241_expense_rollback' AS migration,
       'completed' AS status,
       now() AS completed_at;

COMMIT;
