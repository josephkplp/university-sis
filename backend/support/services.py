"""Opening, answering and closing help-desk tickets, and the response clock."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from access.services import require
from core.exceptions import DomainError
from core.notifications import notify
from core.settings_registry import get_number

from .models import Ticket, TicketMessage


def due_at(ticket):
    """Return when the office must have first replied (``support.response_hours`` after opening)."""
    return ticket.created_at + timedelta(hours=float(get_number("support.response_hours")))


def is_overdue(ticket):
    """Return True if nobody from the office has replied and the deadline has passed."""
    return ticket.status == Ticket.Status.OPEN and ticket.first_response_at is None and timezone.now() > due_at(ticket)


@transaction.atomic
def open_ticket(student, category, subject, body):
    """Create a ticket with the student's first message."""
    if not (subject or "").strip() or not (body or "").strip():
        raise DomainError("Give a subject and describe the problem.", "empty_ticket")
    ticket = Ticket.objects.create(student=student, category=category, subject=subject.strip())
    TicketMessage.objects.create(ticket=ticket, author=student.user, body=body.strip())
    return ticket


@transaction.atomic
def student_reply(ticket, user, body):
    """Add a student's message; it puts a closed or answered ticket back in the office's queue."""
    if ticket.student.user_id != user.id:
        raise DomainError("This is not your ticket.", "forbidden")
    if not (body or "").strip():
        raise DomainError("Write a message.", "empty_ticket")
    TicketMessage.objects.create(ticket=ticket, author=user, body=body.strip())
    ticket.status, ticket.closed_at = Ticket.Status.OPEN, None
    ticket.save()
    return ticket


@transaction.atomic
def staff_reply(ticket, user, body, close=False):
    """Answer a ticket (optionally closing it) and tell the student."""
    require(user, "tickets.handle", ticket.student.programme.unit)
    if not (body or "").strip():
        raise DomainError("Write a reply.", "empty_ticket")
    now = timezone.now()
    TicketMessage.objects.create(ticket=ticket, author=user, from_staff=True, body=body.strip())
    ticket.first_response_at = ticket.first_response_at or now
    ticket.status = Ticket.Status.CLOSED if close else Ticket.Status.ANSWERED
    ticket.closed_at = now if close else None
    ticket.save()
    notify(ticket.student.user, f"Reply to your ticket: {ticket.subject}", body.strip()[:200])
    return ticket
