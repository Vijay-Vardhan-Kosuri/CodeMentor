"""Test Developer role permissions: allowed projects/analysis, denied user/role management."""


def test_developer_permissions(auth_client):
    client, _ = auth_client("developer")
    assert client.get("/api/v1/projects/").status_code == 200
    assert client.post("/api/v1/projects/", {"name": "DevProj"}, format="json").status_code == 201
    assert client.get("/api/v1/users/").status_code == 403
    assert client.get("/api/v1/audit-logs/").status_code == 403
