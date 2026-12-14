"""API for the help desk: students open and follow tickets, the office answers them."""

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.permissions import IsStudent, PermAccess
from access.services import scope_for

from . import services
from .models import Ticket
from .serializers import NewTicketSerializer, ReplySerializer, TicketSerializer

_RELATED = ("student__user", "student__programme__unit")


class MyTicketsView(APIView):
    """``GET/POST /api/me/tickets/`` - a student's tickets and a new ticket."""

    permission_classes = [IsStudent]

    def get(self, request):
        """List own tickets, newest first."""
        rows = Ticket.objects.filter(student=request.user.student).select_related(*_RELATED).prefetch_related("messages")
        return Response(TicketSerializer(rows, many=True).data)

    def post(self, request):
        """Open a ticket."""
        data = NewTicketSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        ticket = services.open_ticket(request.user.student, **data.validated_data)
        return Response(TicketSerializer(ticket).data, status=201)


class MyTicketReplyView(APIView):
    """``POST /api/me/tickets/<id>/reply/`` - the student adds a message."""

    permission_classes = [IsStudent]

    def post(self, request, pk):
        """Add the message (re-opens the ticket)."""
        ticket = get_object_or_404(Ticket.objects.filter(student=request.user.student), pk=pk)
        data = ReplySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(TicketSerializer(services.student_reply(ticket, request.user, data.validated_data["body"])).data)


class TicketViewSet(viewsets.ReadOnlyModelViewSet):
    """``/api/tickets/`` - the office queue (``tickets.handle``), oldest unanswered first."""

    queryset = Ticket.objects.select_related(*_RELATED).prefetch_related("messages")
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "tickets.handle"
    write_perm = "tickets.handle"

    def get_queryset(self):
        """Limit to the user's scope; filters: ``status``, ``overdue=1``."""
        qs = scope_for(self.request.user, "tickets.handle").filter(super().get_queryset(), "student__programme__unit__path")
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)
        qs = qs.order_by("status", "created_at")
        if self.request.query_params.get("overdue"):
            return [t for t in qs if services.is_overdue(t)]
        return qs

    @action(detail=True, methods=["post"])
    def reply(self, request, pk=None):
        """Answer the student; ``close: true`` also closes the ticket."""
        data = ReplySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        ticket = services.staff_reply(self.get_object(), request.user, data.validated_data["body"], data.validated_data["close"])
        return Response(TicketSerializer(ticket).data)
