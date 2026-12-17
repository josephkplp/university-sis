"""Invoicing, payments and fee clearance."""

import hashlib
import secrets
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from academics.models import Student
from core.exceptions import DomainError
from core.notifications import notify
from core.settings_registry import get_number, get_setting

from .models import FeeCategory, FeeStructure, Invoice, Payment, PaymentChannel, PaymentReference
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


def generate_reference(invoice, amount=None):
    """Create a PRN for ``amount`` (default: the whole balance) on ``invoice``.

    Any earlier unpaid PRN of the invoice is cancelled so that only one is live.

    Raises:
        DomainError: nothing is owed, or the amount is not between 0 and the balance.

    """
    owed = balance(invoice)
    if owed <= 0:
        raise DomainError("This invoice is fully paid.", "nothing_owed")
    amount = owed if amount in (None, "") else Decimal(str(amount))
    if amount <= 0 or amount > owed:
        raise DomainError(f"Choose an amount above 0 and up to {owed:,.0f}.", "bad_amount")
    days = float(get_number("fees.prn_valid_days"))
    with transaction.atomic():
        invoice.references.filter(status=PaymentReference.Status.PENDING).update(
            status=PaymentReference.Status.CANCELLED
        )
        return PaymentReference.objects.create(
            invoice=invoice, amount=amount, expires_at=timezone.now() + timedelta(days=days)
        )


def reference_by_prn(prn, *, allow_paid=False):
    """Return the live ``PaymentReference`` for ``prn``.

    Raises:
        DomainError: ``bad_prn`` (mistyped), ``unknown_prn``, ``prn_paid``
            (unless ``allow_paid``), ``prn_replaced`` or ``prn_expired``.

    """
    prn = (prn or "").strip()
    if not is_valid_prn(prn):
        raise DomainError("This PRN is not valid. Check the digits and try again.", "bad_prn")
    ref = (
        PaymentReference.objects.select_related("invoice__student__user", "invoice__student__programme__unit", "invoice__semester")
        .filter(prn=prn).first()
    )
    if ref is None:
        raise DomainError("No invoice has this PRN.", "unknown_prn")
    if ref.status == PaymentReference.Status.PAID and not allow_paid:
        raise DomainError("This PRN has already been paid.", "prn_paid")
    if ref.status == PaymentReference.Status.CANCELLED:
        raise DomainError("This PRN was replaced by a newer one. Ask the student for the latest PRN.", "prn_replaced")
    if ref.status == PaymentReference.Status.PENDING and ref.expires_at < timezone.now():
        raise DomainError("This PRN has expired. The student can generate a new one.", "prn_expired")
    return ref


@transaction.atomic
def record_payment_by_prn(prn, amount, method, reference, received_by=None, channel=None):
    """Record the payment a PRN was generated for and mark the PRN paid.

    The amount must equal the PRN's amount. Returns ``(payment, created)``.
    When a *channel* repeats a notification it already sent (same reference,
    same PRN) the earlier payment is returned with ``created=False`` so
    retries are safe.
    """
    existing = Payment.objects.filter(reference=reference).select_related("prn_reference").first()
    if existing is not None and channel is not None:
        ref = getattr(existing, "prn_reference", None)
        if ref is not None and ref.prn == (prn or "").strip() and existing.amount == Decimal(str(amount)):
            return existing, False
    ref = reference_by_prn(prn)
    ref = PaymentReference.objects.select_for_update().get(pk=ref.pk)
    if ref.status != PaymentReference.Status.PENDING:
        raise DomainError("This PRN is no longer open for payment.", "prn_paid")
    if Decimal(str(amount)) != ref.amount:
        raise DomainError(f"This PRN is for exactly {ref.amount:,.0f}.", "wrong_amount")
    payment = record_payment(ref.invoice, ref.amount, method, reference, received_by, channel)
    ref.status, ref.paid_at, ref.payment = PaymentReference.Status.PAID, timezone.now(), payment
    ref.save(update_fields=["status", "paid_at", "payment"])
    return payment, True


def sandbox_pay(ref, method="mobile_money"):
    """Simulate the partner's payment notice for ``ref`` (demo/testing only; callers must check the setting).

    It goes through exactly the same code as a real channel, so what the
    student sees (balance falls, receipt, notification, core courses) is real.
    """
    channel, _ = PaymentChannel.objects.get_or_create(
        name="Sandbox", defaults={"kind": method, "key_prefix": "sandbox", "key_hash": hashlib.sha256(b"sandbox").hexdigest()}
    )
    channel.is_active = False  # the sandbox has no usable key: it can only be reached through this function
    channel.save(update_fields=["is_active"])
    return record_payment_by_prn(ref.prn, ref.amount, channel.kind, f"SBX-{secrets.token_hex(5).upper()}", channel=channel)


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
    return False, f"Fees not cleared: {required.normalize():f}% of the invoice must be paid before registering."


def plans():
    """Return the university's payment plans as ``{code: (label, deposit %, parts, gap days)}``."""
    out = {}
    for line in get_setting("fees.payment_plans"):
        code, label, dep, parts, gap = (b.strip() for b in line.split("|"))
        out[code] = (label, int(dep), int(parts), int(gap))
    return out


def payment_schedule(invoice):
    """Return the schedule of ``invoice``: due date, amount and whether each part is covered.

    ``full`` has one part. Any other plan is one the university defined in
    ``fees.payment_plans``: a deposit due within ``fees.deposit_days`` of choosing it, then
    equal parts spaced by the plan's gap. Money paid is counted against the parts in order,
    and the last part takes any rounding difference so the parts add up to the invoice.
    """
    total, paid = invoice.amount, amount_paid(invoice)
    plan = plans().get(invoice.plan)
    if plan is None:
        parts = [("Full payment", invoice.due_date, total)]
    else:
        _, pct, count, gap = plan
        start = (invoice.plan_chosen_on or timezone.localdate()) + timedelta(days=int(get_setting("fees.deposit_days")))
        deposit = (total * Decimal(pct) / 100).quantize(Decimal("1"))
        rest = total - deposit
        each = (rest / count).quantize(Decimal("1"))
        parts = [("Deposit", start, deposit)]
        for i in range(1, count + 1):
            amount = each if i < count else (rest - each * (count - 1)).quantize(Decimal("1"))
            parts.append((f"Instalment {i} of {count}", start + timedelta(days=i * gap), amount))
    schedule, remaining = [], paid
    for label, due, amount in parts:
        covered = min(remaining, amount)
        remaining -= covered
        schedule.append({"label": label, "due": due, "amount": str(amount), "paid": str(covered), "done": covered >= amount})
    return schedule


@transaction.atomic
def choose_plan(invoice, plan):
    """Let the student pick ``full`` or one of the university's own plans, before any payment.

    Raises:
        DomainError: ``bad_plan`` (not one of this university's plans) or ``plan_locked``
            (money has already been paid, so the plan cannot change).

    """
    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if plan != "full" and plan not in plans():
        raise DomainError("That is not a payment plan this university offers.", "bad_plan")
    if amount_paid(invoice) > 0:
        raise DomainError("The plan cannot change once a payment has been made.", "plan_locked")
    invoice.plan = plan
    invoice.plan_chosen_on = timezone.localdate()
    invoice.save(update_fields=["plan", "plan_chosen_on"])
    return invoice
