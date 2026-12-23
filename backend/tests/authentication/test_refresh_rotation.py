"""Test refresh token rotation issues new refresh token and blacklists old one."""


def test_refresh_token_rotation(api_client, make_user):
    make_user("rotate@example.com", "rotateuser")
    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": "rotate@example.com", "password": "StrongPass!2026"},
        format="json",
    )
    old_refresh = login.data["refresh"]
    refreshed = api_client.post("/api/v1/auth/refresh/", {"refresh": old_refresh}, format="json")
    assert refreshed.status_code == 200
    assert "access" in refreshed.data
    assert refreshed.data["refresh"] != old_refresh

    reused = api_client.post("/api/v1/auth/refresh/", {"refresh": old_refresh}, format="json")
    assert reused.status_code == 401
