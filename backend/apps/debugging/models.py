"""AI Debugging session model."""
import uuid

from django.conf import settings
from django.db import models


class DebugSession(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending Review"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="debug_sessions"
    )
    project_file = models.ForeignKey(
        "projects.ProjectFile", on_delete=models.SET_NULL, null=True, blank=True, related_name="debug_sessions"
    )
    language = models.CharField(max_length=40, default="python")
    error_message = models.TextField(blank=True, default="")
    original_code = models.TextField()
    root_cause = models.TextField(blank=True, default="")
    error_type = models.CharField(max_length=120, blank=True, default="")
    affected_lines = models.JSONField(default=list, blank=True)
    explanation = models.TextField(blank=True, default="")
    suggested_code = models.TextField(blank=True, default="")
    fix_steps = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    ai_provider_used = models.CharField(max_length=80, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_debug_sessions"
        ordering = ["-created_at"]
