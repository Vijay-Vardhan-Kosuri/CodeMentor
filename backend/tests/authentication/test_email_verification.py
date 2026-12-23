"""Test email verification token flow."""
from apps.accounts.models import EmailVerificationToken


def test_verify_email_token(api_client, seeded_rbac):
    reg = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "verify@example.com",
            "username": "verifyuser",
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
        },
        format="json",
    )
    assert reg.status_code == 201
    token = EmailVerificationToken.objects.get(user__email="verify@example.com").token
    resp = api_client.post("/api/v1/auth/verify-email/", {"token": token}, format="json")
    assert resp.status_code == 200
    reuse = api_client.post("/api/v1/auth/verify-email/", {"token": token}, format="json")
    assert reuse.status_code == 400
