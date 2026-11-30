"""API: configure flows, see the inbox, decide requests."""

from django.db.models import ProtectedError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.permissions import PermAccess, perm_required
from access.services import require_everywhere
from core.exceptions import DomainError

from . import registry, services
from .models import ApprovalFlow
from .serializers import DecideSerializer, FlowSerializer, RequestSerializer


class ActionListView(APIView):
    """``GET /api/approval-actions/`` - actions a university can configure flows for."""

    def get(self, request):
        """List registered action codes with labels."""
        return Response([{"action": k, "label": v["label"]} for k, v in registry.ACTIONS.items()])


class FlowViewSet(viewsets.ModelViewSet):
    """Flows are configured by holders of ``settings.manage`` university-wide."""

    queryset = ApprovalFlow.objects.prefetch_related("steps")
    serializer_class = FlowSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "approvals.act"
    write_perm = "settings.manage"

    def initial(self, request, *args, **kwargs):
        """Require university-wide permission for writes."""
        super().initial(request, *args, **kwargs)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            require_everywhere(request.user, "settings.manage")

    def perform_destroy(self, instance):
        """Delete, with a clear error if protected."""
        try:
            instance.delete()
        except ProtectedError as exc:
            raise DomainError("This flow is in use.", "in_use") from exc


class RequestViewSet(viewsets.ReadOnlyModelViewSet):
    """Requests the user made or can act on; ``inbox``, ``approve``, ``reject``, ``cancel`` actions."""

    serializer_class = RequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Return the requests visible to the user."""
        return services.visible_to(self.request.user).select_related("requested_by")

    @action(detail=False, methods=["get"])
    def inbox(self, request):
        """Pending requests waiting on this user."""
        return Response(RequestSerializer(services.inbox(request.user), many=True, context={"request": request}).data)

    def _decide(self, request, approved):
        """Shared body of approve and reject."""
        note = DecideSerializer(data=request.data)
        note.is_valid(raise_exception=True)
        result = services.decide(self.get_object(), request.user, approved, note.validated_data["note"])
        return Response(RequestSerializer(result, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[perm_required("approvals.act")])
    def approve(self, request, pk=None):
        """Approve the current step."""
        return self._decide(request, True)

    @action(detail=True, methods=["post"], permission_classes=[perm_required("approvals.act")])
    def reject(self, request, pk=None):
        """Reject the request."""
        return self._decide(request, False)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Withdraw an own pending request."""
        result = services.cancel(self.get_object(), request.user)
        return Response(RequestSerializer(result, context={"request": request}).data)
