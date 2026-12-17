"""Fee categories, fee structures, invoices and payments."""

from django.conf import settings
from django.db import models

from .prn import generate_prn


class FeeCategory(models.Model):
    """A group of students who pay the same fees (e.g. "Government sponsored", "Private", "International").

    Each university defines its own categories; a student belongs to one.
    """

    name = models.CharField(max_length=100, unique=True)
    code = models.SlugField(max_length=30, unique=True)

    class Meta:
        """Plural name and ordering."""

        verbose_name_plural = "fee categories"
        ordering = ["name"]

    def __str__(self):
        """Return the category name."""
        return self.name


class FeeStructure(models.Model):
    """Fees for a programme in a semester for one fee category."""

    programme = models.ForeignKey("academics.Programme", on_delete=models.CASCADE, related_name="fee_structures")
    semester = models.ForeignKey("academics.Semester", on_delete=models.CASCADE, related_name="fee_structures")
    category = models.ForeignKey(FeeCategory, on_delete=models.PROTECT, related_name="structures")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        """One structure per programme, semester and category."""

        constraints = [
            models.UniqueConstraint(fields=["programme", "semester", "category"], name="uniq_fee_structure")
        ]


class Invoice(models.Model):
    """What one student owes for one semester."""

    student = models.ForeignKey("academics.Student", on_delete=models.CASCADE, related_name="invoices")
    semester = models.ForeignKey("academics.Semester", on_delete=models.PROTECT, related_name="invoices")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField(null=True, blank=True)
    plan = models.CharField(max_length=12, default="full", help_text="full, or instalments (deposit then equal parts)")
    plan_chosen_on = models.DateField(null=True, blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """One invoice per student per semester."""

        constraints = [models.UniqueConstraint(fields=["student", "semester"], name="uniq_invoice")]
        ordering = ["-issued_at"]


class PaymentChannel(models.Model):
    """A bank or mobile-money partner allowed to validate PRNs and report payments.

    The secret key is shown once when the channel is created; only its SHA-256
    hash is stored, so a leaked database does not leak working keys.
    """

    class Kind(models.TextChoices):
        """Type of partner."""

        BANK = "bank", "Bank"
        MOBILE_MONEY = "mobile_money", "Mobile money"
        ADMISSIONS = "admissions", "Admission portal"

    name = models.CharField(max_length=100, unique=True)
    kind = models.CharField(max_length=14, choices=Kind.choices)
    key_prefix = models.CharField(max_length=12)
    key_hash = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """Return the channel name."""
        return self.name


class Payment(models.Model):
    """Money received against an invoice.

    ``reference`` is unique so a payment cannot be recorded twice by mistake
    (it acts as an idempotency key).
    """

    class Method(models.TextChoices):
        """How the money was paid."""

        CASH = "cash", "Cash"
        BANK = "bank", "Bank"
        MOBILE_MONEY = "mobile_money", "Mobile money"

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=14, choices=Method.choices)
    reference = models.CharField(max_length=100, unique=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    channel = models.ForeignKey(
        PaymentChannel, null=True, blank=True, on_delete=models.SET_NULL, related_name="payments"
    )
    received_at = models.DateTimeField(auto_now_add=True)


class PaymentReference(models.Model):
    """A PRN a student generated to pay part or all of an invoice.

    A PRN is for one amount and expires. The bank or mobile-money partner
    validates it, takes exactly that amount and reports back; the payment is
    then recorded automatically and the PRN becomes ``paid``. Generating a new
    PRN for an invoice cancels the earlier unpaid one, so only one is live.
    """

    class Status(models.TextChoices):
        """Life of a PRN."""

        PENDING = "pending", "Waiting for payment"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Replaced by a newer PRN"

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="references")
    prn = models.CharField("Payment Reference Number", max_length=13, unique=True, editable=False)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    payment = models.OneToOneField("Payment", null=True, blank=True, on_delete=models.SET_NULL, related_name="prn_reference")

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        """Give a new reference its PRN, retrying in the unlikely case of a clash."""
        if not self.prn:
            self.prn = generate_prn()
            while PaymentReference.objects.filter(prn=self.prn).exists():
                self.prn = generate_prn()
        super().save(*args, **kwargs)
