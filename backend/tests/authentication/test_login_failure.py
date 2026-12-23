"""Test invalid password login fails with 401 and logs failed LoginHistory."""
from apps.accounts.models import LoginHistory


def test_login_wrong_password(api_client, make_user):
    user = make_user("badpass@example.com", "badpassuser")
    resp = api_client.post(
        "/api/v1/auth/login/",
        {"email": "badpass@example.com", "password": "WrongPassword!"},
        format="json",
    )
    assert resp.status_code == 401
    assert LoginHistory.objects.filter(user=user, success=False).exists()
