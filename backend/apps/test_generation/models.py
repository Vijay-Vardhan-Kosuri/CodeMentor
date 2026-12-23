"""Generated unit test suite model."""
import uuid

from django.conf import settings
from django.db import models

SUPPORTED_FRAMEWORKS = (
    ("pytest", "Pytest"),
    ("unittest", "unittest"),
    ("junit", "JUnit"),
    ("jest", "Jest"),
    ("vitest", "Vitest"),
    ("nunit", "NUnit"),
    ("go_test", "Go testing"),
)


class GeneratedTestSuite(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="generated_tests"
    )
    project_file = models.ForeignKey(
        "projects.ProjectFile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_tests",
    )
    language = models.CharField(max_length=40, default="python")
    framework = models.CharField(max_length=30, choices=SUPPORTED_FRAMEWORKS, default="pytest")
    source_code = models.TextField()
    test_file_name = models.CharField(max_length=200, default="test_generated.py")
    test_code = models.TextField()
    test_cases = models.JSONField(default=list, blank=True)
    ai_provider_used = models.CharField(max_length=80, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_generated_test_suites"
        ordering = ["-created_at"]
