"""Test security scan on a full project creates a security notification when confirmed issues exist."""
from apps.notifications.models import Notification
from apps.projects.models import Project, ProjectFile


def test_security_scan_project_and_notification(auth_client):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="SecProj", owner=user)
    ProjectFile.objects.create(
        project=proj, file_name="cfg.py", relative_path="cfg.py", language="python", content="DEBUG = True\n"
    )
    resp = client.post("/api/v1/security/scan/", {"project_id": str(proj.id)}, format="json")
    assert resp.status_code == 201
    assert resp.data["confirmed_count"] >= 1
    assert Notification.objects.filter(user=user, category="security").exists()
