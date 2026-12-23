"""Test login history endpoint returns user's own attempts."""


def test_login_history_endpoint(api_client, make_user):
    make_user("hist@test.local", "hist_user")
    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": "hist@test.local", "password": "StrongPass!2026"},
        format="json",
    )
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
    hist = api_client.get("/api/v1/accounts/login-history/")
    assert hist.status_code == 200
    assert hist.data["count"] >= 1
