"""Test test execution increments MonthlyUsage counter."""
from apps.usage_management.models import MonthlyUsage


def test_execution_increments_usage(auth_client):
    client, user = auth_client("developer")
    before = MonthlyUsage.get_current(user).tests_executed_count
    client.post(
        "/api/v1/test-execution/run/",
        {"source_code": "", "test_code": "def test_one(): assert True", "framework": "pytest"},
        format="json",
    )
    after = MonthlyUsage.get_current(user).tests_executed_count
    assert after == before + 1
