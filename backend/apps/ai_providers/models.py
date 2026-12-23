"""AI provider configuration model with encrypted API key storage."""
import uuid

from django.conf import settings
from django.db import models

from codementor.encryption import decrypt_secret, encrypt_secret


class AIProviderConfig(models.Model):
    PROVIDER_TYPES = (
        ("openai", "OpenAI"),
        ("anthropic", "Anthropic"),
        ("gemini", "Google Gemini"),
        ("ollama", "Ollama (Local)"),
        ("openai_compatible", "OpenAI-Compatible"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    provider_type = models.CharField(max_length=32, choices=PROVIDER_TYPES, db_index=True)
    base_url = models.URLField(blank=True, default="")
    api_key_encrypted = models.TextField(blank=True, default="")
    default_model = models.CharField(max_length=120)
    available_models = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    timeout_seconds = models.PositiveIntegerField(default=45)
    max_retries = models.PositiveIntegerField(default=2)
    rate_limit_rpm = models.PositiveIntegerField(default=60)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_ai_provider_configs"
        ordering = ["-is_default", "name"]

    def set_api_key(self, raw_key: str) -> None:
        self.api_key_encrypted = encrypt_secret(raw_key)

    def get_api_key(self) -> str:
        return decrypt_secret(self.api_key_encrypted)

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key_encrypted)

    def save(self, *args, **kwargs):
        if self.is_default:
            AIProviderConfig.objects.filter(is_default=True).exclude(pk=self.pk).update(
                is_default=False
            )
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} ({self.provider_type})"
