"""Test suspended users are blocked from logging in."""


def test_suspended_user_login_blocked(api_client, make_user):
    make_user("suspended@example.com", "suspuser", is_suspended=True, suspension_reason="Policy")
    resp = api_client.post(
        "/api/v1/auth/login/",
        {"email": "suspended@example.com", "password": "StrongPass!2026"},
        format="json",
    )
    assert resp.status_code == 403
