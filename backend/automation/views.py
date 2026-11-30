"""API for automation rules and their log."""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.permissions import PermAccess
from access.services import require_everywhere

from .actions import ACTIONS, TRIGGERS
from .models import AutomationLog, AutomationRule
from .serializers import LogSerializer, RuleSerializer


class RuleViewSet(viewsets.ModelViewSet):
    """Rules are managed by ``settings.manage`` university-wide holders."""

    queryset = AutomationRule.objects.all()
    serializer_class = RuleSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "settings.manage"
    write_perm = "settings.manage"

    def initial(self, request, *args, **kwargs):
        """Require university-wide permission for writes."""
        super().initial(request, *args, **kwargs)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            require_everywhere(request.user, "settings.manage")


class LogViewSet(viewsets.ReadOnlyModelViewSet):
    """What the rules did (``?ok=false`` shows failures)."""

    queryset = AutomationLog.objects.select_related("rule")
    serializer_class = LogSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "settings.manage"

    def get_queryset(self):
        """Apply the optional ``ok`` filter."""
        qs = super().get_queryset()
        ok = self.request.query_params.get("ok")
        return qs.filter(ok=ok.lower() == "true") if ok else qs


class CatalogueView(APIView):
    """``GET /api/automation-catalogue/`` - available triggers and actions."""

    def get(self, request):
        """List them."""
        return Response({"triggers": TRIGGERS, "actions": sorted(ACTIONS)})
