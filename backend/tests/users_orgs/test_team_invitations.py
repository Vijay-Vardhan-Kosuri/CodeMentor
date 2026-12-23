"""Test inviting and removing a developer from a team sends a notification."""
from apps.notifications.models import Notification
from apps.teams.models import Team


def test_team_invite_and_remove(auth_client, make_user):
    client, lead = auth_client("team_lead")
    dev = make_user("teamdev@test.local", "teamdev")
    team = Team.objects.create(name="Core Squad", lead=lead)

    inv = client.post(
        f"/api/v1/teams/{team.id}/invite-member/",
        {"email": dev.email, "team_role": "developer"},
        format="json",
    )
    assert inv.status_code == 200
    assert Notification.objects.filter(user=dev, category="team_invite").exists()

    rem = client.post(
        f"/api/v1/teams/{team.id}/remove-member/",
        {"user_id": str(dev.id)},
        format="json",
    )
    assert rem.status_code == 200
