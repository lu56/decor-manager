-- ============================================================
-- 03_create_indexes.sql
-- 依据：06_开发环境初始化与代码骨架设计.md 5.6
-- ============================================================

-- 模板表索引
CREATE INDEX IF NOT EXISTS idx_task_templates_stage ON decor_template.task_templates(stage_template_id);
CREATE INDEX IF NOT EXISTS idx_checklist_templates_task ON decor_template.checklist_templates(task_template_id);
CREATE INDEX IF NOT EXISTS idx_stage_dependencies_from ON decor_template.stage_dependencies(from_stage_id);
CREATE INDEX IF NOT EXISTS idx_stage_dependencies_to ON decor_template.stage_dependencies(to_stage_id);

-- 实例表索引
CREATE INDEX IF NOT EXISTS idx_stage_instances_project ON decor_project.stage_instances(project_id);
CREATE INDEX IF NOT EXISTS idx_stage_instances_template ON decor_project.stage_instances(template_id);
CREATE INDEX IF NOT EXISTS idx_task_instances_project ON decor_project.task_instances(project_id);
CREATE INDEX IF NOT EXISTS idx_task_instances_stage ON decor_project.task_instances(stage_instance_id);
CREATE INDEX IF NOT EXISTS idx_task_instances_template ON decor_project.task_instances(template_id);
CREATE INDEX IF NOT EXISTS idx_task_instances_status ON decor_project.task_instances(status);
CREATE INDEX IF NOT EXISTS idx_task_logs_task ON decor_project.task_logs(task_instance_id);
CREATE INDEX IF NOT EXISTS idx_checklist_results_task ON decor_project.checklist_results(task_instance_id);
CREATE INDEX IF NOT EXISTS idx_checklist_results_round ON decor_project.checklist_results(task_instance_id, check_round);
CREATE INDEX IF NOT EXISTS idx_issues_project ON decor_project.issues(project_id);
CREATE INDEX IF NOT EXISTS idx_issues_task ON decor_project.issues(task_instance_id);
CREATE INDEX IF NOT EXISTS idx_issues_status ON decor_project.issues(status);
CREATE INDEX IF NOT EXISTS idx_issue_logs_issue ON decor_project.issue_logs(issue_id);
