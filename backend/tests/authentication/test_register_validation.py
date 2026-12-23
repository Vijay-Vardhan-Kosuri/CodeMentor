"""Test duplicate email and password mismatch rejection during registration."""


def test_register_duplicate_email_rejected(api_client, make_user):
    make_user("dup@example.com", "dupuser")
    resp = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "dup@example.com",
            "username": "otheruser",
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
        },
        format="json",
    )
    assert resp.status_code == 400


def test_register_password_mismatch(api_client, seeded_rbac):
    resp = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "mismatch@example.com",
            "username": "mismatchuser",
            "password": "StrongPassword!123",
            "confirm_password": "DifferentPassword!123",
        },
        format="json",
    )
    assert resp.status_code == 400
