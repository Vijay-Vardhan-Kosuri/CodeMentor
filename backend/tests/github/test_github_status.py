"""Test GitHub status when user has not connected an account."""


def test_github_status_disconnected(auth_client):
    client, _ = auth_client("developer")
    resp = client.get("/api/v1/github/status/")
    assert resp.status_code == 200
    assert resp.data["connected"] is False
