"""Role management serializers, viewsets, and URLs with privilege escalation protection."""
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission
from apps.permissions.models import Permission
from apps.roles.models import Role


class RoleSerializer(serializers.ModelSerializer):
    permission_codes = serializers.ListField(
        child=serializers.CharField(), write_only=True, required=False
    )
    permissions = serializers.SerializerMethodField(read_only=True)
    user_count = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "hierarchy_level",
            "is_system_role",
            "permissions",
            "permission_codes",
            "user_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_system_role", "created_at", "updated_at"]

    def get_permissions(self, obj: Role) -> list[str]:
        return list(obj.permissions.values_list("code", flat=True))

    def get_user_count(self, obj: Role) -> int:
        return obj.users.count()

    def validate_hierarchy_level(self, value: int) -> int:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            if value >= request.user.hierarchy_level and not request.user.is_superuser:
                raise serializers.ValidationError(
                    "Cannot create or assign a hierarchy level equal to or above your own."
                )
        return value

    def create(self, validated_data):
        codes = validated_data.pop("permission_codes", [])
        role = Role.objects.create(**validated_data)
        if codes:
            perms = Permission.objects.filter(code__in=codes)
            role.permissions.set(perms)
        return role

    def update(self, instance, validated_data):
        codes = validated_data.pop("permission_codes", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        if codes is not None:
            perms = Permission.objects.filter(code__in=codes)
            instance.permissions.set(perms)
        return instance


class RoleViewSet(viewsets.ModelViewSet):
    """CRUD for RBAC roles with system-role protection and audit logging."""

    queryset = Role.objects.prefetch_related("permissions").all()
    serializer_class = RoleSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "roles.view",
        "POST": "roles.manage",
        "PUT": "roles.manage",
        "PATCH": "roles.manage",
        "DELETE": "roles.manage",
    }
    search_fields = ["name", "slug", "description"]

    def perform_create(self, serializer):
        role = serializer.save()
        log_audit_event(
            actor=self.request.user,
            action="role.created",
            resource_type="role",
            resource_id=str(role.id),
            metadata={"slug": role.slug, "hierarchy_level": role.hierarchy_level},
        )

    def perform_update(self, serializer):
        role = serializer.save()
        log_audit_event(
            actor=self.request.user,
            action="role.updated",
            resource_type="role",
            resource_id=str(role.id),
            severity="warning",
            metadata={"slug": role.slug},
        )

    def destroy(self, request, *args, **kwargs):
        role = self.get_object()
        if role.is_system_role:
            return Response(
                {"detail": "System roles cannot be deleted."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        role_id = str(role.id)
        slug = role.slug
        role.delete()
        log_audit_event(
            actor=request.user,
            action="role.deleted",
            resource_type="role",
            resource_id=role_id,
            severity="warning",
            metadata={"slug": slug},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="assign-permissions")
    def assign_permissions(self, request, pk=None):
        if not user_has_permission(request.user, "roles.manage"):
            return Response(
                {"detail": "Missing permission: roles.manage"},
                status=status.HTTP_403_FORBIDDEN,
            )
        role = self.get_object()
        codes = request.data.get("permission_codes", [])
        perms = Permission.objects.filter(code__in=codes)
        role.permissions.set(perms)
        log_audit_event(
            actor=request.user,
            action="role.permissions_updated",
            resource_type="role",
            resource_id=str(role.id),
            severity="warning",
            metadata={"permissions": list(perms.values_list("code", flat=True))},
        )
        return Response(RoleSerializer(role).data)


router = DefaultRouter()
router.register("", RoleViewSet, basename="role")

urlpatterns = [path("", include(router.urls))]
