"""Test private project isolation between two developers."""
from apps.projects.models import Project


def test_private_project_isolation(auth_client, make_user):
    owner_client, owner = auth_client("developer", email="p1@test.local", username="p1")
    other_client, _ = auth_client("developer", email="p2@test.local", username="p2")
    proj = Project.objects.create(name="Private Repo", owner=owner, visibility="private")
    assert owner_client.get(f"/api/v1/projects/{proj.id}/").status_code == 200
    assert other_client.get(f"/api/v1/projects/{proj.id}/").status_code == 404
