"""Test notifications list, unread count, mark-read, and mark-all-read."""
from apps.notifications.services import create_notification


def test_notifications_lifecycle(auth_client):
    client, user = auth_client("developer")
    n1 = create_notification(user=user, title="N1", message="M1", category="analysis")
    create_notification(user=user, title="N2", message="M2", category="admin")

    assert client.get("/api/v1/notifications/unread-count/").data["unread_count"] == 2
    assert client.post(f"/api/v1/notifications/{n1.id}/mark-read/").data["is_read"] is True
    assert client.get("/api/v1/notifications/unread-count/").data["unread_count"] == 1
    assert client.post("/api/v1/notifications/mark-all-read/").data["marked_read"] == 1
    assert client.get("/api/v1/notifications/unread-count/").data["unread_count"] == 0
