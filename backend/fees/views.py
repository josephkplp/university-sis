"""API for fee categories, structures, invoices and payments."""

from django.conf import settings as django_settings
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Semester, Student
from academics.views import GlobalConfigViewSet
from access.mixins import UnitScopedWriteMixin
from access.permissions import IsStudent, PermAccess, perm_required
from access.services import require, scope_for
from core.exceptions import DomainError
from core.settings_registry import get_setting

from . import services
from .models import FeeCategory, FeeStructure, Invoice, PaymentChannel
from .serializers import (
    ChannelSerializer,
    FeeCategorySerializer,
    FeeStructureSerializer,
    GenerateInputSerializer,
    InvoiceSerializer,
    PaymentInputSerializer,
    PaymentSerializer,
    PrnPaymentInputSerializer,
    ReferenceSerializer,
)


class FeeCategoryViewSet(GlobalConfigViewSet):
    """Fee categories: every university defines its own."""

    queryset = FeeCategory.objects.all()
    serializer_class = FeeCategorySerializer
    write_perm = "fees.manage"


class FeeStructureViewSet(UnitScopedWriteMixin, viewsets.ModelViewSet):
    """Fee structures, limited to programmes inside the user's scope."""

    queryset = FeeStructure.objects.select_related("programme__unit")
    serializer_class = FeeStructureSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "fees.view"
    write_perm = "fees.manage"

    def get_queryset(self):
        """Limit to programmes in the user's fee scope."""
        return scope_for(self.request.user, "fees.view").filter(super().get_queryset(), "programme__unit__path")

    def unit_of_data(self, data):
        """Return the unit of the programme named in the data."""
        return data["programme"].unit

    def unit_of_instance(self, instance):
        """Return the unit of the structure's programme."""
        return instance.programme.unit


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    """Invoices for finance staff, with issue and record-payment actions."""

    queryset = Invoice.objects.select_related("student__programme__unit").prefetch_related("references", "payments")
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "fees.view"
    write_perm = "fees.manage"

    def get_queryset(self):
        """Limit to the user's scope (payments use ``payments.record``) and apply filters."""
        code = "payments.record" if getattr(self, "action", "") == "payments" else "fees.view"
        qs = scope_for(self.request.user, code).filter(super().get_queryset(), "student__programme__unit__path")
        for param, field in (("student", "student_id"), ("semester", "semester_id")):
            value = self.request.query_params.get(param)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    @action(detail=False, methods=["post"], url_path="issue", permission_classes=[perm_required("fees.manage")])
    def issue(self, request):
        """Issue invoices for one student (``student``) or all in scope (``semester`` only)."""
        semester = get_object_or_404(Semester, pk=request.data.get("semester"))
        student_id = request.data.get("student")
        if student_id:
            student = get_object_or_404(Student.objects.select_related("programme__unit"), pk=student_id)
            require(request.user, "fees.manage", student.programme.unit)
            invoice = services.issue_invoice(student, semester, request.data.get("due_date"))
            return Response(InvoiceSerializer(invoice).data, status=201)
        created = services.issue_invoices_for_semester(semester, request.data.get("due_date"))
        return Response({"created": created}, status=201)

    @action(detail=True, methods=["post"], permission_classes=[perm_required("payments.record")])
    def payments(self, request, pk=None):
        """Record a payment against this invoice."""
        data = PaymentInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        payment = services.record_payment(self.get_object(), received_by=request.user, **data.validated_data)
        return Response(PaymentSerializer(payment).data, status=201)


class MyInvoicesView(APIView):
    """``GET /api/me/invoices/`` - the signed-in student's invoices."""

    permission_classes = [IsStudent]

    def get(self, request):
        """List own invoices with paid and outstanding amounts."""
        qs = Invoice.objects.filter(student=request.user.student).select_related("student").prefetch_related("references", "payments")
        return Response(InvoiceSerializer(qs, many=True).data)


class MyPaymentInfoView(APIView):
    """``GET /api/me/payment-info/`` - how a student pays: the university's own instructions."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return the instructions text shown under the PRN."""
        return Response({
            "instructions": get_setting("fees.payment_instructions"),
            "plans": [{"code": c, "label": v[0]} for c, v in services.plans().items()],
        })


class GeneratePrnView(APIView):
    """``POST /api/me/invoices/<id>/prn/`` - the student generates a PRN for part or all of an invoice."""

    permission_classes = [IsStudent]

    def post(self, request, pk):
        """Body: optional ``amount`` (defaults to the full balance). Cancels the invoice's earlier unpaid PRN."""
        invoice = get_object_or_404(Invoice.objects.filter(student=request.user.student), pk=pk)
        data = GenerateInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        ref = services.generate_reference(invoice, data.validated_data.get("amount"))
        return Response(ReferenceSerializer(ref).data, status=201)


class ChoosePlanView(APIView):
    """``POST /api/me/invoices/<id>/plan/`` - the student chooses to pay in full or in instalments."""

    permission_classes = [IsStudent]

    def post(self, request, pk):
        """Body: ``plan`` is ``full`` or ``instalments``. Refused once any money has been paid."""
        invoice = get_object_or_404(Invoice.objects.filter(student=request.user.student), pk=pk)
        invoice = services.choose_plan(invoice, request.data.get("plan"))
        return Response(InvoiceSerializer(invoice).data)


class SandboxPayView(APIView):
    """``POST /api/me/prn/<prn>/sandbox-pay/`` - demo only: pretend the bank reported this PRN as paid.

    Available only when the server runs with ``PAYMENTS_SANDBOX=1``. It uses the
    same code as a real bank notice, so the whole automatic flow can be shown
    without a live payment partner.
    """

    permission_classes = [IsStudent]

    def post(self, request, prn):
        """Complete the student's own PRN as if paid by mobile money."""
        if not django_settings.PAYMENTS_SANDBOX:
            raise DomainError("The payment sandbox is switched off on this server.", "sandbox_off")
        ref = services.reference_by_prn(prn)
        if ref.invoice.student_id != request.user.student.pk:
            raise DomainError("This is not your PRN.", "forbidden")
        payment, _ = services.sandbox_pay(ref)
        return Response(PaymentSerializer(payment).data, status=201)


class PrnPaymentView(APIView):
    """``POST /api/payments/by-prn/`` - finance staff record a payment (e.g. cash at the bursar) against a student's PRN."""

    permission_classes = [IsAuthenticated, perm_required("payments.record")]

    def post(self, request):
        """Record the payment; the amount must equal the PRN's amount."""
        data = PrnPaymentInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        ref = services.reference_by_prn(values["prn"])
        require(request.user, "payments.record", ref.invoice.student.programme.unit)
        payment, _ = services.record_payment_by_prn(
            values["prn"], values["amount"], values["method"], values["reference"], received_by=request.user
        )
        return Response(PaymentSerializer(payment).data, status=201)


class PrnLookupView(APIView):
    """``GET /api/payments/prn/<prn>/`` - finance staff check what a PRN is for before taking money."""

    permission_classes = [IsAuthenticated, perm_required("payments.record")]

    def get(self, request, prn):
        """Return the payer, semester and amount behind ``prn``."""
        ref = services.reference_by_prn(prn)
        require(request.user, "payments.record", ref.invoice.student.programme.unit)
        return Response(_prn_summary(ref))


def _prn_summary(ref):
    """Return the minimum a bank teller needs to see: payer name, semester, the exact amount and expiry."""
    return {
        "prn": ref.prn,
        "payer": ref.invoice.student.user.full_name,
        "student_number": ref.invoice.student.student_number,
        "semester": str(ref.invoice.semester),
        "amount": str(ref.amount),
        "invoice_balance": str(services.balance(ref.invoice)),
        "expires_at": ref.expires_at,
    }


class ChannelViewSet(viewsets.ModelViewSet):
    """Bank and mobile-money channels (``channels.manage``): create (key shown once), list, revoke."""

    queryset = PaymentChannel.objects.all().order_by("name")
    serializer_class = ChannelSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "channels.manage"
    write_perm = "channels.manage"
    http_method_names = ["get", "post", "delete", "head", "options"]

    def create(self, request, *args, **kwargs):
        """Create a channel and return its secret key once."""
        data = self.get_serializer(data=request.data)
        data.is_valid(raise_exception=True)
        channel, key = services.create_channel(data.validated_data["name"], data.validated_data["kind"])
        body = ChannelSerializer(channel).data
        body["key"] = key
        return Response(body, status=201)

    def perform_destroy(self, instance):
        """Revoke instead of deleting so past payments keep their channel."""
        instance.is_active = False
        instance.save(update_fields=["is_active"])


class _ChannelView(APIView):
    """Base for the partner-facing API: no user login, ``Authorization: Channel <key>`` instead."""

    authentication_classes = []
    permission_classes = [AllowAny]

    kinds = ("bank", "mobile_money")

    def channel(self, request):
        """Authenticate the calling channel from its header; only the kinds this view serves are allowed."""
        header = request.headers.get("Authorization", "")
        scheme, _, key = header.partition(" ")
        if scheme.lower() != "channel" or not key:
            raise DomainError("Send 'Authorization: Channel <key>'.", "forbidden")
        channel = services.authenticate_channel(key.strip())
        if channel.kind not in self.kinds:
            raise DomainError("This key is not allowed to use this endpoint.", "forbidden")
        return channel


class ChannelPrnView(_ChannelView):
    """``GET /api/channel/prn/<prn>/`` - the bank validates a PRN and learns the payer, exact amount and expiry."""

    def get(self, request, prn):
        """Return the PRN summary for an authenticated channel."""
        self.channel(request)
        return Response(_prn_summary(services.reference_by_prn(prn)))


class ChannelPaymentView(_ChannelView):
    """``POST /api/channel/payments/`` - the bank reports a payment against a PRN (safe to retry)."""

    def post(self, request):
        """Record the payment; a repeated notification returns the first receipt with status 200."""
        channel = self.channel(request)
        data = PrnPaymentInputSerializer(data={**request.data, "method": channel.kind})
        data.is_valid(raise_exception=True)
        values = data.validated_data
        payment, created = services.record_payment_by_prn(
            values["prn"], values["amount"], channel.kind, values["reference"], channel=channel
        )
        return Response(PaymentSerializer(payment).data, status=201 if created else 200)
