"""User management endpoints with RBAC hierarchy and privilege escalation protection."""
from django.contrib.auth import get_user_model
from django.urls import include, path
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission
from apps.roles.models import Role

User = get_user_model()


class UserListSerializer(serializers.ModelSerializer):
    role_slug = serializers.CharField(read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True, default="Viewer")
    hierarchy_level = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "full_name",
            "job_title",
            "role",
            "role_slug",
            "role_name",
            "hierarchy_level",
            "is_active",
            "is_verified",
            "is_suspended",
            "suspension_reason",
            "mfa_enabled",
            "created_at",
            "last_active_at",
        ]
        read_only_fields = ["id", "created_at", "last_active_at", "mfa_enabled"]


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    role_slug = serializers.SlugField(write_only=True, required=False, default="developer")

    class Meta:
        model = User
        fields = ["id", "email", "username", "full_name", "job_title", "password", "role_slug"]

    def create(self, validated_data):
        role_slug = validated_data.pop("role_slug", "developer")
        password = validated_data.pop("password")
        role = Role.objects.filter(slug=role_slug).first()
        user = User.objects.create_user(password=password, role=role, is_verified=True, **validated_data)
        return user


class UserViewSet(viewsets.ModelViewSet):
    """Admin / Super Admin user management with hierarchy enforcement."""

    queryset = User.objects.select_related("role").all()
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "users.view",
        "POST": "users.manage",
        "PUT": "users.manage",
        "PATCH": "users.manage",
        "DELETE": "users.delete",
    }
    filterset_fields = ["is_active", "is_suspended", "is_verified", "role__slug"]
    search_fields = ["email", "username", "full_name"]
    ordering_fields = ["created_at", "email", "username"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserListSerializer

    def _can_modify_target(self, actor, target) -> bool:
        if actor.is_superuser or actor.role_slug == "super_admin":
            return True
        if target.hierarchy_level >= actor.hierarchy_level:
            return False
        return True

    def perform_create(self, serializer):
        role_slug = self.request.data.get("role_slug", "developer")
        target_role = Role.objects.filter(slug=role_slug).first()
        if (
            target_role
            and target_role.hierarchy_level >= self.request.user.hierarchy_level
            and not (self.request.user.is_superuser or self.request.user.role_slug == "super_admin")
        ):
            raise serializers.ValidationError(
                {"role_slug": "Cannot create a user with a role equal to or higher than your own."}
            )
        user = serializer.save()
        log_audit_event(
            actor=self.request.user,
            action="user.created",
            resource_type="user",
            resource_id=str(user.id),
            metadata={"email": user.email, "role": user.role_slug},
        )

    def update(self, request, *args, **kwargs):
        target = self.get_object()
        if not self._can_modify_target(request.user, target):
            return Response(
                {"detail": "Cannot modify a user with equal or higher authority."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        target = self.get_object()
        if str(target.id) == str(request.user.id):
            return Response(
                {"detail": "You cannot delete your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not self._can_modify_target(request.user, target):
            return Response(
                {"detail": "Cannot delete a user with equal or higher authority."},
                status=status.HTTP_403_FORBIDDEN,
            )
        target_id = str(target.id)
        target_email = target.email
        target.delete()
        log_audit_event(
            actor=request.user,
            action="user.deleted",
            resource_type="user",
            resource_id=target_id,
            severity="critical",
            metadata={"email": target_email},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="assign-role")
    def assign_role(self, request, pk=None):
        if not user_has_permission(request.user, "roles.manage") and not user_has_permission(
            request.user, "users.manage"
        ):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        target = self.get_object()
        if not self._can_modify_target(request.user, target):
            return Response(
                {"detail": "Cannot reassign role for a user with equal or higher authority."},
                status=status.HTTP_403_FORBIDDEN,
            )
        role_slug = request.data.get("role_slug")
        role = Role.objects.filter(slug=role_slug).first()
        if not role:
            return Response({"detail": "Role not found."}, status=status.HTTP_404_NOT_FOUND)
        if (
            role.hierarchy_level >= request.user.hierarchy_level
            and not (request.user.is_superuser or request.user.role_slug == "super_admin")
        ):
            return Response(
                {"detail": "Cannot assign a role equal to or above your own."},
                status=status.HTTP_403_FORBIDDEN,
            )
        previous_role = target.role_slug
        target.role = role
        target.save(update_fields=["role"])
        log_audit_event(
            actor=request.user,
            action="user.role_assigned",
            resource_type="user",
            resource_id=str(target.id),
            severity="warning",
            metadata={"previous_role": previous_role, "new_role": role.slug},
        )
        return Response(UserListSerializer(target).data)

    @action(detail=True, methods=["post"])
    def suspend(self, request, pk=None):
        target = self.get_object()
        if str(target.id) == str(request.user.id):
            return Response({"detail": "Cannot suspend yourself."}, status=status.HTTP_400_BAD_REQUEST)
        if not self._can_modify_target(request.user, target):
            return Response(
                {"detail": "Cannot suspend a user with equal or higher authority."},
                status=status.HTTP_403_FORBIDDEN,
            )
        reason = request.data.get("reason", "Suspended by administrator")
        target.is_suspended = True
        target.suspension_reason = reason
        target.suspended_at = timezone.now()
        target.save(update_fields=["is_suspended", "suspension_reason", "suspended_at"])
        log_audit_event(
            actor=request.user,
            action="user.suspended",
            resource_type="user",
            resource_id=str(target.id),
            severity="warning",
            metadata={"reason": reason},
        )
        return Response(UserListSerializer(target).data)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        target = self.get_object()
        if not self._can_modify_target(request.user, target):
            return Response(
                {"detail": "Cannot activate a user with equal or higher authority."},
                status=status.HTTP_403_FORBIDDEN,
            )
        target.is_suspended = False
        target.is_active = True
        target.suspension_reason = ""
        target.suspended_at = None
        target.save(update_fields=["is_suspended", "is_active", "suspension_reason", "suspended_at"])
        log_audit_event(
            actor=request.user,
            action="user.activated",
            resource_type="user",
            resource_id=str(target.id),
        )
        return Response(UserListSerializer(target).data)


router = DefaultRouter()
router.register("", UserViewSet, basename="user")

urlpatterns = [path("", include(router.urls))]
