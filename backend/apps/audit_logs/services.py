"""Service helper for recording immutable audit events."""
from typing import Any

from apps.audit_logs.middleware import get_audit_context
from apps.audit_logs.models import AuditLog


def log_audit_event(
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    actor=None,
    severity: str = "info",
    metadata: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditLog:
    """Create an immutable AuditLog entry."""
    ctx = get_audit_context()
    actor_obj = actor if (actor and getattr(actor, "is_authenticated", False)) else None
    actor_email = getattr(actor_obj, "email", "") if actor_obj else ""
    return AuditLog.objects.create(
        actor=actor_obj,
        actor_email=actor_email,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        severity=severity,
        ip_address=ip_address if ip_address is not None else ctx.get("ip_address"),
        user_agent=user_agent if user_agent is not None else ctx.get("user_agent", ""),
        metadata=metadata or {},
    )
