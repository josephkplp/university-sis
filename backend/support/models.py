"""A help desk so a student's problem gets a number, an owner and a clock."""

from django.conf import settings
from django.db import models


class Ticket(models.Model):
    """A question or complaint from a student, with a conversation and a response deadline."""

    class Category(models.TextChoices):
        """What the ticket is about; helps the office route it."""

        FEES = "fees", "Fees and payments"
        RESULTS = "results", "Results and marks"
        DOCUMENTS = "documents", "Certificates and transcripts"
        REGISTRATION = "registration", "Course registration"
        OTHER = "other", "Something else"

    class Status(models.TextChoices):
        """Where the ticket stands."""

        OPEN = "open", "Waiting for the office"
        ANSWERED = "answered", "Answered"
        CLOSED = "closed", "Closed"

    student = models.ForeignKey("academics.Student", on_delete=models.CASCADE, related_name="tickets")
    category = models.CharField(max_length=14, choices=Category.choices, default=Category.OTHER)
    subject = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    first_response_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Oldest waiting first is applied in the view; default is newest first."""

        ordering = ["-created_at"]


class TicketMessage(models.Model):
    """One message in a ticket, from the student or from staff."""

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    from_staff = models.BooleanField(default=False)
    body = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Oldest first."""

        ordering = ["created_at", "id"]
