"""Test code explanation across beginner, intermediate, and advanced levels."""
import json
from unittest.mock import MagicMock, patch


def test_explanation_levels(auth_client, configured_openai_provider):
    client, _ = auth_client("developer")
    for lvl in ("beginner", "intermediate", "advanced"):
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "overview": f"{lvl} explanation overview",
                                "execution_flow": ["Step 1"],
                                "line_explanations": [{"line_range": "1-2", "explanation": "Defines fn"}],
                                "dependencies": [],
                                "concepts": [],
                            }
                        )
                    }
                }
            ],
            "usage": {"prompt_tokens": 20, "completion_tokens": 20},
        }
        with patch("apps.ai_engine.llm_client.httpx.Client") as mc:
            mc.return_value.__enter__.return_value.post.return_value = mock_resp
            resp = client.post(
                "/api/v1/explanations/explain/",
                {"code": "def add(a, b):\n    return a + b", "language": "python", "level": lvl},
                format="json",
            )
        assert resp.status_code == 201
        assert resp.data["level"] == lvl
