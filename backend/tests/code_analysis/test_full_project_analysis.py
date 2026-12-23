"""Test full project analysis across multiple uploaded files."""
from apps.projects.models import Project, ProjectFile


def test_full_project_analysis(auth_client):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="FullScanProj", owner=user)
    ProjectFile.objects.create(project=proj, file_name="a.py", relative_path="a.py", language="python", content="import os\n")
    ProjectFile.objects.create(project=proj, file_name="b.py", relative_path="b.py", language="python", content="eval('1')\n")

    resp = client.post(
        "/api/v1/analysis/run/",
        {"project_id": str(proj.id), "use_ai": False},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["scope"] == "project"
    assert len(resp.data["findings"]) >= 2
