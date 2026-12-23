"""Celery background tasks for asynchronous project analysis."""
from celery import shared_task

from apps.code_analysis.models import AnalysisFinding, AnalysisReport
from apps.code_analysis.static_analyzer import run_static_analysis
from apps.notifications.services import create_notification
from apps.projects.models import Project


@shared_task(name="code_analysis.analyze_project_async")
def analyze_project_async(project_id: str, user_id: str) -> str:
    from django.contrib.auth import get_user_model

    User = get_user_model()
    project = Project.objects.filter(id=project_id).first()
    user = User.objects.filter(id=user_id).first()
    if not project or not user:
        return "skipped"

    findings = []
    for pf in project.files.all()[:50]:
        findings.extend(run_static_analysis(pf.content, pf.relative_path, pf.language))

    penalties = {"critical": 20, "high": 12, "medium": 6, "low": 2, "info": 0}
    score = max(0.0, min(100.0, round(100.0 - sum(penalties.get(f["severity"], 2) for f in findings), 1)))
    report = AnalysisReport.objects.create(
        project=project,
        created_by=user,
        title=f"Async Analysis: {project.name}",
        scope="project",
        language=project.primary_language,
        status="completed",
        quality_score=score,
        summary=f"Background static analysis scanned {project.files.count()} file(s) with {len(findings)} finding(s).",
    )
    AnalysisFinding.objects.bulk_create([AnalysisFinding(report=report, **f) for f in findings])
    create_notification(
        user=user,
        title=f"Background analysis finished: {project.name}",
        message=f"Quality score: {score}/100 ({len(findings)} findings).",
        category="analysis",
        link="/analysis",
    )
    return str(report.id)
