"""Subscription plan, user subscription, and subscription history models."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class SubscriptionPlan(models.Model):
    PLAN_SLUGS = (
        ("free", "Free"),
        ("pro", "Pro"),
        ("team", "Team"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=40, unique=True, choices=PLAN_SLUGS)
    monthly_price_usd = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    monthly_ai_requests_limit = models.PositiveIntegerField(default=100)
    monthly_tokens_limit = models.PositiveIntegerField(default=250000)
    max_file_size_mb = models.PositiveIntegerField(default=5)
    max_projects = models.PositiveIntegerField(default=10)
    max_github_repos = models.PositiveIntegerField(default=3)
    features = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_subscription_plans"
        ordering = ["monthly_price_usd"]

    def __str__(self) -> str:
        return f"{self.name} (${self.monthly_price_usd}/mo)"


class UserSubscription(models.Model):
    STATUS_CHOICES = (
        ("active", "Active"),
        ("cancelled", "Cancelled"),
        ("expired", "Expired"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscription"
    )
    plan = models.ForeignKey(
        SubscriptionPlan, on_delete=models.PROTECT, related_name="subscriptions"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    started_at = models.DateTimeField(default=timezone.now)
    renews_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_user_subscriptions"


class SubscriptionHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscription_history"
    )
    previous_plan = models.CharField(max_length=40, blank=True, default="")
    new_plan = models.CharField(max_length=40)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subscription_changes_made",
    )
    reason = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "cm_subscription_history"
        ordering = ["-created_at"]
