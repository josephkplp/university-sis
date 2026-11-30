"""Default rules for a new university."""

from .models import AutomationRule

DEFAULT_RULES = [
    ("Issue invoice on admission", "student.admitted", "issue_invoice", {"due_days": 30}, 1),
    (
        "Welcome message", "student.admitted", "send_notification",
        {"title": "Welcome", "body": "You are admitted. Confirm your details and check your invoice."}, 2,
    ),
    ("Enrol core courses once cleared", "payment.recorded", "enrol_core_courses", {}, 1),
]


def seed_default_rules():
    """Create starting rules if the university has none; the university can change them freely."""
    if AutomationRule.objects.exists():
        return
    for name, trigger, action, config, order in DEFAULT_RULES:
        AutomationRule.objects.create(name=name, trigger=trigger, action=action, config=config, order=order)
