"""Test AI debugging diagnose creates pending session without modifying original file."""
import json
from unittest.mock import MagicMock, patch

from apps.projects.models import Project, ProjectFile


def test_debug_diagnose_preserves_original_file(auth_client, configured_openai_provider):
    client, user = auth_client("developer")
    proj = Project.objects.create(name="DbgProj", owner=user)
    pf = ProjectFile.objects.create(
        project=proj, file_name="bug.py", relative_path="bug.py", language="python", content="x = 1 / 0"
    )
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "root_cause": "Division by zero",
                            "error_type": "ZeroDivisionError",
                            "affected_lines": [1],
                            "explanation": "Denominator cannot be 0.",
                            "suggested_code": "x = 1 / 1",
                            "fix_steps": ["Check denominator"],
                        }
                    )
                }
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 20},
    }
    with patch("apps.ai_engine.llm_client.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.post.return_value = mock_resp
        resp = client.post(
            "/api/v1/debugging/diagnose/",
            {"code": pf.content, "error_message": "ZeroDivisionError", "project_file_id": str(pf.id)},
            format="json",
        )
    assert resp.status_code == 201
    assert resp.data["status"] == "pending"
    pf.refresh_from_db()
    assert pf.content == "x = 1 / 0"
