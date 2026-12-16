"""Graduation clearance, document requests and verifiable issued documents."""

from django.conf import settings
from django.db import models


class ClearanceItem(models.Model):
    """One thing a graduating student must have settled (fees, library, department ...).

    Every university defines its own list. ``office_role`` is the role whose
    holders may clear the item; ``check`` says whether the system works it out
    itself (``fees``: no unpaid invoice) or an officer ticks it (``manual``).
    """

    class Rule(models.TextChoices):
        """How the item is decided."""

        MANUAL = "manual", "An officer clears it"
        FEES = "fees", "Automatic: no unpaid invoices"

    code = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=300, blank=True)
    rule = models.CharField(max_length=10, choices=Rule.choices, default=Rule.MANUAL)
    office_role = models.ForeignKey(
        "access.Role", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Only holders of this role may clear the item (empty: any holder of clearance.manage).",
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        """Show in the configured order."""

        ordering = ["order", "name"]

    def __str__(self):
        """Return the item name."""
        return self.name


class ClearanceStatus(models.Model):
    """Whether one student is cleared on one item, who decided and any note."""

    student = models.ForeignKey("academics.Student", on_delete=models.CASCADE, related_name="clearances")
    item = models.ForeignKey(ClearanceItem, on_delete=models.CASCADE, related_name="statuses")
    cleared = models.BooleanField(default=False)
    note = models.CharField(max_length=300, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """One row per student per item."""

        constraints = [models.UniqueConstraint(fields=["student", "item"], name="uniq_clearance")]


class IssuedDocument(models.Model):
    """An official document with a public verification code (printed as a QR code).

    ``snapshot`` freezes what was true on the day of issue, so a later change
    to the grading scale cannot silently alter a certificate already handed out.
    """

    class Kind(models.TextChoices):
        """Type of document."""

        TRANSCRIPT = "transcript", "Official transcript"
        CERTIFICATE = "certificate", "Degree certificate"
        LETTER = "letter", "Letter of completion"
        RESULTS = "results", "Statement of results"

    code = models.CharField(max_length=12, unique=True)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    student = models.ForeignKey("academics.Student", on_delete=models.PROTECT, related_name="documents")
    snapshot = models.JSONField()
    issued_at = models.DateTimeField(auto_now_add=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    revoked = models.BooleanField(default=False)
    revoked_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        """Newest first."""

        ordering = ["-issued_at"]


class DocumentRequest(models.Model):
    """A student's request for a document and how they want to receive it.

    The student sees every status change, so there is never a silent wait.
    """

    class Status(models.TextChoices):
        """Where the request is."""

        SUBMITTED = "submitted", "Waiting for approval"
        REJECTED = "rejected", "Rejected"
        APPROVED = "approved", "Approved - being prepared"
        READY = "ready", "Ready"
        DISPATCHED = "dispatched", "Sent by courier"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Delivery(models.TextChoices):
        """How the student receives it."""

        DOWNLOAD = "download", "Digital copy (verifiable)"
        COLLECT = "collect", "Collect from the registry"
        COURIER = "courier", "Courier to my address"

    student = models.ForeignKey("academics.Student", on_delete=models.CASCADE, related_name="document_requests")
    kind = models.CharField(max_length=12, choices=IssuedDocument.Kind.choices)
    delivery = models.CharField(max_length=10, choices=Delivery.choices)
    address = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED)
    tracking_ref = models.CharField(max_length=100, blank=True)
    note = models.CharField(max_length=500, blank=True)
    document = models.ForeignKey(IssuedDocument, null=True, blank=True, on_delete=models.SET_NULL, related_name="requests")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]


class DocumentEvent(models.Model):
    """One line of a request's timeline: what happened, when and who did it."""

    request = models.ForeignKey(DocumentRequest, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=12)
    note = models.CharField(max_length=500, blank=True)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Oldest first."""

        ordering = ["at", "id"]
