"""API for per-university settings and in-app notifications."""

from django.utils import timezone
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import require_everywhere

from .models import Notification
from .modules import catalogue
from .settings_registry import GRADING_KEYS, all_settings, set_setting


class SettingsView(APIView):
    """``GET/PATCH /api/settings/`` - the university's own rules (``settings.manage``)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return every setting with its value, default and description."""
        return Response(all_settings())

    def patch(self, request):
        """Change one or more settings; each value is validated.

        Mark limits, the retake policy and graduation thresholds belong to the
        registrar (``grading.manage``); every other rule needs ``settings.manage``.
        """
        for key in request.data:
            require_everywhere(request.user, "grading.manage" if key in GRADING_KEYS else "settings.manage")
        for key, value in request.data.items():
            set_setting(key, value)
        return Response(all_settings())


class ModulesView(APIView):
    """``GET/PUT /api/modules/`` - which parts of the system this university uses."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List every module with its needs and whether it is on."""
        return Response(catalogue())

    def put(self, request):
        """Switch modules on or off: body ``{"enabled": [keys]}`` (``settings.manage``)."""
        require_everywhere(request.user, "settings.manage")
        set_setting("modules.enabled", request.data.get("enabled", []))
        return Response(catalogue())


class NotificationsView(APIView):
    """``GET /api/me/notifications/`` - own notifications, newest first."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List the latest 50."""
        rows = Notification.objects.filter(user=request.user).order_by("-created_at")[:50]
        return Response(
            [{"id": n.id, "title": n.title, "body": n.body, "created_at": n.created_at, "read": bool(n.read_at)} for n in rows]
        )


class NotificationReadView(APIView):
    """``POST /api/me/notifications/<id>/read/`` - mark one as read."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        """Mark read."""
        n = get_object_or_404(Notification, pk=pk, user=request.user)
        n.read_at = n.read_at or timezone.now()
        n.save(update_fields=["read_at"])
        return Response(status=204)
