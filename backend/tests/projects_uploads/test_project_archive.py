"""Test project archive toggle."""
from apps.projects.models import Project


def test_project_archive_toggle(auth_client):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="Old App", owner=user)
    res1 = client.post(f"/api/v1/projects/{proj.id}/archive/")
    assert res1.status_code == 200
    assert res1.data["is_archived"] is True
    res2 = client.post(f"/api/v1/projects/{proj.id}/archive/")
    assert res2.data["is_archived"] is False
