"""Test revoked GitHub token marks connection invalid and returns 401."""
from unittest.mock import MagicMock, patch

from apps.github_integration.models import GitHubConnection


def test_github_revoked_token_handled(auth_client):
    client, user = auth_client("developer")
    conn = GitHubConnection(user=user, github_username="devuser", is_valid=True)
    conn.set_token("ghp_revoked")
    conn.save()

    mock_resp = MagicMock()
    mock_resp.status_code = 401
    with patch("apps.github_integration.urls.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.get.return_value = mock_resp
        resp = client.get("/api/v1/github/repos/")
    assert resp.status_code == 401
    conn.refresh_from_db()
    assert conn.is_valid is False
