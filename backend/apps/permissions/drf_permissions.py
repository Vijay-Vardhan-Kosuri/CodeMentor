"""Centralized RBAC permission evaluation and DRF permission classes."""
from rest_framework.permissions import BasePermission

from apps.permissions.models import ResourcePermission


def get_user_permission_codes(user) -> set[str]:
    """Return all permission codes granted to the user via their role."""
    if not user or not user.is_authenticated:
        return set()
    if getattr(user, "is_suspended", False) or not getattr(user, "is_active", True):
        return set()
    if user.is_superuser or user.role_slug == "super_admin":
        from apps.permissions.models import Permission
        return set(Permission.objects.values_list("code", flat=True))
    if not user.role:
        return set()
    return set(user.role.permissions.values_list("code", flat=True))


def user_has_permission(
    user,
    permission_code: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
) -> bool:
    """Evaluate role-based and optional resource-level permission."""
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "is_suspended", False) or not getattr(user, "is_active", True):
        return False
    if user.is_superuser or user.role_slug == "super_admin":
        return True
    if user.role and user.role.permissions.filter(code=permission_code).exists():
        return True
    if resource_type and resource_id:
        return ResourcePermission.objects.filter(
            user=user,
            resource_type=resource_type,
            resource_id=str(resource_id),
            permission__code=permission_code,
        ).exists()
    return False


class IsActiveVerifiedUser(BasePermission):
    """Rejects suspended or deactivated accounts on every protected endpoint."""

    message = "Account is inactive or suspended."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if not user.is_active or user.is_suspended:
            return False
        return True


class HasRBACPermission(BasePermission):
    """
    Checks `view.required_permission` (or `view.permission_map[request.method]`).
    Falls back to allowing authenticated active users if no permission is declared.
    """

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated or not user.is_active or user.is_suspended:
            return False

        perm_map = getattr(view, "permission_map", None)
        required = None
        if isinstance(perm_map, dict):
            required = perm_map.get(request.method)
        if not required:
            required = getattr(view, "required_permission", None)
        if not required:
            return True

        if isinstance(required, (list, tuple, set)):
            return any(user_has_permission(user, code) for code in required)
        return user_has_permission(user, required)


def require_permission(permission_code: str):
    """Factory returning a DRF BasePermission class for a specific permission code."""

    class _DynamicPermission(BasePermission):
        message = f"Missing required permission: {permission_code}"

        def has_permission(self, request, view) -> bool:
            return user_has_permission(request.user, permission_code)

    _DynamicPermission.__name__ = f"Require_{permission_code.replace('.', '_')}"
    return _DynamicPermission


class IsSuperAdmin(BasePermission):
    """Restricts access strictly to Super Admin."""

    message = "Super Admin privileges are required."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and not user.is_suspended
            and (user.is_superuser or user.role_slug == "super_admin")
        )


class IsAdminOrAbove(BasePermission):
    """Restricts access to Admin and Super Admin."""

    message = "Administrator privileges are required."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and not user.is_suspended
            and user.hierarchy_level >= 80
        )
