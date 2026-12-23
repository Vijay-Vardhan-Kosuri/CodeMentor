"""Usage tracking, quota enforcement, and usage summary endpoints."""
from django.urls import path
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.subscriptions.models import UserSubscription
from apps.usage_management.models import MonthlyUsage


def get_user_limits(user) -> dict:
    sub = UserSubscription.objects.select_related("plan").filter(user=user).first()
    if sub and sub.plan:
        plan = sub.plan
        return {
            "plan_slug": plan.slug,
            "plan_name": plan.name,
            "monthly_ai_requests_limit": plan.monthly_ai_requests_limit,
            "monthly_tokens_limit": plan.monthly_tokens_limit,
            "max_file_size_mb": plan.max_file_size_mb,
            "max_projects": plan.max_projects,
            "max_github_repos": plan.max_github_repos,
        }
    return {
        "plan_slug": "free",
        "plan_name": "Free",
        "monthly_ai_requests_limit": 100,
        "monthly_tokens_limit": 250000,
        "max_file_size_mb": 5,
        "max_projects": 10,
        "max_github_repos": 3,
    }


def record_ai_usage(user, tokens: int) -> MonthlyUsage:
    usage = MonthlyUsage.get_current(user)
    usage.ai_requests_count += 1
    usage.tokens_used += max(0, int(tokens))
    usage.save(update_fields=["ai_requests_count", "tokens_used", "updated_at"])
    return usage


def check_ai_quota(user) -> tuple[bool, str]:
    if user.hierarchy_level >= 80:
        return True, ""
    limits = get_user_limits(user)
    usage = MonthlyUsage.get_current(user)
    if usage.ai_requests_count >= limits["monthly_ai_requests_limit"]:
        return False, "Monthly AI request quota exceeded for your subscription plan."
    if usage.tokens_used >= limits["monthly_tokens_limit"]:
        return False, "Monthly AI token quota exceeded for your subscription plan."
    return True, ""


class MyUsageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        usage = MonthlyUsage.get_current(request.user)
        limits = get_user_limits(request.user)
        return Response(
            {
                "year_month": usage.year_month,
                "ai_requests_count": usage.ai_requests_count,
                "tokens_used": usage.tokens_used,
                "files_uploaded_count": usage.files_uploaded_count,
                "storage_bytes_used": usage.storage_bytes_used,
                "tests_executed_count": usage.tests_executed_count,
                "limits": limits,
            }
        )


urlpatterns = [
    path("me/", MyUsageView.as_view(), name="usage-me"),
]
