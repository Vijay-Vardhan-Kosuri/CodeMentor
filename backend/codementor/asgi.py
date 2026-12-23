"""ASGI config for CodeMentor AI with Django Channels WebSocket routing."""
import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "codementor.settings")

django_asgi_app = get_asgi_application()

from apps.authentication.ws_auth import JwtAuthMiddlewareStack  # noqa: E402
from apps.notifications.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": JwtAuthMiddlewareStack(
            AuthMiddlewareStack(URLRouter(websocket_urlpatterns))
        ),
    }
)
