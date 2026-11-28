from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role


def has_role(*roles):
    """Permission factory: allow only authenticated users whose role is in ``roles``."""
    allowed = frozenset(roles)

    class HasRole(BasePermission):
        def has_permission(self, request, view):
            user = request.user
            return bool(user and user.is_authenticated and user.role in allowed)

    HasRole.__name__ = "HasRole_" + "_".join(sorted(allowed))
    return HasRole


class RoleBasedPermission(BasePermission):
    """
    Views declare ``read_roles`` / ``write_roles`` (None = any authenticated user).
    Safe methods are checked against read_roles, everything else against write_roles.
    """

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        attr = "read_roles" if request.method in SAFE_METHODS else "write_roles"
        roles = getattr(view, attr, None)
        return roles is None or user.role in roles


class IsOwnerOrManager(BasePermission):
    """Object-level rule for records that belong to a faculty member (``obj.faculty``)."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if user.role == Role.ADMIN:
            return True
        faculty = getattr(obj, "faculty", None)
        if faculty is None:
            return False
        if user.role == Role.FACULTY:
            return faculty.user_id == user.id
        if user.role == Role.HOD:
            return user.department_id is not None and faculty.department_id == user.department_id
        return False


class IsSelfOrAdmin(BasePermission):
    """Object-level rule for profiles (``obj.user``)."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return request.user.role == Role.ADMIN or obj.user_id == request.user.id
