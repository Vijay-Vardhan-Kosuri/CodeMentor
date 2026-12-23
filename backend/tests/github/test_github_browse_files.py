"""Test browsing repository file tree."""
from unittest.mock import MagicMock, patch

from apps.github_integration.models import GitHubConnection


def test_github_browse_repo_files(auth_client):
    client, user = auth_client("developer")
    conn = GitHubConnection(user=user, github_username="devuser", is_valid=True)
    conn.set_token("ghp_valid")
    conn.save()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "tree": [
            {"type": "blob", "path": "src/main.py", "size": 120},
            {"type": "tree", "path": "src", "size": 0},
        ]
    }
    with patch("apps.github_integration.urls.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.get.return_value = mock_resp
        resp = client.get("/api/v1/github/repos/devuser/api/files/")
    assert resp.status_code == 200
    assert len(resp.data["files"]) == 1
    assert resp.data["files"][0]["path"] == "src/main.py"
