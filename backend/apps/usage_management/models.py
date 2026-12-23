"""Monthly usage tracking per user."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class MonthlyUsage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="monthly_usage"
    )
    year_month = models.CharField(max_length=7, db_index=True)  # e.g. "2026-12"
    ai_requests_count = models.PositiveIntegerField(default=0)
    tokens_used = models.PositiveIntegerField(default=0)
    files_uploaded_count = models.PositiveIntegerField(default=0)
    storage_bytes_used = models.BigIntegerField(default=0)
    tests_executed_count = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_monthly_usage"
        unique_together = ("user", "year_month")
        ordering = ["-year_month"]

    @classmethod
    def get_current(cls, user):
        ym = timezone.now().strftime("%Y-%m")
        obj, _ = cls.objects.get_or_create(user=user, year_month=ym)
        return obj
