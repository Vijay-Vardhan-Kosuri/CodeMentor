"""RBAC Role model supporting system hierarchy and custom roles."""
import uuid

from django.db import models


class Role(models.Model):
    """Represents a system or custom RBAC role with a set of permissions."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True, db_index=True)
    description = models.TextField(blank=True, default="")
    hierarchy_level = models.PositiveIntegerField(
        default=10,
        help_text="Higher values indicate greater authority (Super Admin = 100).",
    )
    is_system_role = models.BooleanField(default=False)
    permissions = models.ManyToManyField(
        "permissions.Permission",
        blank=True,
        related_name="roles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_roles"
        ordering = ["-hierarchy_level", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.slug})"
