"""Test authenticated password change."""


def test_change_password(auth_client):
    client, user = auth_client("developer", email="chg@example.com", username="chguser")
    bad = client.post(
        "/api/v1/auth/change-password/",
        {
            "current_password": "WrongPassword",
            "new_password": "UpdatedPass!2026",
            "confirm_password": "UpdatedPass!2026",
        },
        format="json",
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/v1/auth/change-password/",
        {
            "current_password": "StrongPass!2026",
            "new_password": "UpdatedPass!2026",
            "confirm_password": "UpdatedPass!2026",
        },
        format="json",
    )
    assert ok.status_code == 200
