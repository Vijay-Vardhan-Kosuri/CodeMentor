"""Code review submission, comments, and approval workflow models."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class CodeReviewSubmission(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending Review"),
        ("in_review", "In Review"),
        ("approved", "Approved"),
        ("changes_requested", "Changes Requested"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="review_submissions",
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submitted_reviews"
    )
    assigned_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_reviews",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    language = models.CharField(max_length=40, default="python")
    source_code = models.TextField()
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="pending", db_index=True)
    ai_summary = models.TextField(blank=True, default="")
    maintainability_score = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_code_review_submissions"
        ordering = ["-created_at"]


class CodeReviewComment(models.Model):
    SEVERITY_CHOICES = (
        ("info", "Info"),
        ("suggestion", "Suggestion"),
        ("warning", "Warning"),
        ("blocker", "Blocker"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submission = models.ForeignKey(
        CodeReviewSubmission, on_delete=models.CASCADE, related_name="comments"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="review_comments",
    )
    is_ai_generated = models.BooleanField(default=False)
    line_number = models.PositiveIntegerField(default=1)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default="suggestion")
    body = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_code_review_comments"
        ordering = ["line_number", "created_at"]
