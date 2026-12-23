# Database Schema

CodeMentor AI uses relational MySQL 8.0 (`utf8mb4`, strict mode) with UUID primary keys and indexed foreign keys.

## Key Tables
- `cm_users`, `cm_email_verification_tokens`, `cm_password_reset_tokens`, `cm_login_history`
- `cm_roles`, `cm_permissions`, `cm_resource_permissions`
- `cm_organizations`, `cm_organization_members`, `cm_teams`, `cm_team_memberships`
- `cm_projects`, `cm_project_folders`, `cm_project_files`
- `cm_analysis_reports`, `cm_analysis_findings`
- `cm_code_explanations`, `cm_debug_sessions`, `cm_optimization_results`
- `cm_generated_test_suites`, `cm_test_execution_runs`
- `cm_github_connections`, `cm_github_repositories`
- `cm_code_review_submissions`, `cm_code_review_comments`, `cm_security_scans`
- `cm_ai_provider_configs`, `cm_prompt_templates`, `cm_ai_request_logs`
- `cm_subscription_plans`, `cm_user_subscriptions`, `cm_subscription_history`, `cm_monthly_usage`
- `cm_notifications`, `cm_audit_logs`, `cm_system_settings`, `cm_support_tickets`
