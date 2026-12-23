"""In-app notification model."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Notification(models.Model):
    CATEGORIES = (
        ("analysis", "Analysis Complete"),
        ("test_execution", "Test Execution"),
        ("github", "GitHub Integration"),
        ("team_invite", "Team Invitation"),
        ("review", "Code Review"),
        ("security", "Security Alert"),
        ("usage", "Usage Alert"),
        ("admin", "Administrative"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=160)
    message = models.TextField()
    category = models.CharField(max_length=32, choices=CATEGORIES, default="admin", db_index=True)
    link = models.CharField(max_length=255, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "cm_notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read", "created_at"]),
        ]
