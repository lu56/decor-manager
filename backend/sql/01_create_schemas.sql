-- ============================================================
-- 01_create_schemas.sql
-- 创建 Schema 和扩展
-- 执行者：DBA（hi_zigong 用户）
-- 依据：06_开发环境初始化与代码骨架设计.md 5.3
-- ============================================================

-- 创建模板 Schema
CREATE SCHEMA IF NOT EXISTS decor_template;

-- 创建实例 Schema
CREATE SCHEMA IF NOT EXISTS decor_project;

-- 创建 RAG Schema（如不存在）
CREATE SCHEMA IF NOT EXISTS decor_rag;

-- 启用 pgvector 扩展（如未启用）
CREATE EXTENSION IF NOT EXISTS vector;

-- 启用 pgcrypto 扩展（gen_random_uuid 需要）
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 确认
SELECT 'decor_template' AS schema, 'created' AS status
UNION ALL
SELECT 'decor_project', 'created'
UNION ALL
SELECT 'decor_rag', 'exists/created';
