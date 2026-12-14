"""Serializers for help-desk tickets."""

from rest_framework import serializers

from . import services
from .models import Ticket, TicketMessage


class MessageSerializer(serializers.ModelSerializer):
    """One message of a ticket."""

    author_name = serializers.SerializerMethodField()

    class Meta:
        """Read-only."""

        model = TicketMessage
        fields = ("id", "author_name", "from_staff", "body", "created_at")
        read_only_fields = fields

    def get_author_name(self, obj):
        """Return the author's name, or a generic label for staff replies to keep offices anonymous."""
        return "Student" if not obj.from_staff else "Office"


class TicketSerializer(serializers.ModelSerializer):
    """A ticket with its conversation, deadline and overdue flag."""

    messages = MessageSerializer(many=True, read_only=True)
    category_label = serializers.CharField(source="get_category_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    student_number = serializers.CharField(source="student.student_number", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    respond_by = serializers.SerializerMethodField()
    overdue = serializers.SerializerMethodField()

    class Meta:
        """Read-only; written through the services."""

        model = Ticket
        fields = (
            "id", "student_number", "student_name", "category", "category_label", "subject", "status",
            "status_label", "created_at", "updated_at", "first_response_at", "respond_by", "overdue", "messages",
        )
        read_only_fields = fields

    def get_respond_by(self, obj):
        """Return the first-reply deadline."""
        return services.due_at(obj)

    def get_overdue(self, obj):
        """Return True if the office has missed the first-reply deadline."""
        return services.is_overdue(obj)


class NewTicketSerializer(serializers.Serializer):
    """What a student sends to open a ticket."""

    category = serializers.ChoiceField(choices=Ticket.Category.choices)
    subject = serializers.CharField(max_length=200)
    body = serializers.CharField(max_length=4000)


class ReplySerializer(serializers.Serializer):
    """A reply body (and, for staff, whether to close)."""

    body = serializers.CharField(max_length=4000)
    close = serializers.BooleanField(required=False, default=False)
