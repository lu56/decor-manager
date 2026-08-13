-- ============================================================
-- 04_create_image_asset.sql
-- D8.1 装修图片档案 — image_asset 表
-- Schema：decor_project（复用现有实例 Schema）
-- 依据：D8 开发任务 — 装修数字档案模块
-- ============================================================

-- 图片档案表
CREATE TABLE IF NOT EXISTS decor_project.image_assets (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES decor_project.projects(id) ON DELETE CASCADE,
    stage_id        UUID,                          -- 关联阶段实例（可空）
    task_id         UUID,                          -- 关联任务实例（可空）
    category        VARCHAR(50) NOT NULL,          -- 图片分类（准备/拆改/水电/泥木/油工/安装/验收 等）
    sub_category    VARCHAR(50),                   -- 子分类（如：开槽/布线/水管 等，可空）
    file_name       VARCHAR(255) NOT NULL,         -- 原始文件名
    file_path       VARCHAR(500) NOT NULL,         -- NAS 存储相对路径（相对 decor-data 根）
    file_size       BIGINT,                        -- 文件大小（字节）
    mime_type       VARCHAR(100),                  -- MIME 类型（image/jpeg 等）
    taken_time      TIMESTAMPTZ,                   -- 拍摄时间（可空，由用户填写或 EXIF 提取）
    description     TEXT,                          -- 图片描述（可空）
    tags            JSONB DEFAULT '[]'::jsonb,     -- 标签数组
    created_at      TIMESTAMPTZ DEFAULT now()
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_image_assets_project ON decor_project.image_assets(project_id);
CREATE INDEX IF NOT EXISTS idx_image_assets_stage ON decor_project.image_assets(stage_id);
CREATE INDEX IF NOT EXISTS idx_image_assets_task ON decor_project.image_assets(task_id);
CREATE INDEX IF NOT EXISTS idx_image_assets_category ON decor_project.image_assets(category);
CREATE INDEX IF NOT EXISTS idx_image_assets_created ON decor_project.image_assets(created_at DESC);

-- 确认
SELECT 'image_assets' AS table_name, 'created' AS status;
