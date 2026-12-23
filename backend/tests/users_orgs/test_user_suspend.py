"""Test Admin can suspend and reactivate a regular user."""


def test_user_suspend_and_activate(auth_client, make_user):
    client, _ = auth_client("admin")
    target = make_user("target@u.local", "target_u", role_slug="developer")
    s = client.post(f"/api/v1/users/{target.id}/suspend/", {"reason": "Abuse"}, format="json")
    assert s.status_code == 200
    assert s.data["is_suspended"] is True

    a = client.post(f"/api/v1/users/{target.id}/activate/")
    assert a.status_code == 200
    assert a.data["is_suspended"] is False
