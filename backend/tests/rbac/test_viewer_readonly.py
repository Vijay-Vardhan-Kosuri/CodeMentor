"""Test Viewer role cannot perform any write operations."""


def test_viewer_read_only_enforcement(auth_client):
    client, _ = auth_client("viewer")
    assert client.get("/api/v1/projects/").status_code == 200
    assert client.get("/api/v1/analysis/").status_code == 200
    assert client.post("/api/v1/projects/", {"name": "Nope"}, format="json").status_code == 403
    assert client.post("/api/v1/analysis/run/", {"code": "x = 1"}, format="json").status_code == 403
    assert client.post("/api/v1/security/scan/", {"code": "x = 1"}, format="json").status_code == 403
