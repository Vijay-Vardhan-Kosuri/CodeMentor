"""Test AI client retries transient errors and logs failed requests."""
from unittest.mock import patch

from apps.ai_engine.models import AIRequestLog


def test_ai_retry_and_failure_logging(auth_client, configured_openai_provider):
    client, user = auth_client("developer")
    with patch("apps.ai_engine.llm_client.httpx.Client") as mc, patch("apps.ai_engine.llm_client.time.sleep"):
        mc.return_value.__enter__.return_value.post.side_effect = RuntimeError("Upstream timeout")
        resp = client.post("/api/v1/optimization/optimize/", {"code": "x = 1"}, format="json")
    assert resp.status_code == 502
    assert AIRequestLog.objects.filter(user=user, status="failed").exists()
