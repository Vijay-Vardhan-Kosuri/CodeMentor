# RBAC Documentation

Authorization is enforced on every backend API view via `HasRBACPermission`, `require_permission`, and queryset scoping, independent of frontend route/component guards.

## Role Hierarchy
1. **Super Admin (`super_admin`, level 100)**: Full platform authority, custom roles, AI provider configuration, audit logs, system settings.
2. **Admin (`admin`, level 80)**: Regular user management, support resolution, platform analytics; blocked from modifying Super Admins, roles, or audit logs.
3. **Team Lead (`team_lead`, level 60)**: Team management, project assignments, team analytics, code review approval.
4. **Code Reviewer (`code_reviewer`, level 50)**: Inspect submitted code, run security/analysis scans, add review comments, approve or request changes.
5. **Developer (`developer`, level 40)**: Create/upload projects, run AI analysis, explanations, debugging, optimization, unit tests, and GitHub integration.
6. **Viewer (`viewer`, level 10)**: Read-only access to authorized projects, reports, and reviews.

## Privilege Escalation Prevention
- Users cannot assign a role or create a role with `hierarchy_level >= actor.hierarchy_level`.
- System roles (`is_system_role=True`) cannot be deleted.
- Suspended or inactive users are rejected at both login and DRF permission checks.
