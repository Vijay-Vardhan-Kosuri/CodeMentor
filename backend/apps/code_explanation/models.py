"""Code explanation model."""
import uuid

from django.conf import settings
from django.db import models


class CodeExplanation(models.Model):
    LEVEL_CHOICES = (
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="code_explanations"
    )
    project_file = models.ForeignKey(
        "projects.ProjectFile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="explanations",
    )
    language = models.CharField(max_length=40, default="python")
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default="intermediate")
    source_code = models.TextField()
    overview = models.TextField(blank=True, default="")
    execution_flow = models.JSONField(default=list, blank=True)
    line_explanations = models.JSONField(default=list, blank=True)
    dependencies = models.JSONField(default=list, blank=True)
    concepts = models.JSONField(default=list, blank=True)
    ai_provider_used = models.CharField(max_length=80, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_code_explanations"
        ordering = ["-created_at"]
