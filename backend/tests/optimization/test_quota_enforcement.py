"""Test monthly AI quota enforcement blocks requests once limit is reached."""
from apps.usage_management.models import MonthlyUsage


def test_monthly_quota_enforcement(auth_client, configured_openai_provider):
    client, user = auth_client("developer")
    usage = MonthlyUsage.get_current(user)
    usage.ai_requests_count = 100  # Free plan limit is 100
    usage.save()

    resp = client.post("/api/v1/optimization/optimize/", {"code": "x = 1"}, format="json")
    assert resp.status_code == 429
