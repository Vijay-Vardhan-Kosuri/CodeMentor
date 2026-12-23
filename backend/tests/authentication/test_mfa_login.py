"""Test MFA enforcement during login."""
import pyotp

from codementor.encryption import encrypt_secret


def test_mfa_login_enforcement(api_client, make_user):
    secret = pyotp.random_base32()
    make_user(
        "mfa2@example.com",
        "mfa2user",
        mfa_enabled=True,
        mfa_secret_encrypted=encrypt_secret(secret),
    )
    step1 = api_client.post(
        "/api/v1/auth/login/",
        {"email": "mfa2@example.com", "password": "StrongPass!2026"},
        format="json",
    )
    assert step1.status_code == 200
    assert step1.data.get("mfa_required") is True

    bad = api_client.post(
        "/api/v1/auth/login/",
        {"email": "mfa2@example.com", "password": "StrongPass!2026", "mfa_code": "000000"},
        format="json",
    )
    assert bad.status_code == 401

    good = api_client.post(
        "/api/v1/auth/login/",
        {"email": "mfa2@example.com", "password": "StrongPass!2026", "mfa_code": pyotp.TOTP(secret).now()},
        format="json",
    )
    assert good.status_code == 200
    assert "access" in good.data
