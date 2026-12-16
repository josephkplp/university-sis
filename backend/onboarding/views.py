"""API for the first-run setup wizard (``settings.manage`` held university-wide)."""

from django.db import connection
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import require_everywhere
from universities.services import check_domain, needs_dns

from . import services


class SetupView(APIView):
    """``GET /api/setup/`` - every step with its questions, answers and notes."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return the wizard."""
        require_everywhere(request.user, "settings.manage")
        return Response(services.describe())


class SetupStepView(APIView):
    """``POST /api/setup/steps/<key>/`` with ``{"answers": {...}}`` - apply one step."""

    permission_classes = [IsAuthenticated]

    def post(self, request, key):
        """Validate and apply the answers, then return the wizard."""
        require_everywhere(request.user, "settings.manage")
        return Response(services.save_step(key, request.data.get("answers")))


class SetupFinishView(APIView):
    """``POST /api/setup/finish/`` (or ``/reopen/``) - finish the wizard or start it again."""

    permission_classes = [IsAuthenticated]
    reopen = False

    def post(self, request):
        """Finish or reopen."""
        require_everywhere(request.user, "settings.manage")
        return Response(services.reopen() if self.reopen else services.finish())


class SetupDnsView(APIView):
    """``GET /api/setup/dns/`` - check whether each of the university's addresses points here yet."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Check every real (dotted, non-local) domain of the current university."""
        require_everywhere(request.user, "settings.manage")
        domains = connection.tenant.domains.order_by("-is_primary", "domain").values_list("domain", flat=True)
        return Response([
            {"domain": d, **check_domain(d)} for d in domains if needs_dns(d)
        ])
