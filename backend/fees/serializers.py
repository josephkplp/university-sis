"""Serializers for fees, invoices and payments."""

from rest_framework import serializers

from . import services
from .models import FeeCategory, FeeStructure, Invoice, Payment, PaymentChannel


class FeeCategorySerializer(serializers.ModelSerializer):
    """A group of students who pay the same fees."""

    class Meta:
        """All fields."""

        model = FeeCategory
        fields = "__all__"


class FeeStructureSerializer(serializers.ModelSerializer):
    """Fees for a programme in a semester for a category."""

    class Meta:
        """All fields."""

        model = FeeStructure
        fields = "__all__"


class PaymentSerializer(serializers.ModelSerializer):
    """A recorded payment (read-only; created via the service)."""

    receipt_no = serializers.SerializerMethodField()

    class Meta:
        """All fields, none writable."""

        model = Payment
        fields = ("id", "receipt_no", "invoice", "amount", "method", "reference", "received_at")
        read_only_fields = fields

    def get_receipt_no(self, obj):
        """Return the receipt number."""
        return services.receipt_number(obj)


class PaymentInputSerializer(serializers.Serializer):
    """Input for recording a payment."""

    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    method = serializers.ChoiceField(choices=Payment.Method.choices)
    reference = serializers.CharField(max_length=100)


class PrnPaymentInputSerializer(PaymentInputSerializer):
    """Input for recording a payment by PRN (staff screen)."""

    prn = serializers.CharField(max_length=13)


class ChannelSerializer(serializers.ModelSerializer):
    """A payment channel; the secret is never included (it is shown once at creation)."""

    class Meta:
        """Public fields only."""

        model = PaymentChannel
        fields = ("id", "name", "kind", "key_prefix", "is_active", "created_at", "last_used_at")
        read_only_fields = ("id", "key_prefix", "is_active", "created_at", "last_used_at")


class InvoiceSerializer(serializers.ModelSerializer):
    """An invoice with paid and outstanding amounts."""

    paid = serializers.SerializerMethodField()
    balance = serializers.SerializerMethodField()
    student_number = serializers.CharField(source="student.student_number", read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        """Invoice fields plus derived money values and the receipts."""

        model = Invoice
        fields = ("id", "student", "student_number", "semester", "amount", "paid", "balance", "due_date", "prn", "payments")
        read_only_fields = fields

    def get_paid(self, obj):
        """Return the total paid as a string."""
        return str(services.amount_paid(obj))

    def get_balance(self, obj):
        """Return the outstanding balance as a string."""
        return str(services.balance(obj))
