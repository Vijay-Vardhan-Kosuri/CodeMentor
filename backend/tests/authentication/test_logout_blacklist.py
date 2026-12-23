"""Test logout blacklists refresh token."""


def test_logout_blacklists_token(api_client, make_user):
    make_user("logout@example.com", "logoutuser")
    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": "logout@example.com", "password": "StrongPass!2026"},
        format="json",
    )
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
    out = api_client.post("/api/v1/auth/logout/", {"refresh": login.data["refresh"]}, format="json")
    assert out.status_code == 200

    reuse = api_client.post("/api/v1/auth/refresh/", {"refresh": login.data["refresh"]}, format="json")
    assert reuse.status_code == 401
