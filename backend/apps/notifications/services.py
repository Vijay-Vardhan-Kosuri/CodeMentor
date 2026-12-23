"""Notification creation and real-time WebSocket broadcast service."""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from apps.notifications.models import Notification


def create_notification(
    *,
    user,
    title: str,
    message: str,
    category: str = "admin",
    link: str = "",
    metadata: dict | None = None,
) -> Notification:
    """Persist notification and push over Django Channels if available."""
    notif = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        category=category,
        link=link,
        metadata=metadata or {},
    )
    try:
        channel_layer = get_channel_layer()
        if channel_layer is not None:
            async_to_sync(channel_layer.group_send)(
                f"user_notifications_{user.id}",
                {
                    "type": "notification_event",
                    "payload": {
                        "id": str(notif.id),
                        "title": notif.title,
                        "message": notif.message,
                        "category": notif.category,
                        "link": notif.link,
                        "is_read": notif.is_read,
                        "created_at": notif.created_at.isoformat(),
                    },
                },
            )
    except Exception:
        pass
    return notif
