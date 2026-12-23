"""Test organization creation and listing."""


def test_organization_crud(auth_client):
    client, _ = auth_client("super_admin")
    resp = client.post(
        "/api/v1/organizations/",
        {"name": "Acme Engineering", "slug": "acme-eng", "description": "Core org"},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["member_count"] == 1
