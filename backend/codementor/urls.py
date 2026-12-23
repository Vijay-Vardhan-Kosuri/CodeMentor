"""Root URL configuration for CodeMentor AI."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(_request):
    """Lightweight health check endpoint for load balancers and CI."""
    return JsonResponse({"status": "ok", "service": "codementor-ai"})


api_v1_patterns = [
    path("health/", health_check, name="api-health"),
    path("auth/", include("apps.authentication.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("users/", include("apps.users.urls")),
    path("roles/", include("apps.roles.urls")),
    path("permissions/", include("apps.permissions.urls")),
    path("organizations/", include("apps.organizations.urls")),
    path("teams/", include("apps.teams.urls")),
    path("projects/", include("apps.projects.urls")),
    path("uploads/", include("apps.code_uploads.urls")),
    path("parser/", include("apps.code_parser.urls")),
    path("analysis/", include("apps.code_analysis.urls")),
    path("debugging/", include("apps.debugging.urls")),
    path("explanations/", include("apps.code_explanation.urls")),
    path("optimization/", include("apps.optimization.urls")),
    path("test-generation/", include("apps.test_generation.urls")),
    path("test-execution/", include("apps.test_execution.urls")),
    path("github/", include("apps.github_integration.urls")),
    path("reviews/", include("apps.code_review.urls")),
    path("security/", include("apps.security_analysis.urls")),
    path("ai-engine/", include("apps.ai_engine.urls")),
    path("ai-providers/", include("apps.ai_providers.urls")),
    path("usage/", include("apps.usage_management.urls")),
    path("subscriptions/", include("apps.subscriptions.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("reports/", include("apps.reports.urls")),
    path("audit-logs/", include("apps.audit_logs.urls")),
    path("settings/", include("apps.system_settings.urls")),
    path("support/", include("apps.support.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health"),
    path("api/v1/", include(api_v1_patterns)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
