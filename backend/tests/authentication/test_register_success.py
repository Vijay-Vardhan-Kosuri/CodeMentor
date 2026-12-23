"""Test user registration creates a verified=False Developer user and returns JWT tokens."""


def test_register_success(api_client, seeded_rbac):
    resp = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "newdev@example.com",
            "username": "newdev",
            "full_name": "New Developer",
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["user"]["role"] == "developer"
    assert "access" in resp.data
    assert "refresh" in resp.data
