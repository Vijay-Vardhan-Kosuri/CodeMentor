"""Platform-wide system configuration key-value store."""
import uuid

from django.conf import settings
from django.db import models


class SystemSetting(models.Model):
    VALUE_TYPES = (
        ("string", "String"),
        ("integer", "Integer"),
        ("boolean", "Boolean"),
        ("json", "JSON"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=100, unique=True, db_index=True)
    value = models.TextField(default="")
    value_type = models.CharField(max_length=16, choices=VALUE_TYPES, default="string")
    category = models.CharField(max_length=60, default="general", db_index=True)
    description = models.TextField(blank=True, default="")
    is_public = models.BooleanField(default=False)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_system_settings"
        ordering = ["category", "key"]

    def __str__(self) -> str:
        return f"{self.key}={self.value}"
