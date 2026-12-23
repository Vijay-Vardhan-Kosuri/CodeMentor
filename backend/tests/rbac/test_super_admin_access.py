"""Test Super Admin has full access to roles, AI providers, settings, and audit logs."""


def test_super_admin_full_access(auth_client):
    client, _ = auth_client("super_admin")
    assert client.get("/api/v1/roles/").status_code == 200
    assert client.get("/api/v1/audit-logs/").status_code == 200
    assert client.get("/api/v1/ai-providers/").status_code == 200
    assert client.get("/api/v1/settings/").status_code == 200
