"""Test code optimization endpoint stores complexity metrics and recommendations."""
import json
from unittest.mock import MagicMock, patch


def test_optimization_endpoint(auth_client, configured_openai_provider):
    client, _ = auth_client("developer")
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "time_complexity_before": "O(n^2)",
                            "time_complexity_after": "O(n)",
                            "space_complexity_before": "O(1)",
                            "space_complexity_after": "O(n)",
                            "optimized_code": "def find_dups(nums):\n    seen = set()\n    return [x for x in nums if x in seen or seen.add(x)]",
                            "recommendations": [{"title": "Use a set", "category": "performance", "impact": "high", "explanation": "O(1) lookup"}],
                        }
                    )
                }
            }
        ],
        "usage": {"prompt_tokens": 30, "completion_tokens": 40},
    }
    with patch("apps.ai_engine.llm_client.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.post.return_value = mock_resp
        resp = client.post(
            "/api/v1/optimization/optimize/",
            {"code": "for i in a:\n    for j in a: pass", "language": "python"},
            format="json",
        )
    assert resp.status_code == 201
    assert resp.data["time_complexity_before"] == "O(n^2)"
    assert resp.data["time_complexity_after"] == "O(n)"
