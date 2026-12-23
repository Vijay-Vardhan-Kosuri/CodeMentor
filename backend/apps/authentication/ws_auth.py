"""JWT authentication middleware for Django Channels WebSocket connections."""
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()


@database_sync_to_async
def _get_user_for_token(token_str: str):
    try:
        token = AccessToken(token_str)
        user_id = token.get("user_id")
        user = User.objects.select_related("role").get(id=user_id)
        if not user.is_active or user.is_suspended:
            return AnonymousUser()
        return user
    except Exception:
        return AnonymousUser()


class JwtAuthMiddleware:
    """Authenticates WebSocket connections via ?token=<jwt> query parameter."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        query_string = scope.get("query_string", b"").decode("utf-8")
        params = parse_qs(query_string)
        token_list = params.get("token", [])
        if token_list:
            scope["user"] = await _get_user_for_token(token_list[0])
        elif "user" not in scope:
            scope["user"] = AnonymousUser()
        return await self.inner(scope, receive, send)


def JwtAuthMiddlewareStack(inner):
    return JwtAuthMiddleware(inner)
