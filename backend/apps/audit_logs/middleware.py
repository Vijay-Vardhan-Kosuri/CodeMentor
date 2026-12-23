"""Thread-local request context middleware for audit logging."""
import threading
from typing import Any

_audit_context = threading.local()


def get_audit_context() -> dict[str, Any]:
    return {
        "ip_address": getattr(_audit_context, "ip_address", None),
        "user_agent": getattr(_audit_context, "user_agent", ""),
    }


def _extract_client_ip(request) -> str | None:
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


class AuditContextMiddleware:
    """Captures client IP and User-Agent for downstream audit log entries."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _audit_context.ip_address = _extract_client_ip(request)
        _audit_context.user_agent = request.META.get("HTTP_USER_AGENT", "")[:500]
        try:
            return self.get_response(request)
        finally:
            _audit_context.ip_address = None
            _audit_context.user_agent = ""
