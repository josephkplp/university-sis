"""Fee categories, fee structures, invoices and payments."""

from django.conf import settings
from django.db import models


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
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """One invoice per student per semester."""

        constraints = [models.UniqueConstraint(fields=["student", "semester"], name="uniq_invoice")]
        ordering = ["-issued_at"]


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
    received_at = models.DateTimeField(auto_now_add=True)
