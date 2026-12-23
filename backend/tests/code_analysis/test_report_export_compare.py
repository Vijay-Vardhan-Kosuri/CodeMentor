"""Test exporting analysis reports as JSON and PDF, and comparing two reports."""
from apps.code_analysis.models import AnalysisReport


def test_report_export_and_compare(auth_client):
    client, user = auth_client("developer")
    r1 = AnalysisReport.objects.create(created_by=user, title="Run 1", quality_score=70.0, summary="S1")
    r2 = AnalysisReport.objects.create(created_by=user, title="Run 2", quality_score=90.0, summary="S2")

    j = client.get(f"/api/v1/reports/{r1.id}/export/json/")
    assert j.status_code == 200
    assert j["Content-Type"] == "application/json"

    p = client.get(f"/api/v1/reports/{r1.id}/export/pdf/")
    assert p.status_code == 200
    assert p["Content-Type"] == "application/pdf"
    assert p.content.startswith(b"%PDF")

    cmp_res = client.get(f"/api/v1/reports/compare/?base={r1.id}&target={r2.id}")
    assert cmp_res.status_code == 200
    assert cmp_res.data["score_delta"] == 20.0
