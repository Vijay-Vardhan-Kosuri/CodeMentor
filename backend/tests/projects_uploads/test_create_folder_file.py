"""Test creating folders and files manually inside a project."""
from apps.projects.models import Project


def test_create_folder_and_file(auth_client):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="ManualProj", owner=user)
    fld = client.post(f"/api/v1/projects/{proj.id}/create-folder/", {"name": "src", "path": "src"}, format="json")
    assert fld.status_code == 201
    f = client.post(
        f"/api/v1/projects/{proj.id}/create-file/",
        {"file_name": "main.ts", "relative_path": "src/main.ts", "content": "export const x = 1;"},
        format="json",
    )
    assert f.status_code == 201
    assert f.data["language"] == "typescript"
