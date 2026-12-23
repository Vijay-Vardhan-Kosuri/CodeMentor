"""Test accepting a debug fix updates the linked ProjectFile."""
from apps.debugging.models import DebugSession
from apps.projects.models import Project, ProjectFile


def test_debug_accept_updates_file(auth_client):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="AccProj", owner=user)
    pf = ProjectFile.objects.create(
        project=proj, file_name="a.py", relative_path="a.py", language="python", content="old()"
    )
    sess = DebugSession.objects.create(
        user=user, project_file=pf, original_code="old()", suggested_code="new()", status="pending"
    )
    resp = client.post(f"/api/v1/debugging/{sess.id}/accept/")
    assert resp.status_code == 200
    assert resp.data["status"] == "accepted"
    pf.refresh_from_db()
    assert pf.content == "new()"
