"""Invoicing, payments and fee clearance."""

from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from academics.models import Student
from core.exceptions import DomainError
from core.settings_registry import get_number

from .models import FeeCategory, FeeStructure, Invoice, Payment

DEFAULT_CATEGORY_CODE = "standard"


def amount_paid(invoice):
    """Return the total paid so far against ``invoice``."""
    return invoice.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0")


def balance(invoice):
    """Return what is still owed on ``invoice``."""
    return invoice.amount - amount_paid(invoice)


def seed_default_category():
    """Create the starting "Standard" fee category if the university has none."""
    FeeCategory.objects.get_or_create(code=DEFAULT_CATEGORY_CODE, defaults={"name": "Standard"})


def category_for(student):
    """Return the student's fee category, or the university's default one."""
    return student.fee_category or FeeCategory.objects.filter(code=DEFAULT_CATEGORY_CODE).first()


def _structure_for(student, semester):
    """Return the fee structure that applies to ``student`` in ``semester`` (or None)."""
    category = category_for(student)
    if category is None:
        return None
    return FeeStructure.objects.filter(programme=student.programme, semester=semester, category=category).first()


def issue_invoice(student, semester, due_date=None):
    """Issue the semester invoice for one student from their fee category's structure.

    Raises:
        DomainError: no fee structure applies, or the invoice already exists.

    """
    structure = _structure_for(student, semester)
    if structure is None:
        raise DomainError("No fee structure for this programme, semester and fee category.", "no_fee_structure")
    if Invoice.objects.filter(student=student, semester=semester).exists():
        raise DomainError("This student already has an invoice for the semester.", "invoice_exists")
    return Invoice.objects.create(student=student, semester=semester, amount=structure.amount, due_date=due_date)


@transaction.atomic
def issue_invoices_for_semester(semester, due_date=None):
    """Invoice every active student that has a fee structure and no invoice yet.

    Returns the number of invoices created.
    """
    created = 0
    students = Student.objects.filter(status=Student.Status.ACTIVE).select_related("programme", "fee_category")
    for student in students:
        has_invoice = Invoice.objects.filter(student=student, semester=semester).exists()
        if _structure_for(student, semester) and not has_invoice:
            issue_invoice(student, semester, due_date)
            created += 1
    return created


@transaction.atomic
def record_payment(invoice, amount, method, reference, received_by):
    """Record a payment; refuse non-positive, duplicate or over-payments.

    The invoice row is locked while checking the balance so two simultaneous
    payments cannot together exceed what is owed. After the payment is saved
    the ``payment.recorded`` automation rules run (e.g. enrol core courses).
    """
    amount = Decimal(str(amount))
    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if amount <= 0:
        raise DomainError("Payment must be greater than zero.", "bad_amount")
    if Payment.objects.filter(reference=reference).exists():
        raise DomainError("A payment with this reference already exists.", "duplicate_reference")
    if amount > balance(invoice):
        raise DomainError("Payment is more than the outstanding balance.", "overpayment")
    payment = Payment.objects.create(
        invoice=invoice, amount=amount, method=method, reference=reference, received_by=received_by
    )

    from automation.engine import emit  # lazy: automation depends on this app

    emit("payment.recorded", invoice.student, invoice=invoice, payment=payment)
    return payment


def fee_clearance(student, semester):
    """Return ``(cleared, reason)`` for course registration.

    * No applicable fee structure and no invoice -> cleared (the university
      does not charge that student through the system).
    * Structure exists but no invoice yet -> not cleared.
    * Otherwise the share paid must reach the university's
      ``fees.clearance_percent`` setting.
    """
    invoice = Invoice.objects.filter(student=student, semester=semester).first()
    if invoice is None:
        if _structure_for(student, semester):
            return False, "Your semester invoice has not been issued yet. Contact the finance office."
        return True, ""

    required = get_number("fees.clearance_percent")
    if invoice.amount == 0:
        return True, ""
    paid_percent = amount_paid(invoice) * 100 / invoice.amount
    if paid_percent >= required:
        return True, ""
    return False, f"Fees not cleared: {required.normalize()}% of the invoice must be paid before registering."
