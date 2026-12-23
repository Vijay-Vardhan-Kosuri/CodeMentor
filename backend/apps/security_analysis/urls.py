"""Dedicated security analysis module with Bandit integration and vulnerability pattern scanning."""
import json
import os
import re
import subprocess
import sys
import tempfile

from django.db import models
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.notifications.services import create_notification
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission
from apps.projects.urls import get_accessible_projects_queryset
from apps.security_analysis.models import SecurityScan

SECRET_PATTERNS = [
    ("Hardcoded AWS Access Key", r"AKIA[0-9A-Z]{16}", "critical", "confirmed"),
    ("Hardcoded Private Key", r"-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----", "critical", "confirmed"),
    ("Hardcoded API/Secret Assignment", r"(?i)(?:api_key|secret_key|password|token)\s*=\s*[\"'][^\"']{8,}[\"']", "high", "potential"),
    ("Possible SQL Injection (f-string/concat)", r"(?i)(?:SELECT|INSERT|UPDATE|DELETE)\s+.*?(?:\{\w+\}|%\s*\(|\+\s*\w+)", "high", "potential"),
    ("Unsafe HTML Injection (innerHTML/dangerouslySetInnerHTML)", r"(?:innerHTML\s*=|dangerouslySetInnerHTML)", "medium", "potential"),
    ("Insecure Debug Mode Enabled", r"(?i)DEBUG\s*=\s*True", "medium", "confirmed"),
]


class SecurityScanSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="project.name", read_only=True, default=None)

    class Meta:
        model = SecurityScan
        fields = [
            "id",
            "project",
            "project_name",
            "title",
            "findings_count",
            "confirmed_count",
            "potential_count",
            "findings",
            "created_at",
        ]


def _run_bandit_on_python(code: str, file_name: str) -> list[dict]:
    findings: list[dict] = []
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(code)
        tmp_path = tmp.name
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "bandit", "-f", "json", "-q", tmp_path],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.stdout.strip():
            data = json.loads(proc.stdout)
            for res in data.get("results", []):
                sev = res.get("issue_severity", "MEDIUM").lower()
                conf = res.get("issue_confidence", "MEDIUM").lower()
                findings.append(
                    {
                        "title": res.get("test_name", "Bandit Security Issue"),
                        "description": res.get("issue_text", ""),
                        "file_name": file_name,
                        "line_number": res.get("line_number", 1),
                        "severity": sev if sev in ("low", "medium", "high") else "medium",
                        "certainty": "confirmed" if conf == "high" else "potential",
                        "scanner": "bandit",
                        "rule_id": res.get("test_id", ""),
                    }
                )
    except Exception:
        pass
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    return findings


def scan_source_security(code: str, file_name: str = "snippet.py", language: str = "python") -> list[dict]:
    findings: list[dict] = []
    if language == "python":
        findings.extend(_run_bandit_on_python(code, file_name))

    for lineno, line in enumerate(code.splitlines(), start=1):
        for title, pattern, severity, certainty in SECRET_PATTERNS:
            if re.search(pattern, line):
                findings.append(
                    {
                        "title": title,
                        "description": f"Detected pattern matching '{title}' at line {lineno}.",
                        "file_name": file_name,
                        "line_number": lineno,
                        "severity": severity,
                        "certainty": certainty,
                        "scanner": "pattern_engine",
                        "rule_id": title.lower().replace(" ", "_"),
                    }
                )
    return findings


class SecurityScanViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SecurityScanSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "security.view"

    def get_queryset(self):
        user = self.request.user
        if user.hierarchy_level >= 80:
            return SecurityScan.objects.select_related("project").all()
        accessible = get_accessible_projects_queryset(user)
        return SecurityScan.objects.select_related("project").filter(
            models.Q(project__in=accessible) | models.Q(created_by=user)
        )

    @action(detail=False, methods=["post"], url_path="scan")
    def run_scan(self, request):
        if not user_has_permission(request.user, "security.run"):
            return Response({"detail": "Missing permission: security.run"}, status=status.HTTP_403_FORBIDDEN)
        project_id = request.data.get("project_id")
        raw_code = request.data.get("code", "")
        language = request.data.get("language", "python")

        findings: list[dict] = []
        project = None
        title = "Security Scan"

        if project_id:
            project = get_accessible_projects_queryset(request.user).filter(id=project_id).first()
            if not project:
                return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
            title = f"Security Scan: {project.name}"
            for pf in project.files.all()[:30]:
                findings.extend(scan_source_security(pf.content, pf.relative_path, pf.language))
        elif raw_code.strip():
            findings.extend(scan_source_security(raw_code, f"snippet.{language}", language))
        else:
            return Response({"detail": "Provide project_id or code."}, status=status.HTTP_400_BAD_REQUEST)

        confirmed = sum(1 for f in findings if f.get("certainty") == "confirmed")
        potential = len(findings) - confirmed

        scan = SecurityScan.objects.create(
            project=project,
            created_by=request.user,
            title=title,
            findings_count=len(findings),
            confirmed_count=confirmed,
            potential_count=potential,
            findings=findings,
        )
        if confirmed > 0:
            create_notification(
                user=request.user,
                title=f"Security alert: {confirmed} confirmed issue(s)",
                message=f"Security scan '{title}' found {confirmed} confirmed and {potential} potential issue(s).",
                category="security",
                link="/security",
            )
        log_audit_event(
            actor=request.user,
            action="security.scan_completed",
            resource_type="security_scan",
            resource_id=str(scan.id),
            metadata={"findings_count": len(findings), "confirmed": confirmed},
        )
        return Response(SecurityScanSerializer(scan).data, status=status.HTTP_201_CREATED)


router = DefaultRouter()
router.register("", SecurityScanViewSet, basename="security-scan")
urlpatterns = [path("", include(router.urls))]
