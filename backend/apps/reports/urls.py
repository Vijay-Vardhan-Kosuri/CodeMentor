"""Analysis report export (JSON and PDF) and comparison endpoints."""
import io
import json

from django.http import HttpResponse
from django.urls import path
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.code_analysis.models import AnalysisReport
from apps.code_analysis.urls import AnalysisReportSerializer
from apps.permissions.drf_permissions import HasRBACPermission
from apps.projects.urls import get_accessible_projects_queryset


def _get_accessible_report(user, report_id: str) -> AnalysisReport | None:
    qs = AnalysisReport.objects.select_related("project", "created_by").prefetch_related("findings")
    if user.hierarchy_level >= 80:
        return qs.filter(id=report_id).first()
    accessible_projects = get_accessible_projects_queryset(user)
    return qs.filter(id=report_id).filter(
        project__in=accessible_projects
    ).first() or qs.filter(id=report_id, created_by=user).first()


class ExportReportJsonView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "reports.export"

    def get(self, request, report_id):
        report = _get_accessible_report(request.user, report_id)
        if not report:
            return Response({"detail": "Report not found."}, status=status.HTTP_404_NOT_FOUND)
        payload = json.dumps(AnalysisReportSerializer(report).data, indent=2, default=str)
        response = HttpResponse(payload, content_type="application/json")
        response["Content-Disposition"] = f'attachment; filename="report_{report.id}.json"'
        return response


class ExportReportPdfView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "reports.export"

    def get(self, request, report_id):
        report = _get_accessible_report(request.user, report_id)
        if not report:
            return Response({"detail": "Report not found."}, status=status.HTTP_404_NOT_FOUND)

        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        y = height - 50

        p.setFont("Helvetica-Bold", 16)
        p.drawString(50, y, f"CodeMentor AI Analysis Report: {report.title[:55]}")
        y -= 24
        p.setFont("Helvetica", 10)
        p.drawString(50, y, f"Language: {report.language} | Quality Score: {report.quality_score}/100 | Scope: {report.scope}")
        y -= 18
        p.drawString(50, y, f"Generated: {report.created_at.strftime('%Y-%m-%d %H:%M UTC')}")
        y -= 24

        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y, "Summary")
        y -= 16
        p.setFont("Helvetica", 10)
        p.drawString(50, y, report.summary[:100])
        y -= 26

        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y, f"Findings ({report.findings.count()})")
        y -= 18
        p.setFont("Helvetica", 9)

        for finding in report.findings.all()[:40]:
            if y < 80:
                p.showPage()
                y = height - 50
                p.setFont("Helvetica", 9)
            line_text = f"[{finding.severity.upper()}] {finding.file_name}:{finding.line_number} - {finding.title[:70]}"
            p.drawString(50, y, line_text)
            y -= 14

        p.showPage()
        p.save()
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="report_{report.id}.pdf"'
        return response


class CompareReportsView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "reports.view"

    def get(self, request):
        base_id = request.query_params.get("base")
        target_id = request.query_params.get("target")
        if not base_id or not target_id:
            return Response({"detail": "Provide 'base' and 'target' report IDs."}, status=status.HTTP_400_BAD_REQUEST)
        base = _get_accessible_report(request.user, base_id)
        target = _get_accessible_report(request.user, target_id)
        if not base or not target:
            return Response({"detail": "One or both reports not found."}, status=status.HTTP_404_NOT_FOUND)

        base_titles = {f.title for f in base.findings.all()}
        target_titles = {f.title for f in target.findings.all()}
        return Response(
            {
                "base": {"id": str(base.id), "title": base.title, "quality_score": base.quality_score, "findings_count": base.findings.count()},
                "target": {"id": str(target.id), "title": target.title, "quality_score": target.quality_score, "findings_count": target.findings.count()},
                "score_delta": round(target.quality_score - base.quality_score, 2),
                "resolved_issues": sorted(base_titles - target_titles),
                "new_issues": sorted(target_titles - base_titles),
            }
        )


urlpatterns = [
    path("<uuid:report_id>/export/json/", ExportReportJsonView.as_view(), name="report-export-json"),
    path("<uuid:report_id>/export/pdf/", ExportReportPdfView.as_view(), name="report-export-pdf"),
    path("compare/", CompareReportsView.as_view(), name="report-compare"),
]
