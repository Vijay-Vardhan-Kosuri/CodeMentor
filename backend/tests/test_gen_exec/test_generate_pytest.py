"""Test generating a Pytest unit test suite with mocked AI provider."""
import json
from unittest.mock import MagicMock, patch


def test_generate_pytest_suite(auth_client, configured_openai_provider):
    client, _ = auth_client("developer")
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "test_file_name": "test_math.py",
                            "test_code": "def test_add():\n    assert 1 + 1 == 2\n",
                            "test_cases": [{"name": "test_add", "category": "positive", "description": "Adds two ints"}],
                        }
                    )
                }
            }
        ],
        "usage": {"prompt_tokens": 20, "completion_tokens": 30},
    }
    with patch("apps.ai_engine.llm_client.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.post.return_value = mock_resp
        resp = client.post(
            "/api/v1/test-generation/generate/",
            {"code": "def add(a, b): return a + b", "language": "python", "framework": "pytest"},
            format="json",
        )
    assert resp.status_code == 201
    assert resp.data["test_file_name"] == "test_math.py"
