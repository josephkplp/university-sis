"""Serializers for clearance, document requests and issued documents."""

from rest_framework import serializers

from . import services
from .models import ClearanceItem, DocumentEvent, DocumentRequest, IssuedDocument


class ClearanceItemSerializer(serializers.ModelSerializer):
    """A clearance item the university requires of its graduates."""

    class Meta:
        """All fields."""

        model = ClearanceItem
        fields = "__all__"


class IssuedDocumentSerializer(serializers.ModelSerializer):
    """An issued document with its printable code and frozen snapshot."""

    printed_code = serializers.SerializerMethodField()
    kind_label = serializers.CharField(source="get_kind_display", read_only=True)

    class Meta:
        """Read-only."""

        model = IssuedDocument
        fields = ("id", "code", "printed_code", "kind", "kind_label", "snapshot", "issued_at", "revoked", "revoked_reason")
        read_only_fields = fields

    def get_printed_code(self, obj):
        """Return the code as ``XXXX-XXXX-XXXX``."""
        return services.pretty_code(obj.code)


class EventSerializer(serializers.ModelSerializer):
    """One line of the request timeline."""

    class Meta:
        """Read-only."""

        model = DocumentEvent
        fields = ("status", "note", "at")
        read_only_fields = fields


class DocumentRequestSerializer(serializers.ModelSerializer):
    """A document request with its timeline and (once issued) the document."""

    kind_label = serializers.CharField(source="get_kind_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    delivery_label = serializers.CharField(source="get_delivery_display", read_only=True)
    events = EventSerializer(many=True, read_only=True)
    document = IssuedDocumentSerializer(read_only=True)
    student_number = serializers.CharField(source="student.student_number", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)

    class Meta:
        """Everything is read-only; requests are made through ``request_document``."""

        model = DocumentRequest
        fields = (
            "id", "student_number", "student_name", "kind", "kind_label", "delivery", "delivery_label", "address",
            "status", "status_label", "tracking_ref", "note", "events", "document", "created_at", "updated_at",
        )
        read_only_fields = fields


class RequestInputSerializer(serializers.Serializer):
    """What a student sends to ask for a document."""

    kind = serializers.ChoiceField(choices=IssuedDocument.Kind.choices)
    delivery = serializers.CharField(max_length=10)
    address = serializers.CharField(allow_blank=True, required=False, max_length=500)
    note = serializers.CharField(allow_blank=True, required=False, max_length=500)


class AdvanceInputSerializer(serializers.Serializer):
    """What the registry sends to move a request along."""

    status = serializers.ChoiceField(choices=["ready", "dispatched", "completed"])
    tracking_ref = serializers.CharField(allow_blank=True, required=False, max_length=100)
    note = serializers.CharField(allow_blank=True, required=False, max_length=500)
