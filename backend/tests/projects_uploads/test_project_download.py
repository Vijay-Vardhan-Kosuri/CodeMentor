"""Test downloading a project as a ZIP archive."""
import io
import zipfile

from apps.projects.models import Project, ProjectFile


def test_project_download_zip(auth_client):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="ZipExport", owner=user)
    ProjectFile.objects.create(
        project=proj, file_name="app.py", relative_path="src/app.py", language="python", content="print('hi')"
    )
    resp = client.get(f"/api/v1/projects/{proj.id}/download/")
    assert resp.status_code == 200
    assert resp["Content-Type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resp.content), "r") as zf:
        assert "src/app.py" in zf.namelist()
