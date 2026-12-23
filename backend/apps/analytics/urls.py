"""Role-specific dashboard analytics backed by real database queries."""
from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, Sum
from django.urls import path
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai_engine.models import AIRequestLog
from apps.ai_providers.models import AIProviderConfig
from apps.audit_logs.models import AuditLog
from apps.code_analysis.models import AnalysisFinding, AnalysisReport
from apps.code_review.models import CodeReviewSubmission
from apps.github_integration.models import GitHubRepository
from apps.projects.models import Project, ProjectFile
from apps.projects.urls import get_accessible_projects_queryset
from apps.roles.models import Role
from apps.security_analysis.models import SecurityScan
from apps.support.models import SupportTicket
from apps.teams.models import Team
from apps.test_generation.models import GeneratedTestSuite

User = get_user_model()


class DashboardAnalyticsView(APIView):
    """Return role-appropriate analytics computed from live database records."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        role_slug = user.role_slug
        accessible_projects = get_accessible_projects_queryset(user)

        # Common developer metrics
        total_projects = accessible_projects.count()
        total_files = ProjectFile.objects.filter(project__in=accessible_projects).count()
        user_reports = AnalysisReport.objects.filter(project__in=accessible_projects) | AnalysisReport.objects.filter(created_by=user)
        user_reports = user_reports.distinct()
        findings_qs = AnalysisFinding.objects.filter(report__in=user_reports)
        total_issues = findings_qs.count()
        critical_issues = findings_qs.filter(severity="critical").count()
        generated_tests_count = GeneratedTestSuite.objects.filter(user=user).count()
        github_repos_count = GitHubRepository.objects.filter(user=user).count()

        recent_analyses = [
            {
                "id": str(r.id),
                "title": r.title,
                "language": r.language,
                "quality_score": r.quality_score,
                "created_at": r.created_at,
            }
            for r in user_reports[:6]
        ]

        quality_trends = [
            {
                "label": r.created_at.strftime("%b %d"),
                "score": r.quality_score,
            }
            for r in reversed(list(user_reports[:10]))
        ]

        severity_breakdown = list(
            findings_qs.values("severity").annotate(count=Count("id")).order_by("severity")
        )

        payload = {
            "role": role_slug,
            "developer": {
                "total_projects": total_projects,
                "total_analyzed_files": total_files,
                "total_issues": total_issues,
                "critical_issues": critical_issues,
                "generated_unit_tests": generated_tests_count,
                "github_repos_count": github_repos_count,
                "recent_analyses": recent_analyses,
                "quality_trends": quality_trends,
                "severity_breakdown": severity_breakdown,
            },
        }

        # Team Lead metrics
        if user.hierarchy_level >= 60:
            teams = Team.objects.filter(lead=user) if user.hierarchy_level < 80 else Team.objects.all()
            team_projects = Project.objects.filter(team__in=teams)
            avg_score = (
                AnalysisReport.objects.filter(project__in=team_projects).aggregate(avg=Avg("quality_score"))["avg"]
                or 0.0
            )
            payload["team_lead"] = {
                "teams_count": teams.count(),
                "team_members_count": sum(t.memberships.count() for t in teams),
                "assigned_projects_count": team_projects.count(),
                "average_quality_score": round(avg_score, 1),
                "pending_reviews_count": CodeReviewSubmission.objects.filter(
                    status__in=["pending", "in_review"]
                ).count(),
            }

        # Admin metrics
        if user.hierarchy_level >= 80:
            payload["admin"] = {
                "total_users": User.objects.count(),
                "active_users": User.objects.filter(is_active=True, is_suspended=False).count(),
                "suspended_users": User.objects.filter(is_suspended=True).count(),
                "total_projects": Project.objects.count(),
                "total_ai_requests": AIRequestLog.objects.count(),
                "failed_ai_requests": AIRequestLog.objects.filter(status="failed").count(),
                "open_support_tickets": SupportTicket.objects.filter(
                    status__in=["open", "in_progress"]
                ).count(),
            }

        # Super Admin metrics
        if role_slug == "super_admin" or user.is_superuser:
            total_tokens = AIRequestLog.objects.aggregate(total=Sum("total_tokens"))["total"] or 0
            role_distribution = list(
                Role.objects.annotate(user_count=Count("users")).values("name", "slug", "user_count")
            )
            payload["super_admin"] = {
                "active_ai_providers": AIProviderConfig.objects.filter(is_active=True).count(),
                "total_tokens_consumed": total_tokens,
                "total_security_scans": SecurityScan.objects.count(),
                "recent_audit_events": AuditLog.objects.count(),
                "role_distribution": role_distribution,
            }

        return Response(payload)


urlpatterns = [
    path("dashboard/", DashboardAnalyticsView.as_view(), name="analytics-dashboard"),
]
