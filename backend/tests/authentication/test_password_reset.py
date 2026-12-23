"""Test password reset request and confirmation."""
from apps.accounts.models import PasswordResetToken


def test_password_reset_flow(api_client, make_user):
    user = make_user("reset@example.com", "resetuser")
    req = api_client.post("/api/v1/auth/password-reset/", {"email": "reset@example.com"}, format="json")
    assert req.status_code == 200
    token = PasswordResetToken.objects.get(user=user).token
    conf = api_client.post(
        "/api/v1/auth/password-reset/confirm/",
        {
            "token": token,
            "new_password": "NewStrongPassword!99",
            "confirm_password": "NewStrongPassword!99",
        },
        format="json",
    )
    assert conf.status_code == 200
    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": "reset@example.com", "password": "NewStrongPassword!99"},
        format="json",
    )
    assert login.status_code == 200
