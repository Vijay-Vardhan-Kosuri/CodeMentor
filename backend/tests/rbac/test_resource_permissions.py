"""Test resource-level permissions grant access to a specific private project."""
from apps.projects.models import Project


def test_resource_level_project_permission(auth_client, make_user):
    sa_client, sa_user = auth_client("super_admin")
    other = make_user("other@res.local", "other_res", role_slug="developer")
    proj = Project.objects.create(name="Secret Project", owner=sa_user, visibility="private")

    other_client, _ = auth_client("developer", email="other@res.local", username="other_res")
    assert other_client.get(f"/api/v1/projects/{proj.id}/").status_code == 404

    grant = sa_client.post(
        "/api/v1/permissions/resource-grants/",
        {
            "user": str(other.id),
            "resource_type": "project",
            "resource_id": str(proj.id),
            "permission_code": "projects.view",
        },
        format="json",
    )
    assert grant.status_code == 201
    assert other_client.get(f"/api/v1/projects/{proj.id}/").status_code == 200
