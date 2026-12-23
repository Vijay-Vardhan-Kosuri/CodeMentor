"""Test rejecting a debug fix leaves the linked ProjectFile unchanged."""
from apps.debugging.models import DebugSession
from apps.projects.models import Project, ProjectFile


def test_debug_reject_preserves_file(auth_client):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="RejProj", owner=user)
    pf = ProjectFile.objects.create(
        project=proj, file_name="b.py", relative_path="b.py", language="python", content="keep_me()"
    )
    sess = DebugSession.objects.create(
        user=user, project_file=pf, original_code="keep_me()", suggested_code="bad_fix()", status="pending"
    )
    resp = client.post(f"/api/v1/debugging/{sess.id}/reject/")
    assert resp.status_code == 200
    assert resp.data["status"] == "rejected"
    pf.refresh_from_db()
    assert pf.content == "keep_me()"
