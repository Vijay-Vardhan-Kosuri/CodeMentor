"""Code analysis orchestration, finding resolution, and report endpoints."""
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.ai_engine.context import build_multi_file_context
from apps.ai_engine.llm_client import (
    AIProviderCallError,
    AIProviderNotConfiguredError,
    AIProviderQuotaError,
    execute_ai_task,
)
from apps.audit_logs.services import log_audit_event
from apps.code_analysis.models import AnalysisFinding, AnalysisReport
from apps.code_analysis.static_analyzer import run_static_analysis
from apps.code_parser.urls import parse_source_code
from apps.notifications.services import create_notification
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission
from apps.projects.models import ProjectFile
from apps.projects.urls import get_accessible_projects_queryset


class AnalysisFindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalysisFinding
        fields = [
            "id",
            "report",
            "title",
            "description",
            "file_name",
            "line_number",
            "severity",
            "category",
            "explanation",
            "suggested_fix",
            "confidence",
            "source",
            "resolution_status",
            "created_at",
        ]
        read_only_fields = ["id", "report", "created_at"]


class AnalysisReportSerializer(serializers.ModelSerializer):
    findings = AnalysisFindingSerializer(many=True, read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True, default=None)
    finding_counts = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisReport
        fields = [
            "id",
            "project",
            "project_name",
            "created_by",
            "title",
            "scope",
            "language",
            "status",
            "quality_score",
            "summary",
            "metrics",
            "ai_provider_used",
            "ai_warning",
            "finding_counts",
            "findings",
            "created_at",
        ]
        read_only_fields = fields

    def get_finding_counts(self, obj: AnalysisReport) -> dict[str, int]:
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0, "total": 0}
        for sev in obj.findings.values_list("severity", flat=True):
            if sev in counts:
                counts[sev] += 1
            counts["total"] += 1
        return counts


def _compute_quality_score(findings: list[dict]) -> float:
    penalties = {"critical": 20, "high": 12, "medium": 6, "low": 2, "info": 0}
    score = 100.0 - sum(penalties.get(f.get("severity", "low"), 2) for f in findings)
    return max(0.0, min(100.0, round(score, 1)))


class AnalysisReportViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AnalysisReportSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "analysis.view"
    filterset_fields = ["project", "language", "status", "scope"]
    search_fields = ["title", "summary"]

    def get_queryset(self):
        user = self.request.user
        qs = AnalysisReport.objects.select_related("project", "created_by").prefetch_related("findings")
        if user.hierarchy_level >= 80:
            return qs
        accessible_projects = get_accessible_projects_queryset(user)
        return qs.filter(project__in=accessible_projects) | qs.filter(created_by=user)

    @action(detail=False, methods=["post"], url_path="run")
    def run_analysis(self, request):
        if not user_has_permission(request.user, "analysis.run"):
            return Response({"detail": "Missing permission: analysis.run"}, status=status.HTTP_403_FORBIDDEN)

        project_id = request.data.get("project_id")
        file_ids = request.data.get("file_ids", [])
        raw_code = request.data.get("code", "")
        language = request.data.get("language", "python")
        use_ai = bool(request.data.get("use_ai", True))
        require_ai = bool(request.data.get("require_ai", False))

        target_files = []
        project = None
        scope = "snippet"
        title = request.data.get("title") or "Code Analysis"

        if project_id:
            project = get_accessible_projects_queryset(request.user).filter(id=project_id).first()
            if not project:
                return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
            qs = project.files.all()
            if file_ids:
                qs = qs.filter(id__in=file_ids)
                scope = "file" if len(file_ids) == 1 else "multi_file"
            else:
                scope = "project"
            target_files = list(qs[:25])
            if not target_files:
                return Response({"detail": "No source files found to analyze."}, status=status.HTTP_400_BAD_REQUEST)
            language = target_files[0].language
            title = request.data.get("title") or f"{project.name} ({scope})"
        elif raw_code.strip():
            target_files = [{"relative_path": request.data.get("file_name", f"snippet.{language}"), "language": language, "content": raw_code}]
        else:
            return Response({"detail": "Provide project_id or source code."}, status=status.HTTP_400_BAD_REQUEST)

        all_findings: list[dict] = []
        parsed_metrics: list[dict] = []
        context_files: list[dict] = []

        for f in target_files:
            fname = f.relative_path if isinstance(f, ProjectFile) else f["relative_path"]
            flang = f.language if isinstance(f, ProjectFile) else f["language"]
            fcontent = f.content if isinstance(f, ProjectFile) else f["content"]
            all_findings.extend(run_static_analysis(fcontent, file_name=fname, language=flang))
            parsed = parse_source_code(fcontent, flang)
            parsed_metrics.append({"file": fname, "lines": parsed["total_lines"], "complexity": parsed["average_complexity"]})
            context_files.append({"path": fname, "content": fcontent})

        ai_provider_used = ""
        ai_warning = ""
        ai_summary = ""
        ai_quality = None

        if use_ai:
            combined_code = build_multi_file_context(context_files, max_total_tokens=9000)
            try:
                ai_resp = execute_ai_task(
                    user=request.user,
                    task_type="code_analysis",
                    variables={
                        "language": language,
                        "file_path": ", ".join(cf["path"] for cf in context_files[:5]),
                        "code": combined_code,
                    },
                )
                ai_provider_used = f"{ai_resp['provider']}:{ai_resp['model']}"
                res = ai_resp.get("result", {})
                ai_summary = res.get("summary", "")
                ai_quality = res.get("quality_score")
                for item in res.get("findings", []):
                    if isinstance(item, dict):
                        all_findings.append(
                            {
                                "title": str(item.get("title", "AI Finding"))[:200],
                                "description": str(item.get("description", "")),
                                "file_name": str(item.get("file_name") or context_files[0]["path"])[:300],
                                "line_number": max(1, int(item.get("line_number") or 1)),
                                "severity": item.get("severity", "medium")
                                if item.get("severity") in ("critical", "high", "medium", "low", "info")
                                else "medium",
                                "category": str(item.get("category", "ai_review"))[:64],
                                "explanation": str(item.get("explanation", "")),
                                "suggested_fix": str(item.get("suggested_fix", "")),
                                "confidence": float(item.get("confidence", 0.85)),
                                "source": "ai",
                            }
                        )
            except AIProviderNotConfiguredError as exc:
                if require_ai:
                    return Response({"code": "ai_provider_not_configured", "detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
                ai_warning = str(exc)
            except AIProviderQuotaError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
            except AIProviderCallError as exc:
                if require_ai:
                    return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
                ai_warning = str(exc)

        quality_score = float(ai_quality) if isinstance(ai_quality, (int, float)) else _compute_quality_score(all_findings)
        summary = ai_summary or f"Static analysis completed across {len(target_files)} file(s) with {len(all_findings)} finding(s)."

        report = AnalysisReport.objects.create(
            project=project,
            created_by=request.user,
            title=title,
            scope=scope,
            language=language,
            status="completed",
            quality_score=quality_score,
            summary=summary,
            metrics={"files_analyzed": len(target_files), "file_metrics": parsed_metrics},
            ai_provider_used=ai_provider_used,
            ai_warning=ai_warning,
        )
        AnalysisFinding.objects.bulk_create(
            [AnalysisFinding(report=report, **f) for f in all_findings]
        )
        create_notification(
            user=request.user,
            title=f"Analysis completed: {report.title}",
            message=f"Quality score: {report.quality_score}/100 ({len(all_findings)} findings).",
            category="analysis",
            link="/analysis",
        )
        log_audit_event(
            actor=request.user,
            action="analysis.completed",
            resource_type="analysis_report",
            resource_id=str(report.id),
            metadata={"findings_count": len(all_findings), "quality_score": quality_score},
        )
        return Response(AnalysisReportSerializer(report).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="findings/(?P<finding_id>[^/.]+)/resolve")
    def update_finding_status(self, request, finding_id=None):
        finding = AnalysisFinding.objects.filter(id=finding_id).first()
        if not finding:
            return Response({"detail": "Finding not found."}, status=status.HTTP_404_NOT_FOUND)
        new_status = request.data.get("resolution_status", "resolved")
        if new_status not in ("open", "resolved", "ignored"):
            return Response({"detail": "Invalid resolution_status."}, status=status.HTTP_400_BAD_REQUEST)
        finding.resolution_status = new_status
        finding.save(update_fields=["resolution_status"])
        return Response(AnalysisFindingSerializer(finding).data)


router = DefaultRouter()
router.register("", AnalysisReportViewSet, basename="analysis-report")
urlpatterns = [path("", include(router.urls))]
