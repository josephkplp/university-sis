"""Starting, deciding and listing approval requests."""

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from access.services import current_assignments
from core.exceptions import DomainError
from core.notifications import notify

from . import registry
from .models import ApprovalDecision, ApprovalFlow, ApprovalRequest, ApprovalStep


def seed_default_flows():
    """Create a one-step flow (registrar approves) for every registered action."""
    from access.models import Role

    registrar = Role.objects.filter(code="registrar").first()
    for action, info in registry.ACTIONS.items():
        flow, created = ApprovalFlow.objects.get_or_create(action=action, defaults={"name": info["label"]})
        if created and registrar:
            ApprovalStep.objects.create(flow=flow, order=1, role=registrar, label="Registrar")


def holds_step_role(user, role_code, unit):
    """Return True if ``user`` currently holds ``role_code`` at ``unit`` or above (or university-wide)."""
    for assignment in current_assignments(user):
        if assignment.role.code != role_code:
            continue
        if assignment.unit is None or unit is None or unit.path.startswith(assignment.unit.path):
            return True
    return False


def _step_holders(step, unit):
    """Return users who can act on ``step`` for ``unit`` (used for notifications)."""
    from accounts.models import User

    users = User.objects.filter(assignments__role__code=step["role"], assignments__is_active=True).distinct()
    return [u for u in users if holds_step_role(u, step["role"], unit)]


@transaction.atomic
def start(action, requested_by, summary, subject_unit=None, payload=None):
    """Open an approval request for ``action`` using the university's current flow.

    Raises:
        DomainError: unknown action, or the university has no active flow with
            steps for it (nothing is ever approved by default).

    """
    if action not in registry.ACTIONS:
        raise DomainError(f"Unknown approval action '{action}'.", "unknown_action")
    flow = ApprovalFlow.objects.filter(action=action, is_active=True).first()
    steps = list(flow.steps.select_related("role")) if flow else []
    if not steps:
        raise DomainError("No approval flow is configured for this action. Ask the administrator.", "no_flow")
    request = ApprovalRequest.objects.create(
        action=action,
        summary=summary,
        payload=payload or {},
        subject_unit=subject_unit,
        requested_by=requested_by,
        steps=[{"order": s.order, "role": s.role.code, "label": s.label or s.role.name} for s in steps],
    )
    _notify_current(request)
    return request


def _notify_current(request):
    """Tell the people who must act on the current step."""
    step = request.steps[request.current_step]
    for user in _step_holders(step, request.subject_unit):
        if user.id != request.requested_by_id:
            notify(user, "Approval needed", f"{request.summary} ({step['label']})")


def can_act(user, request):
    """Return True if ``user`` may decide the request's current step right now."""
    if request.status != ApprovalRequest.Status.PENDING:
        return False
    if user.id == request.requested_by_id:
        return False  # segregation of duties: you cannot approve your own request
    if request.decisions.filter(decided_by=user, approved=True).exists():
        return False  # nor can one person approve two steps of the same request
    step = request.steps[request.current_step]
    return holds_step_role(user, step["role"], request.subject_unit)


def inbox(user):
    """Return pending requests the user can act on now."""
    pending = ApprovalRequest.objects.filter(status=ApprovalRequest.Status.PENDING).select_related("requested_by")
    return [r for r in pending if can_act(user, r)]


@transaction.atomic
def decide(request, user, approved, note=""):
    """Approve or reject the current step. The last approval runs the action handler.

    A rejection ends the request and runs the rejection handler (if any).
    """
    request = ApprovalRequest.objects.select_for_update().get(pk=request.pk)
    if not can_act(user, request):
        raise DomainError("You cannot decide this request.", "cannot_decide")
    ApprovalDecision.objects.create(
        request=request, step_index=request.current_step, decided_by=user, approved=approved, note=note
    )
    info = registry.ACTIONS[request.action]
    if not approved:
        request.status = ApprovalRequest.Status.REJECTED
        request.completed_at = timezone.now()
        request.save(update_fields=["status", "completed_at"])
        handler = registry.load(info["on_rejected"])
        if handler:
            handler(request, user, note)
        notify(request.requested_by, "Request rejected", f"{request.summary}: {note}".strip(": "))
        return request
    if request.current_step + 1 < len(request.steps):
        request.current_step += 1
        request.save(update_fields=["current_step"])
        _notify_current(request)
        return request
    request.status = ApprovalRequest.Status.APPROVED
    request.completed_at = timezone.now()
    request.save(update_fields=["status", "completed_at"])
    registry.load(info["on_approved"])(request, user)
    notify(request.requested_by, "Request approved", request.summary)
    return request


@transaction.atomic
def cancel(request, user):
    """Let the requester withdraw a pending request."""
    request = ApprovalRequest.objects.select_for_update().get(pk=request.pk)
    if request.requested_by_id != user.id:
        raise DomainError("Only the requester can cancel.", "not_yours")
    if request.status != ApprovalRequest.Status.PENDING:
        raise DomainError("Only pending requests can be cancelled.", "not_pending")
    request.status = ApprovalRequest.Status.CANCELLED
    request.completed_at = timezone.now()
    request.save(update_fields=["status", "completed_at"])
    handler = registry.load(registry.ACTIONS[request.action]["on_rejected"])
    if handler:
        handler(request, user, "Cancelled by requester")
    return request


def visible_to(user):
    """Return requests the user made or may act on (for the "all my requests" view)."""
    mine = Q(requested_by=user)
    ids = [r.id for r in inbox(user)]
    return ApprovalRequest.objects.filter(mine | Q(id__in=ids)).distinct()
