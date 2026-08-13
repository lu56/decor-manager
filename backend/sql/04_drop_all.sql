-- ============================================================
-- 04_drop_all.sql - 开发环境回滚清理（生产环境禁止执行）
-- 依据：06_开发环境初始化与代码骨架设计.md 5.7
-- ============================================================

DROP TABLE IF EXISTS decor_project.materials CASCADE;
DROP TABLE IF EXISTS decor_project.budget_payments CASCADE;
DROP TABLE IF EXISTS decor_project.budget_items CASCADE;
DROP TABLE IF EXISTS decor_project.issue_logs CASCADE;
DROP TABLE IF EXISTS decor_project.issues CASCADE;
DROP TABLE IF EXISTS decor_project.checklist_results CASCADE;
DROP TABLE IF EXISTS decor_project.task_logs CASCADE;
DROP TABLE IF EXISTS decor_project.task_instances CASCADE;
DROP TABLE IF EXISTS decor_project.stage_instances CASCADE;
DROP TABLE IF EXISTS decor_project.projects CASCADE;

DROP TABLE IF EXISTS decor_template.stage_dependencies CASCADE;
DROP TABLE IF EXISTS decor_template.checklist_templates CASCADE;
DROP TABLE IF EXISTS decor_template.task_templates CASCADE;
DROP TABLE IF EXISTS decor_template.stage_templates CASCADE;

-- 如需删除 Schema（谨慎）
-- DROP SCHEMA IF EXISTS decor_template CASCADE;
-- DROP SCHEMA IF EXISTS decor_project CASCADE;
