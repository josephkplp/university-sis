"""Approval flows (configured by each university) and the requests that use them."""

from django.conf import settings
from django.db import models


class ApprovalFlow(models.Model):
    """The chain of approvals a university requires for one kind of action.

    ``action`` is one of the codes registered in ``approvals.registry``
    (e.g. ``results.approve``). The university decides how many steps there
    are and which role must approve at each step.
    """

    action = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        """Return the flow name."""
        return self.name


class ApprovalStep(models.Model):
    """One step of a flow: the holder of ``role`` over the subject's unit must approve."""

    flow = models.ForeignKey(ApprovalFlow, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveSmallIntegerField()
    role = models.ForeignKey("access.Role", on_delete=models.PROTECT, related_name="approval_steps")
    label = models.CharField(max_length=100, blank=True)

    class Meta:
        """Steps run in order; each order number appears once per flow."""

        ordering = ["flow", "order"]
        constraints = [models.UniqueConstraint(fields=["flow", "order"], name="uniq_flow_step_order")]


class ApprovalRequest(models.Model):
    """One request moving through a flow.

    ``subject_unit`` is where the request happens in the hierarchy, so the
    approver must hold the step's role at that unit or above it. ``steps`` is a
    snapshot of the flow when the request was made, so later edits to the flow
    never change a request already in progress.
    """

    class Status(models.TextChoices):
        """Where the request stands."""

        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    action = models.CharField(max_length=60)
    summary = models.CharField(max_length=300)
    payload = models.JSONField(default=dict, blank=True)
    subject_unit = models.ForeignKey("academics.OrgUnit", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    steps = models.JSONField(default=list)  # [{"order":1,"role":"registrar","label":"..."}]
    current_step = models.PositiveSmallIntegerField(default=0)  # index into ``steps``
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]


class ApprovalDecision(models.Model):
    """One approve/reject decision on a request."""

    request = models.ForeignKey(ApprovalRequest, on_delete=models.CASCADE, related_name="decisions")
    step_index = models.PositiveSmallIntegerField()
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    approved = models.BooleanField()
    note = models.CharField(max_length=500, blank=True)
    decided_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Oldest first."""

        ordering = ["decided_at"]
