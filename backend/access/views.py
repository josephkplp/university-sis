"""API for roles, assignments (including assistants) and delegation."""

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.exceptions import DomainError

from . import services
from .catalog import PERMISSIONS
from .models import Role, RoleAssignment
from .permissions import PermAccess
from .serializers import DelegateSerializer, RoleAssignmentSerializer, RoleSerializer


class PermissionCatalogView(APIView):
    """``GET /api/permissions/`` - the permissions a role can be given."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return ``[{code, description}]`` for building a role editor."""
        return Response([{"code": c, "description": d} for c, d in PERMISSIONS.items()])


class RoleViewSet(viewsets.ModelViewSet):
    """Roles are defined by the university (needs ``roles.manage``)."""

    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "roles.manage"

    def perform_update(self, serializer):
        """Protected roles cannot be edited."""
        if serializer.instance.is_protected:
            raise DomainError("This role is protected and cannot be changed.", "protected_role")
        serializer.save()

    def perform_destroy(self, instance):
        """Refuse to delete protected or still-assigned roles."""
        if instance.is_protected:
            raise DomainError("This role is protected and cannot be deleted.", "protected_role")
        if instance.assignments.exists():
            raise DomainError("Remove the role's assignments first.", "role_in_use")
        instance.delete()


class RoleAssignmentViewSet(viewsets.ModelViewSet):
    """Assignments of roles to users at units (needs ``users.manage``).

    A person's own current assignments can always be read by them through
    ``/api/me/``; this endpoint is for administrators.
    """

    queryset = RoleAssignment.objects.select_related("user", "role", "unit")
    serializer_class = RoleAssignmentSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "users.manage"
    write_perm = "users.manage"

    def get_queryset(self):
        """Allow ``?user=<id>`` and ``?unit=<id>`` filters."""
        qs = super().get_queryset()
        if self.request.query_params.get("user"):
            qs = qs.filter(user_id=self.request.query_params["user"])
        unit = self.request.query_params.get("unit")
        if unit:
            qs = qs.filter(Q(unit_id=unit))
        return qs

    def perform_destroy(self, instance):
        """Keep at least one university administrator."""
        if instance.role.is_protected:
            services.ensure_admin_remains(excluding_assignment=instance)
        instance.delete()

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def delegate(self, request, pk=None):
        """Delegate this assignment to a colleague for a period (holder or admin).

        Only the holder of the assignment (or someone with ``users.manage``)
        may delegate it.
        """
        assignment = get_object_or_404(RoleAssignment, pk=pk)
        if assignment.user_id != request.user.id and not services.can(request.user, "users.manage"):
            raise DomainError("Only the holder can delegate this role.", "forbidden")
        data = DelegateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        target = get_object_or_404(User, pk=data.validated_data["to_user"], is_active=True)
        acting = services.delegate(
            assignment, target, data.validated_data["ends_on"], data.validated_data.get("starts_on")
        )
        return Response(RoleAssignmentSerializer(acting).data, status=201)
