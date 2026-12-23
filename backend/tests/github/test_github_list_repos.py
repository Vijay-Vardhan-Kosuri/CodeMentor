"""Test listing accessible GitHub repositories."""
from unittest.mock import MagicMock, patch

from apps.github_integration.models import GitHubConnection


def test_github_list_repos(auth_client):
    client, user = auth_client("developer")
    conn = GitHubConnection(user=user, github_username="devuser", is_valid=True)
    conn.set_token("ghp_valid")
    conn.save()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = [
        {"id": 1, "full_name": "devuser/api", "name": "api", "private": False, "default_branch": "main", "language": "Python"}
    ]
    with patch("apps.github_integration.urls.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.get.return_value = mock_resp
        resp = client.get("/api/v1/github/repos/")
    assert resp.status_code == 200
    assert resp.data["results"][0]["full_name"] == "devuser/api"
