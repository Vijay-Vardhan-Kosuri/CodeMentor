"""Default system settings seeder."""
from apps.system_settings.models import SystemSetting

DEFAULT_SETTINGS = [
    ("platform.name", "CodeMentor AI", "string", "general", "Platform display name", True),
    ("uploads.max_file_mb", "10", "integer", "uploads", "Maximum single file upload size in MB", True),
    ("uploads.max_archive_mb", "50", "integer", "uploads", "Maximum ZIP archive upload size in MB", True),
    ("ai.default_temperature", "0.2", "string", "ai", "Default LLM sampling temperature", False),
    ("ai.max_context_tokens", "12000", "integer", "ai", "Maximum context tokens per AI request", False),
    ("security.require_email_verification", "False", "boolean", "security", "Require email verification before analysis", False),
    ("security.enable_sandbox_execution", "True", "boolean", "security", "Enable isolated test execution sandbox", False),
]


def seed_default_settings() -> int:
    for key, value, value_type, category, desc, is_public in DEFAULT_SETTINGS:
        SystemSetting.objects.get_or_create(
            key=key,
            defaults={
                "value": value,
                "value_type": value_type,
                "category": category,
                "description": desc,
                "is_public": is_public,
            },
        )
    return len(DEFAULT_SETTINGS)
