"""Test analysis API runs with mocked OpenAI httpx response and stores AI findings."""
import json
from unittest.mock import MagicMock, patch


def test_analysis_with_mocked_openai(auth_client, configured_openai_provider):
    client, _ = auth_client("developer")
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "summary": "Found potential null dereference.",
                            "quality_score": 78,
                            "findings": [
                                {
                                    "title": "Unchecked None return",
                                    "description": "Function may return None.",
                                    "line_number": 2,
                                    "severity": "high",
                                    "category": "bug_risk",
                                    "explanation": "Add explicit None check.",
                                    "suggested_fix": "if val is None: return 0",
                                    "confidence": 0.9,
                                }
                            ],
                        }
                    )
                }
            }
        ],
        "usage": {"prompt_tokens": 50, "completion_tokens": 40},
    }

    with patch("apps.ai_engine.llm_client.httpx.Client") as mock_client:
        mock_client.return_value.__enter__.return_value.post.return_value = mock_resp
        resp = client.post(
            "/api/v1/analysis/run/",
            {"code": "def f(x):\n    return x.upper()\n", "language": "python", "use_ai": True},
            format="json",
        )
    assert resp.status_code == 201
    assert resp.data["quality_score"] == 78.0
    assert any(f["source"] == "ai" for f in resp.data["findings"])
