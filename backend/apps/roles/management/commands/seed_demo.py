"""Management command to create local development accounts for each RBAC role."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.permissions.seed import seed_roles_and_permissions
from apps.roles.models import Role

User = get_user_model()

DEMO_USERS = [
    ("superadmin@codementor.local", "superadmin", "Super Admin", "super_admin", True),
    ("admin@codementor.local", "platformadmin", "Platform Admin", "admin", True),
    ("lead@codementor.local", "teamlead", "Team Lead", "team_lead", False),
    ("reviewer@codementor.local", "codereviewer", "Code Reviewer", "code_reviewer", False),
    ("dev@codementor.local", "developer", "Senior Developer", "developer", False),
    ("viewer@codementor.local", "viewer", "Read-Only Viewer", "viewer", False),
]


class Command(BaseCommand):
    help = "Create local development accounts for all 6 RBAC roles (password: CodeMentor!2026)."

    def handle(self, *args, **options):
        seed_roles_and_permissions()
        for email, username, full_name, role_slug, is_staff in DEMO_USERS:
            role = Role.objects.filter(slug=role_slug).first()
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": username,
                    "full_name": full_name,
                    "role": role,
                    "is_verified": True,
                    "is_staff": is_staff,
                    "is_superuser": role_slug == "super_admin",
                },
            )
            if created:
                user.set_password("CodeMentor!2026")
                user.save()
                self.stdout.write(self.style.SUCCESS(f"Created {role_slug}: {email}"))
            else:
                self.stdout.write(f"Exists {role_slug}: {email}")
