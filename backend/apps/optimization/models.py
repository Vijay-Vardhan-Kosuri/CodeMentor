"""Code optimization result model."""
import uuid

from django.conf import settings
from django.db import models


class OptimizationResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="optimizations"
    )
    project_file = models.ForeignKey(
        "projects.ProjectFile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="optimizations",
    )
    language = models.CharField(max_length=40, default="python")
    focus = models.CharField(max_length=60, default="performance_and_readability")
    original_code = models.TextField()
    optimized_code = models.TextField(blank=True, default="")
    time_complexity_before = models.CharField(max_length=60, blank=True, default="")
    time_complexity_after = models.CharField(max_length=60, blank=True, default="")
    space_complexity_before = models.CharField(max_length=60, blank=True, default="")
    space_complexity_after = models.CharField(max_length=60, blank=True, default="")
    recommendations = models.JSONField(default=list, blank=True)
    ai_provider_used = models.CharField(max_length=80, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_optimization_results"
        ordering = ["-created_at"]
