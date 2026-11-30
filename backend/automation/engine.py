"""Runs the rules matching an event."""

from django.db import transaction

from core.exceptions import DomainError

from .actions import ACTIONS
from .models import AutomationLog, AutomationRule


def emit(trigger, student, **context):
    """Run every enabled rule for ``trigger``.

    A failing rule never breaks the event that caused it (e.g. a payment is
    still recorded): the failure is written to ``AutomationLog`` instead, in
    its own savepoint so the database stays consistent.
    """
    for rule in AutomationRule.objects.filter(trigger=trigger, is_enabled=True):
        action = ACTIONS.get(rule.action)
        try:
            if action is None:
                raise DomainError(f"Unknown action '{rule.action}'.", "unknown_action")
            with transaction.atomic():
                message = action(student, rule.config, context)
            AutomationLog.objects.create(rule=rule, trigger=trigger, student=student, ok=True, message=message[:500])
        except Exception as exc:  # noqa: BLE001 - one bad rule must not stop the others
            text = exc.message if isinstance(exc, DomainError) else f"{type(exc).__name__}: {exc}"
            AutomationLog.objects.create(rule=rule, trigger=trigger, student=student, ok=False, message=text[:500])
