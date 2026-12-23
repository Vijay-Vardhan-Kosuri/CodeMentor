"""Test support ticket creation by Developer and resolution by Admin."""


def test_support_ticket_workflow(auth_client):
    dev_client, _ = auth_client("developer", email="supdev@test.local", username="supdev")
    create = dev_client.post(
        "/api/v1/support/",
        {"subject": "Need quota increase", "description": "Please increase project limit", "priority": "high"},
        format="json",
    )
    assert create.status_code == 201
    ticket_id = create.data["id"]

    # Developer cannot resolve
    assert dev_client.post(f"/api/v1/support/{ticket_id}/resolve/").status_code == 403

    # Admin can resolve
    admin_client, _ = auth_client("admin", email="supadm@test.local", username="supadm")
    res = admin_client.post(
        f"/api/v1/support/{ticket_id}/resolve/",
        {"resolution_notes": "Quota upgraded."},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["status"] == "resolved"
