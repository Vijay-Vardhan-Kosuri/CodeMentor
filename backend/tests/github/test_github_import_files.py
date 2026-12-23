"""Test importing selected GitHub files into a CodeMentor Project."""
import base64
from unittest.mock import MagicMock, patch

from apps.github_integration.models import GitHubConnection
from apps.projects.models import Project


def test_github_import_repo_files(auth_client):
    client, user = auth_client("developer")
    conn = GitHubConnection(user=user, github_username="devuser", is_valid=True)
    conn.set_token("ghp_valid")
    conn.save()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "content": base64.b64encode(b"def handler():\n    return 200\n").decode("utf-8")
    }
    with patch("apps.github_integration.urls.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.get.return_value = mock_resp
        resp = client.post(
            "/api/v1/github/repos/devuser/api/import/",
            {"branch": "main", "paths": ["app.py"]},
            format="json",
        )
    assert resp.status_code == 201
    assert resp.data["imported_count"] == 1
    assert Project.objects.filter(id=resp.data["project_id"], source_type="github").exists()
