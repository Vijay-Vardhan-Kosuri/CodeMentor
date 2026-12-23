"""Canonical RBAC permission catalog and role-permission matrix."""
from apps.permissions.models import Permission
from apps.roles.models import Role

PERMISSIONS_CATALOG = [
    # Users & Accounts
    ("users.view", "View Users", "users", "List and inspect user accounts"),
    ("users.manage", "Manage Regular Users", "users", "Create, update, suspend regular users"),
    ("users.delete", "Delete Users", "users", "Permanently delete user accounts"),
    ("roles.view", "View Roles", "roles", "View roles and permission mappings"),
    ("roles.manage", "Manage Roles & Permissions", "roles", "Create/edit roles and assign permissions"),
    # Organizations & Teams
    ("organizations.view", "View Organizations", "organizations", "View organization details"),
    ("organizations.manage", "Manage Organizations", "organizations", "Create and manage organizations"),
    ("teams.view", "View Teams", "teams", "View team rosters and assignments"),
    ("teams.manage", "Manage Teams", "teams", "Create teams, invite members, assign projects"),
    # Projects & Code Uploads
    ("projects.view", "View Projects", "projects", "View authorized projects and source files"),
    ("projects.create", "Create Projects", "projects", "Create projects and upload source code"),
    ("projects.update", "Update Projects", "projects", "Modify project metadata and files"),
    ("projects.delete", "Delete Projects", "projects", "Delete or archive projects"),
    ("projects.download", "Download Projects", "projects", "Download project source archives"),
    # Analysis, Debugging, Explanation, Optimization
    ("analysis.run", "Run Code Analysis", "code_analysis", "Execute static and AI code analysis"),
    ("analysis.view", "View Analysis Results", "code_analysis", "View analysis findings and reports"),
    ("debugging.run", "Run AI Debugging", "debugging", "Analyze stack traces and generate bug fixes"),
    ("explanation.run", "Run Code Explanation", "code_explanation", "Generate line-by-line explanations"),
    ("optimization.run", "Run Code Optimization", "optimization", "Generate performance and refactoring suggestions"),
    # Unit Tests
    ("tests.generate", "Generate Unit Tests", "test_generation", "Generate automated unit tests"),
    ("tests.execute", "Execute Unit Tests", "test_execution", "Run unit tests in isolated sandbox"),
    # GitHub Integration
    ("github.connect", "Connect GitHub", "github_integration", "Link GitHub account and browse repos"),
    ("github.analyze", "Analyze GitHub Repos", "github_integration", "Run analysis on GitHub repos and PRs"),
    # Code Review & Security
    ("reviews.view", "View Code Reviews", "code_review", "View code review submissions and comments"),
    ("reviews.submit", "Submit Code for Review", "code_review", "Submit code or PRs for review"),
    ("reviews.comment", "Add Review Comments", "code_review", "Comment on code review submissions"),
    ("reviews.approve", "Approve/Request Changes", "code_review", "Approve or reject code reviews"),
    ("security.run", "Run Security Scans", "security_analysis", "Execute Bandit/pattern security scans"),
    ("security.view", "View Security Reports", "security_analysis", "View security vulnerability reports"),
    # Reports & Notifications
    ("reports.view", "View Reports", "reports", "View and compare analysis reports"),
    ("reports.export", "Export Reports", "reports", "Export reports as PDF or JSON"),
    ("analytics.view_own", "View Personal Analytics", "analytics", "View developer dashboard metrics"),
    ("analytics.view_team", "View Team Analytics", "analytics", "View team quality metrics"),
    ("analytics.view_platform", "View Platform Analytics", "analytics", "View platform-wide analytics"),
    # AI & System Administration
    ("ai_providers.view", "View AI Providers", "ai_providers", "View configured AI providers"),
    ("ai_providers.configure", "Configure AI Providers", "ai_providers", "Add/edit AI provider keys and models"),
    ("subscriptions.view", "View Subscriptions", "subscriptions", "View plan and usage limits"),
    ("subscriptions.manage", "Manage Subscriptions", "subscriptions", "Configure plans and usage limits"),
    ("audit_logs.view", "View Audit Logs", "audit_logs", "Read immutable audit logs"),
    ("system_settings.view", "View System Settings", "system_settings", "View system configuration"),
    ("system_settings.manage", "Manage System Settings", "system_settings", "Modify system-wide configuration"),
    ("support.create", "Create Support Tickets", "support", "Submit support requests"),
    ("support.manage", "Manage Support Requests", "support", "Respond to and resolve support tickets"),
]

ROLE_DEFINITIONS = [
    {
        "name": "Super Admin",
        "slug": "super_admin",
        "hierarchy_level": 100,
        "is_system_role": True,
        "description": "Highest level of system authority with full platform, RBAC, AI provider, and audit control.",
        "permissions": [code for code, *_ in PERMISSIONS_CATALOG],
    },
    {
        "name": "Admin",
        "slug": "admin",
        "hierarchy_level": 80,
        "is_system_role": True,
        "description": "Platform administrator managing regular users, support requests, and usage analytics.",
        "permissions": [
            "users.view", "users.manage", "roles.view", "organizations.view", "teams.view",
            "projects.view", "analysis.run", "analysis.view", "debugging.run", "explanation.run",
            "optimization.run", "tests.generate", "tests.execute",
            "reports.view", "reports.export",
            "analytics.view_own", "analytics.view_team", "analytics.view_platform",
            "subscriptions.view", "support.create", "support.manage", "system_settings.view",
            "ai_providers.view", "security.view", "reviews.view",
        ],
    },
    {
        "name": "Team Lead",
        "slug": "team_lead",
        "hierarchy_level": 60,
        "is_system_role": True,
        "description": "Leads development teams, assigns projects, reviews team quality metrics and reports.",
        "permissions": [
            "users.view", "organizations.view", "teams.view", "teams.manage",
            "projects.view", "projects.create", "projects.update", "projects.download",
            "analysis.run", "analysis.view", "debugging.run", "explanation.run",
            "optimization.run", "tests.generate", "tests.execute",
            "github.connect", "github.analyze",
            "reviews.view", "reviews.submit", "reviews.comment", "reviews.approve",
            "security.run", "security.view", "reports.view", "reports.export",
            "analytics.view_own", "analytics.view_team", "subscriptions.view", "support.create",
        ],
    },
    {
        "name": "Code Reviewer",
        "slug": "code_reviewer",
        "hierarchy_level": 50,
        "is_system_role": True,
        "description": "Reviews submitted code, identifies security/quality issues, and approves or requests changes.",
        "permissions": [
            "projects.view", "projects.download",
            "analysis.run", "analysis.view", "debugging.run", "explanation.run",
            "optimization.run", "tests.generate", "tests.execute",
            "reviews.view", "reviews.comment", "reviews.approve",
            "security.run", "security.view", "reports.view", "reports.export",
            "analytics.view_own", "subscriptions.view", "support.create",
        ],
    },
    {
        "name": "Developer",
        "slug": "developer",
        "hierarchy_level": 40,
        "is_system_role": True,
        "description": "Uploads source code, runs AI analysis, debugging, optimization, unit tests, and GitHub reviews.",
        "permissions": [
            "teams.view", "projects.view", "projects.create", "projects.update",
            "projects.delete", "projects.download",
            "analysis.run", "analysis.view", "debugging.run", "explanation.run",
            "optimization.run", "tests.generate", "tests.execute",
            "github.connect", "github.analyze",
            "reviews.view", "reviews.submit", "reviews.comment",
            "security.run", "security.view", "reports.view", "reports.export",
            "analytics.view_own", "subscriptions.view", "support.create",
        ],
    },
    {
        "name": "Viewer",
        "slug": "viewer",
        "hierarchy_level": 10,
        "is_system_role": True,
        "description": "Read-only access to authorized projects, analysis reports, and code explanations.",
        "permissions": [
            "projects.view", "analysis.view", "explanation.run", "reports.view",
            "security.view", "reviews.view", "analytics.view_own", "support.create",
        ],
    },
]


def seed_roles_and_permissions() -> dict[str, int]:
    """Idempotently create or update all canonical permissions and system roles."""
    perm_map: dict[str, Permission] = {}
    for code, name, module, description in PERMISSIONS_CATALOG:
        perm, _ = Permission.objects.update_or_create(
            code=code,
            defaults={"name": name, "module": module, "description": description},
        )
        perm_map[code] = perm

    for role_def in ROLE_DEFINITIONS:
        role, _ = Role.objects.update_or_create(
            slug=role_def["slug"],
            defaults={
                "name": role_def["name"],
                "hierarchy_level": role_def["hierarchy_level"],
                "is_system_role": role_def["is_system_role"],
                "description": role_def["description"],
            },
        )
        role.permissions.set([perm_map[c] for c in role_def["permissions"] if c in perm_map])

    return {"permissions": len(perm_map), "roles": len(ROLE_DEFINITIONS)}
