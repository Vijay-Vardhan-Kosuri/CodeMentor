"""Management command to seed RBAC roles, permissions, subscription plans, and prompt templates."""
from django.core.management.base import BaseCommand

from apps.permissions.seed import seed_roles_and_permissions


class Command(BaseCommand):
    help = "Seed canonical RBAC roles, permissions, and default platform data."

    def handle(self, *args, **options):
        counts = seed_roles_and_permissions()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {counts['roles']} roles and {counts['permissions']} permissions."
            )
        )
        try:
            from apps.subscriptions.seed import seed_subscription_plans
            plan_count = seed_subscription_plans()
            self.stdout.write(self.style.SUCCESS(f"Seeded {plan_count} subscription plans."))
        except Exception:
            pass
        try:
            from apps.ai_engine.seed import seed_prompt_templates
            prompt_count = seed_prompt_templates()
            self.stdout.write(self.style.SUCCESS(f"Seeded {prompt_count} AI prompt templates."))
        except Exception:
            pass
        try:
            from apps.system_settings.seed import seed_default_settings
            settings_count = seed_default_settings()
            self.stdout.write(self.style.SUCCESS(f"Seeded {settings_count} system settings."))
        except Exception:
            pass
