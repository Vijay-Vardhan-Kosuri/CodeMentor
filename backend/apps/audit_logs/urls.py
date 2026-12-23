"""Audit log serializers, read-only views, and URLs."""
from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.routers import DefaultRouter

from apps.audit_logs.models import AuditLog
from apps.permissions.drf_permissions import require_permission


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "actor_username",
            "action",
            "resource_type",
            "resource_id",
            "severity",
            "ip_address",
            "user_agent",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only endpoint for inspecting immutable audit logs (Super Admin only)."""

    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    permission_classes = [require_permission("audit_logs.view")]
    filterset_fields = ["action", "resource_type", "severity", "actor_email"]
    search_fields = ["action", "actor_email", "resource_type", "resource_id"]
    ordering_fields = ["created_at", "severity", "action"]


router = DefaultRouter()
router.register("", AuditLogViewSet, basename="audit-log")

urlpatterns = [path("", include(router.urls))]
