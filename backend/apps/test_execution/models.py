"""Isolated test execution run model."""
import uuid

from django.conf import settings
from django.db import models


class TestExecutionRun(models.Model):
    STATUS_CHOICES = (
        ("passed", "Passed"),
        ("failed", "Failed"),
        ("error", "Error"),
        ("timeout", "Timed Out"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="test_runs"
    )
    suite = models.ForeignKey(
        "test_generation.GeneratedTestSuite",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="execution_runs",
    )
    framework = models.CharField(max_length=30, default="pytest")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="passed")
    passed_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    duration_ms = models.PositiveIntegerField(default=0)
    stdout = models.TextField(blank=True, default="")
    stderr = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_test_execution_runs"
        ordering = ["-created_at"]
