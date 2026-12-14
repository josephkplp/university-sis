"""Invoicing, payments and fee clearance."""

import hashlib
import secrets
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from academics.models import Student
from core.exceptions import DomainError
from core.notifications import notify
from core.settings_registry import get_number

from .models import FeeCategory, FeeStructure, Invoice, Payment, PaymentChannel
from .prn import is_valid_prn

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
def record_payment(invoice, amount, method, reference, received_by=None, channel=None):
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
        invoice=invoice, amount=amount, method=method, reference=reference,
        received_by=received_by, channel=channel,
    )
    notify(
        invoice.student.user,
        "Payment received",
        f"{amount:,.0f} received (receipt {receipt_number(payment)}). Balance: {balance(invoice):,.0f}.",
    )

    from automation.engine import emit  # lazy: automation depends on this app

    emit("payment.recorded", invoice.student, invoice=invoice, payment=payment)
    return payment


def receipt_number(payment):
    """Return the receipt number of ``payment``, e.g. ``RCT-000042``."""
    return f"RCT-{payment.pk:06d}"


def invoice_by_prn(prn):
    """Return the invoice that ``prn`` identifies.

    Raises:
        DomainError: the PRN is malformed (bad check digit) or unknown.

    """
    prn = (prn or "").strip()
    if not is_valid_prn(prn):
        raise DomainError("This PRN is not valid. Check the digits and try again.", "bad_prn")
    invoice = Invoice.objects.select_related("student__user", "student__programme__unit", "semester").filter(prn=prn).first()
    if invoice is None:
        raise DomainError("No invoice has this PRN.", "unknown_prn")
    return invoice


def record_payment_by_prn(prn, amount, method, reference, received_by=None, channel=None):
    """Record a payment against the invoice named by ``prn``.

    Returns ``(payment, created)``. When a *channel* repeats a notification it
    already sent (same reference, same invoice, same amount) the earlier payment
    is returned with ``created=False`` so retries are safe; the same reference
    with different details is refused.
    """
    invoice = invoice_by_prn(prn)
    existing = Payment.objects.filter(reference=reference).first()
    if existing and channel is not None:
        if existing.invoice_id == invoice.pk and existing.amount == Decimal(str(amount)):
            return existing, False
    return record_payment(invoice, amount, method, reference, received_by, channel), True


def create_channel(name, kind):
    """Create a payment channel and return ``(channel, secret_key)``; the key is not stored."""
    key = "sis_" + secrets.token_urlsafe(24)
    channel = PaymentChannel.objects.create(
        name=name, kind=kind, key_prefix=key[:8], key_hash=hashlib.sha256(key.encode()).hexdigest()
    )
    return channel, key


def authenticate_channel(key):
    """Return the active channel owning ``key`` (and note its use), or raise ``forbidden``."""
    digest = hashlib.sha256((key or "").encode()).hexdigest()
    channel = PaymentChannel.objects.filter(key_hash=digest, is_active=True).first()
    if channel is None:
        raise DomainError("Unknown or revoked channel key.", "forbidden")
    channel.last_used_at = timezone.now()
    channel.save(update_fields=["last_used_at"])
    return channel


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
