-- ============================================================
-- 12_v250_auth_migration.sql
-- V2.5.0 用户认证体系 — users 表 + 业务表 operator 留痕字段
-- Schema：decor_project（生产），本地验证用 hi_zigong
-- 依据：V2.5.0 用户认证与外网访问方案（拍板：双人记账/JWT Cookie/双轨Key/留痕）
-- 幂等设计：所有语句可重复执行
-- ============================================================

-- ------------------------------------------------------------
-- 1. 用户表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS decor_project.users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(50) NOT NULL UNIQUE,
    password_hash   VARCHAR(200) NOT NULL,            -- bcrypt
    display_name    VARCHAR(100),                     -- 显示名（如"陆老师"/"对象"）
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username ON decor_project.users(username);

-- ------------------------------------------------------------
-- 2. 业务表加 operator 留痕字段（幂等 DO 块）
-- ------------------------------------------------------------

-- 2.1 费用项目（V2.4.1 双表模型）
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'decor_project' AND table_name = 'expense_items'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'decor_project' AND table_name = 'expense_items'
          AND column_name = 'operator'
    ) THEN
        ALTER TABLE decor_project.expense_items ADD COLUMN operator VARCHAR(50);
    END IF;
END $$;

-- 2.2 付款流水
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'decor_project' AND table_name = 'expense_payments'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'decor_project' AND table_name = 'expense_payments'
          AND column_name = 'operator'
    ) THEN
        ALTER TABLE decor_project.expense_payments ADD COLUMN operator VARCHAR(50);
    END IF;
END $$;

-- 2.2 事件记录
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'decor_project' AND table_name = 'events'
          AND column_name = 'operator'
    ) THEN
        ALTER TABLE decor_project.events ADD COLUMN operator VARCHAR(50);
    END IF;
END $$;

-- 2.3 问题记录
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'decor_project' AND table_name = 'issues'
          AND column_name = 'operator'
    ) THEN
        ALTER TABLE decor_project.issues ADD COLUMN operator VARCHAR(50);
    END IF;
END $$;

-- 2.4 图片资产
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'decor_project' AND table_name = 'image_assets'
          AND column_name = 'operator'
    ) THEN
        ALTER TABLE decor_project.image_assets ADD COLUMN operator VARCHAR(50);
    END IF;
END $$;

-- 2.5 材料记录
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'decor_project' AND table_name = 'material_records'
          AND column_name = 'operator'
    ) THEN
        ALTER TABLE decor_project.material_records ADD COLUMN operator VARCHAR(50);
    END IF;
END $$;

-- ------------------------------------------------------------
-- 3. 确认
-- ------------------------------------------------------------
SELECT 'users' AS table_name, 'created' AS status;
SELECT table_name, column_name
FROM information_schema.columns
WHERE table_schema = 'decor_project' AND column_name = 'operator'
ORDER BY table_name;
