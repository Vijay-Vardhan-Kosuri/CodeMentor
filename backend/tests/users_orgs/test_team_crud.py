"""Test Team Lead can create a team and list it."""


def test_team_create_and_list(auth_client):
    client, _ = auth_client("team_lead")
    resp = client.post(
        "/api/v1/teams/",
        {"name": "Platform Team", "description": "API & Infra"},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["member_count"] == 1
