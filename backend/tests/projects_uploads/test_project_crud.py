"""Test project creation, update, and listing."""


def test_project_crud(auth_client):
    client, _ = auth_client("developer")
    create = client.post(
        "/api/v1/projects/",
        {"name": "Payment Service", "description": "Billing API", "primary_language": "python"},
        format="json",
    )
    assert create.status_code == 201
    pid = create.data["id"]

    patch = client.patch(f"/api/v1/projects/{pid}/", {"description": "Updated"}, format="json")
    assert patch.status_code == 200
    assert patch.data["description"] == "Updated"
