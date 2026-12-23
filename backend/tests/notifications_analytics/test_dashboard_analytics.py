"""Test role-specific dashboard analytics return real database counts."""
from apps.projects.models import Project


def test_dashboard_analytics_by_role(auth_client):
    dev_client, dev = auth_client("developer")
    Project.objects.create(name="CountedProj", owner=dev)
    d_resp = dev_client.get("/api/v1/analytics/dashboard/")
    assert d_resp.status_code == 200
    assert d_resp.data["developer"]["total_projects"] >= 1
    assert "admin" not in d_resp.data

    sa_client, _ = auth_client("super_admin")
    sa_resp = sa_client.get("/api/v1/analytics/dashboard/")
    assert sa_resp.status_code == 200
    assert "admin" in sa_resp.data
    assert "super_admin" in sa_resp.data
