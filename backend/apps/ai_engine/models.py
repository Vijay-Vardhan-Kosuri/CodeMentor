"""Prompt templates and AI request logs."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class PromptTemplate(models.Model):
    TASK_TYPES = (
        ("code_analysis", "Code Analysis"),
        ("code_explanation", "Code Explanation"),
        ("debugging", "Debugging"),
        ("optimization", "Code Optimization"),
        ("test_generation", "Unit Test Generation"),
        ("code_review", "Code Review"),
        ("security_analysis", "Security Analysis"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, unique=True)
    task_type = models.CharField(max_length=40, choices=TASK_TYPES, db_index=True)
    version = models.PositiveIntegerField(default=1)
    system_prompt = models.TextField()
    user_prompt_template = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_prompt_templates"
        ordering = ["task_type", "-version"]

    def render_user_prompt(self, **kwargs) -> str:
        prompt = self.user_prompt_template
        for key, value in kwargs.items():
            prompt = prompt.replace(f"{{{{{key}}}}}", str(value))
        return prompt


class AIRequestLog(models.Model):
    STATUS_CHOICES = (
        ("success", "Success"),
        ("failed", "Failed"),
        ("rate_limited", "Rate Limited"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_request_logs",
    )
    provider_name = models.CharField(max_length=80)
    model_name = models.CharField(max_length=120)
    task_type = models.CharField(max_length=40, db_index=True)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="success", db_index=True)
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "cm_ai_request_logs"
        ordering = ["-created_at"]
