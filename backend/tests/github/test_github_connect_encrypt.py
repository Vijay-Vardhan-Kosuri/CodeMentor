"""Test GitHub connection encrypts token at rest and never exposes it in API responses."""
from unittest.mock import MagicMock, patch

from apps.github_integration.models import GitHubConnection


def test_github_connect_encrypts_token(auth_client):
    client, user = auth_client("developer")
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"id": 999, "login": "octocat"}

    with patch("apps.github_integration.urls.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.get.return_value = mock_resp
        resp = client.post("/api/v1/github/connect/", {"access_token": "ghp_secret_12345"}, format="json")
    assert resp.status_code == 200
    assert resp.data["github_username"] == "octocat"
    assert "ghp_secret_12345" not in str(resp.data)

    conn = GitHubConnection.objects.get(user=user)
    assert conn.access_token_encrypted != "ghp_secret_12345"
    assert conn.get_token() == "ghp_secret_12345"
