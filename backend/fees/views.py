"""API for fee categories, structures, invoices and payments."""

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Semester, Student
from academics.views import GlobalConfigViewSet
from access.mixins import UnitScopedWriteMixin
from access.permissions import IsStudent, PermAccess, perm_required
from access.services import require, scope_for

from . import services
from .models import FeeCategory, FeeStructure, Invoice
from .serializers import (
    FeeCategorySerializer,
    FeeStructureSerializer,
    InvoiceSerializer,
    PaymentInputSerializer,
    PaymentSerializer,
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

    queryset = Invoice.objects.select_related("student__programme__unit")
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
        qs = Invoice.objects.filter(student=request.user.student).select_related("student")
        return Response(InvoiceSerializer(qs, many=True).data)
