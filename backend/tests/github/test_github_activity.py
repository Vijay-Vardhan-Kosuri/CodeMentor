"""Test fetching repository commits and pull requests."""
from unittest.mock import MagicMock, patch

from apps.github_integration.models import GitHubConnection


def test_github_commits_and_prs(auth_client):
    client, user = auth_client("developer")
    conn = GitHubConnection(user=user, github_username="devuser", is_valid=True)
    conn.set_token("ghp_valid")
    conn.save()

    c_resp = MagicMock(status_code=200)
    c_resp.json.return_value = [
        {"sha": "abcdef1234567", "commit": {"message": "Init", "author": {"name": "Dev", "date": "2026-01-01T00:00:00Z"}}}
    ]
    p_resp = MagicMock(status_code=200)
    p_resp.json.return_value = [
        {"number": 42, "title": "Add auth", "state": "open", "user": {"login": "dev"}, "created_at": "2026-01-01T00:00:00Z"}
    ]
    with patch("apps.github_integration.urls.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.get.side_effect = [c_resp, p_resp]
        resp = client.get("/api/v1/github/repos/devuser/api/activity/")
    assert resp.status_code == 200
    assert resp.data["commits"][0]["sha"] == "abcdef1"
    assert resp.data["pull_requests"][0]["number"] == 42
