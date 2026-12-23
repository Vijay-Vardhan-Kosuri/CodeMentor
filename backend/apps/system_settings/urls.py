"""System settings REST endpoints."""
from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission
from apps.system_settings.models import SystemSetting


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = [
            "id",
            "key",
            "value",
            "value_type",
            "category",
            "description",
            "is_public",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]


class SystemSettingViewSet(viewsets.ModelViewSet):
    queryset = SystemSetting.objects.all()
    serializer_class = SystemSettingSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "system_settings.view",
        "POST": "system_settings.manage",
        "PUT": "system_settings.manage",
        "PATCH": "system_settings.manage",
        "DELETE": "system_settings.manage",
    }
    filterset_fields = ["category", "is_public"]
    search_fields = ["key", "description"]

    def perform_create(self, serializer):
        setting = serializer.save(updated_by=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="system_setting.created",
            resource_type="system_setting",
            resource_id=str(setting.id),
            severity="warning",
            metadata={"key": setting.key},
        )

    def perform_update(self, serializer):
        setting = serializer.save(updated_by=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="system_setting.updated",
            resource_type="system_setting",
            resource_id=str(setting.id),
            severity="warning",
            metadata={"key": setting.key, "value": setting.value},
        )


router = DefaultRouter()
router.register("", SystemSettingViewSet, basename="system-setting")
urlpatterns = [path("", include(router.urls))]
