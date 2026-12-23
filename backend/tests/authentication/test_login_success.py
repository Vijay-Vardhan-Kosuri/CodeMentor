"""Test valid login returns JWT pair and records LoginHistory."""
from apps.accounts.models import LoginHistory


def test_login_success_records_history(api_client, make_user):
    user = make_user("login@example.com", "loginuser")
    resp = api_client.post(
        "/api/v1/auth/login/",
        {"email": "login@example.com", "password": "StrongPass!2026"},
        format="json",
    )
    assert resp.status_code == 200
    assert "access" in resp.data
    assert LoginHistory.objects.filter(user=user, success=True).exists()
