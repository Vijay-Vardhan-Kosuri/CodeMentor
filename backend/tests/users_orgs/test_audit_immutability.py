"""Test immutable AuditLog rejects updates and deletions."""
import pytest
from django.core.exceptions import PermissionDenied

from apps.audit_logs.services import log_audit_event


def test_audit_log_immutable(make_user):
    user = make_user("aud@test.local", "aud_user")
    log = log_audit_event(actor=user, action="test.event", resource_type="test", resource_id="1")
    with pytest.raises(PermissionDenied):
        log.action = "tampered"
        log.save()
    with pytest.raises(PermissionDenied):
        log.delete()
