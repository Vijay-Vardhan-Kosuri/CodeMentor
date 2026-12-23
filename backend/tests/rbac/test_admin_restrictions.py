"""Test Admin cannot access restricted Super Admin endpoints (audit logs, role editing, AI config)."""


def test_admin_restricted_from_super_admin_ops(auth_client):
    client, _ = auth_client("admin")
    assert client.get("/api/v1/users/").status_code == 200
    assert client.get("/api/v1/audit-logs/").status_code == 403
    assert client.post("/api/v1/roles/", {"name": "Custom", "slug": "custom", "hierarchy_level": 20}, format="json").status_code == 403
    assert client.post("/api/v1/ai-providers/", {"name": "X", "provider_type": "openai", "default_model": "gpt-4o"}, format="json").status_code == 403
