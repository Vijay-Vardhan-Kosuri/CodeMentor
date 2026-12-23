"""Test generating unit tests for Jest, Vitest, JUnit, NUnit, and Go testing."""
import json
from unittest.mock import MagicMock, patch


def test_generate_multi_framework_suites(auth_client, configured_openai_provider):
    client, _ = auth_client("developer")
    for fw in ("jest", "vitest", "junit", "nunit", "go_test"):
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {
            "choices": [{"message": {"content": json.dumps({"test_file_name": f"test_{fw}.txt", "test_code": "// test", "test_cases": []})}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 10},
        }
        with patch("apps.ai_engine.llm_client.httpx.Client") as mc:
            mc.return_value.__enter__.return_value.post.return_value = mock_resp
            resp = client.post(
                "/api/v1/test-generation/generate/",
                {"code": "fn()", "language": "typescript", "framework": fw},
                format="json",
            )
        assert resp.status_code == 201
        assert resp.data["framework"] == fw
