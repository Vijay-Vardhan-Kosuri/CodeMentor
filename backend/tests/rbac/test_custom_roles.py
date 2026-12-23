"""Test Super Admin can create custom roles and assign permissions."""


def test_custom_role_creation(auth_client):
    client, _ = auth_client("super_admin")
    resp = client.post(
        "/api/v1/roles/",
        {
            "name": "Security Auditor",
            "slug": "security_auditor",
            "hierarchy_level": 45,
            "permission_codes": ["security.view", "security.run", "projects.view"],
        },
        format="json",
    )
    assert resp.status_code == 201
    assert "security.run" in resp.data["permissions"]
