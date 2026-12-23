"""Test AI code review populates comments and maintainability score."""
import json
from unittest.mock import MagicMock, patch

from apps.code_review.models import CodeReviewSubmission


def test_ai_code_review(auth_client, configured_openai_provider):
    client, user = auth_client("developer")
    sub = CodeReviewSubmission.objects.create(submitted_by=user, title="AI PR", source_code="def f(): pass")
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "summary": "Clean helper, add docstring.",
                            "overall_verdict": "comment",
                            "maintainability_score": 88,
                            "comments": [{"line_number": 1, "severity": "suggestion", "comment": "Add docstring", "suggestion": "\"\"\"Doc\"\"\""}],
                        }
                    )
                }
            }
        ],
        "usage": {"prompt_tokens": 15, "completion_tokens": 25},
    }
    with patch("apps.ai_engine.llm_client.httpx.Client") as mc:
        mc.return_value.__enter__.return_value.post.return_value = mock_resp
        resp = client.post(f"/api/v1/reviews/{sub.id}/run-ai-review/")
    assert resp.status_code == 200
    assert resp.data["maintainability_score"] == 88.0
    assert len(resp.data["comments"]) == 1
