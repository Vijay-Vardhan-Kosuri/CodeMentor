"""Test Admin cannot elevate a user to Super Admin or modify a Super Admin."""


def test_prevent_privilege_escalation(auth_client, make_user):
    admin_client, _ = auth_client("admin")
    sa = make_user("sa@esc.local", "sa_esc", role_slug="super_admin")
    dev = make_user("dev@esc.local", "dev_esc", role_slug="developer")

    # Admin cannot assign super_admin role
    r1 = admin_client.post(
        f"/api/v1/users/{dev.id}/assign-role/", {"role_slug": "super_admin"}, format="json"
    )
    assert r1.status_code == 403

    # Admin cannot suspend Super Admin
    r2 = admin_client.post(f"/api/v1/users/{sa.id}/suspend/", {}, format="json")
    assert r2.status_code == 403
