"""Centralized permission definitions and resource-level access grants."""
import uuid

from django.conf import settings
from django.db import models


class Permission(models.Model):
    """Granular capability permission (e.g., 'projects.create')."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=120)
    module = models.CharField(max_length=60, db_index=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_permissions"
        ordering = ["module", "code"]

    def __str__(self) -> str:
        return self.code


class ResourcePermission(models.Model):
    """Resource-level permission override for a user on a specific project, team, or repo."""

    RESOURCE_TYPES = (
        ("project", "Project"),
        ("team", "Team"),
        ("repository", "Repository"),
        ("review", "Code Review"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resource_permissions",
    )
    resource_type = models.CharField(max_length=32, choices=RESOURCE_TYPES, db_index=True)
    resource_id = models.CharField(max_length=64, db_index=True)
    permission = models.ForeignKey(
        Permission,
        on_delete=models.CASCADE,
        related_name="resource_grants",
    )
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="granted_resource_permissions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_resource_permissions"
        unique_together = ("user", "resource_type", "resource_id", "permission")
        indexes = [
            models.Index(fields=["user", "resource_type", "resource_id"]),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} -> {self.resource_type}:{self.resource_id} ({self.permission.code})"
