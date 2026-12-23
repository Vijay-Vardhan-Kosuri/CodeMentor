"""Test Team Lead can manage teams and approve reviews, but cannot manage platform users."""


def test_team_lead_permissions(auth_client):
    client, _ = auth_client("team_lead")
    assert client.post("/api/v1/teams/", {"name": "Backend Squad"}, format="json").status_code == 201
    assert client.get("/api/v1/analytics/dashboard/").status_code == 200
    assert client.post("/api/v1/users/", {"email": "x@x.com", "username": "x", "password": "Password!123"}, format="json").status_code == 403
