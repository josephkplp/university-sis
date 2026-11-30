"""DRF permission classes built on roles and scope."""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from .services import can


def perm_required(code):
    """Build a permission class allowing users who hold ``code`` somewhere."""

    class PermRequired(BasePermission):
        """Allow access to holders of the configured permission."""

        def has_permission(self, request, view):
            """Check the user's current assignments."""
            return can(request.user, code)

    PermRequired.__name__ = f"PermRequired_{code.replace('.', '_')}"
    return PermRequired


class IsStudent(BasePermission):
    """Allow only users that have a student record (self-service endpoints)."""

    def has_permission(self, request, view):
        """Return True if the signed-in user is a student."""
        user = request.user
        return bool(user and user.is_authenticated and hasattr(user, "student"))


class PermAccess(BasePermission):
    """Per-viewset ``read_perm`` / ``write_perm`` permission codes.

    ``None`` means any signed-in user. Row-level limits (which units a user
    may touch) are applied by each view's ``get_queryset`` and write checks.
    """

    def has_permission(self, request, view):
        """Pick the permission by HTTP method and test the user against it."""
        code = view.read_perm if request.method in SAFE_METHODS else view.write_perm
        if code is None:
            return bool(request.user and request.user.is_authenticated)
        return can(request.user, code)
