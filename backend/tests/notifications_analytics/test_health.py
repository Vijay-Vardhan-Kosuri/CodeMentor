"""Test health check endpoint."""


def test_health_check(api_client):
    resp = api_client.get("/api/v1/health/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
