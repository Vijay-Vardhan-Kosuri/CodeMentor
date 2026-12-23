"""Test TOTP MFA setup, enable, and disable."""
import pyotp


def test_mfa_setup_enable_disable(auth_client):
    client, user = auth_client("developer", email="mfa@example.com", username="mfauser")
    setup = client.post("/api/v1/auth/mfa/setup/")
    assert setup.status_code == 200
    secret = setup.data["secret"]

    code = pyotp.TOTP(secret).now()
    enable = client.post("/api/v1/auth/mfa/enable/", {"code": code}, format="json")
    assert enable.status_code == 200
    assert enable.data["mfa_enabled"] is True

    disable = client.post("/api/v1/auth/mfa/disable/")
    assert disable.status_code == 200
    assert disable.data["mfa_enabled"] is False
