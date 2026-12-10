-- ============================================================
-- 13_v260_payout_migration.sql
-- V2.6.0 支出台账 — 独立子系统（与现有业务表零关联）
-- Schema：写死 decor_project（生产 NAS 用迁移脚本 migrate_v260_payout.py 传 hi_zigong）
-- ============================================================

-- 1. 条目表
CREATE TABLE IF NOT EXISTS decor_project.decor_payout_items (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seq             INT NOT NULL,
    name            VARCHAR(100) NOT NULL,
    total_amount    NUMERIC(12,2) NOT NULL,
    is_estimate     BOOLEAN NOT NULL DEFAULT FALSE,
    remark          TEXT,
    operator        VARCHAR(50),
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

-- 2. 支付记录表
CREATE TABLE IF NOT EXISTS decor_project.decor_payout_records (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    item_id         UUID NOT NULL REFERENCES decor_project.decor_payout_items(id) ON DELETE CASCADE,
    amount          NUMERIC(12,2) NOT NULL,
    payment_date    DATE NOT NULL,
    remark          TEXT,
    operator        VARCHAR(50),
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_payout_records_item ON decor_project.decor_payout_records(item_id);

-- 3. 独立用户表
CREATE TABLE IF NOT EXISTS decor_project.decor_payout_users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(50) NOT NULL UNIQUE,
    password_hash   VARCHAR(200) NOT NULL,
    display_name    VARCHAR(100),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

-- 4. 设置表
CREATE TABLE IF NOT EXISTS decor_project.decor_payout_settings (
    key             VARCHAR(50) PRIMARY KEY,
    value           TEXT NOT NULL,
    updated_at      TIMESTAMPTZ DEFAULT now()
);
INSERT INTO decor_project.decor_payout_settings (key, value)
VALUES ('budget_total', '650000')
ON CONFLICT (key) DO NOTHING;
