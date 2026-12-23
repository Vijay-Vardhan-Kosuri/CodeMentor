"""Analysis report and finding models."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class AnalysisReport(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    )
    SCOPE_CHOICES = (
        ("file", "Single File"),
        ("multi_file", "Multiple Files"),
        ("project", "Full Project"),
        ("snippet", "Code Snippet"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="analysis_reports",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="analysis_reports"
    )
    title = models.CharField(max_length=200)
    scope = models.CharField(max_length=20, choices=SCOPE_CHOICES, default="file")
    language = models.CharField(max_length=40, default="python", db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="completed", db_index=True)
    quality_score = models.FloatField(default=100.0)
    summary = models.TextField(blank=True, default="")
    metrics = models.JSONField(default=dict, blank=True)
    ai_provider_used = models.CharField(max_length=80, blank=True, default="")
    ai_warning = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "cm_analysis_reports"
        ordering = ["-created_at"]


class AnalysisFinding(models.Model):
    SEVERITY_CHOICES = (
        ("critical", "Critical"),
        ("high", "High"),
        ("medium", "Medium"),
        ("low", "Low"),
        ("info", "Info"),
    )
    RESOLUTION_CHOICES = (
        ("open", "Open"),
        ("resolved", "Resolved"),
        ("ignored", "Ignored"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    report = models.ForeignKey(
        AnalysisReport, on_delete=models.CASCADE, related_name="findings"
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    file_name = models.CharField(max_length=300, default="snippet")
    line_number = models.PositiveIntegerField(default=1)
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default="medium", db_index=True)
    category = models.CharField(max_length=64, default="code_quality")
    explanation = models.TextField(blank=True, default="")
    suggested_fix = models.TextField(blank=True, default="")
    confidence = models.FloatField(default=0.85)
    source = models.CharField(max_length=16, default="static")  # static | ai
    resolution_status = models.CharField(
        max_length=16, choices=RESOLUTION_CHOICES, default="open", db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_analysis_findings"
        ordering = ["line_number", "-severity"]
