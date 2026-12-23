"""Permission catalog and resource-level permission management endpoints."""
from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission
from apps.permissions.models import Permission, ResourcePermission


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "name", "module", "description"]


class ResourcePermissionSerializer(serializers.ModelSerializer):
    permission_code = serializers.CharField(write_only=True)
    permission_detail = PermissionSerializer(source="permission", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = ResourcePermission
        fields = [
            "id",
            "user",
            "user_email",
            "resource_type",
            "resource_id",
            "permission_code",
            "permission_detail",
            "granted_by",
            "created_at",
        ]
        read_only_fields = ["id", "granted_by", "created_at"]

    def create(self, validated_data):
        code = validated_data.pop("permission_code")
        try:
            perm = Permission.objects.get(code=code)
        except Permission.DoesNotExist as exc:
            raise serializers.ValidationError({"permission_code": f"Unknown permission '{code}'."}) from exc
        validated_data["permission"] = perm
        obj, _ = ResourcePermission.objects.get_or_create(
            user=validated_data["user"],
            resource_type=validated_data["resource_type"],
            resource_id=validated_data["resource_id"],
            permission=perm,
            defaults={"granted_by": validated_data.get("granted_by")},
        )
        return obj


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "roles.view"
    filterset_fields = ["module"]
    search_fields = ["code", "name", "module"]
    pagination_class = None


class ResourcePermissionViewSet(viewsets.ModelViewSet):
    queryset = ResourcePermission.objects.select_related("user", "permission", "granted_by").all()
    serializer_class = ResourcePermissionSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "roles.manage"
    filterset_fields = ["user", "resource_type", "resource_id"]

    def perform_create(self, serializer):
        grant = serializer.save(granted_by=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="resource_permission.granted",
            resource_type=grant.resource_type,
            resource_id=grant.resource_id,
            severity="warning",
            metadata={"target_user": str(grant.user_id), "permission": grant.permission.code},
        )


router = DefaultRouter()
router.register("catalog", PermissionViewSet, basename="permission")
router.register("resource-grants", ResourcePermissionViewSet, basename="resource-permission")

urlpatterns = [path("", include(router.urls))]
