"""The parts of the system a university can switch on or off.

A university rarely replaces everything at once, and may already run a part
well (for example its own admission portal). Each *module* below can be added
or left out. The people, structure, roles, settings and approvals underneath
are always present. A module's pages disappear and its API answers
``module_disabled`` while it is off; nothing is deleted, so switching it back on
restores it.
"""

import re

from core.exceptions import DomainError

# key -> (name, what it gives, modules it needs, API paths it owns as regular expressions)
MODULES = {
    "admissions": (
        "Admissions",
        "Applications, decisions, and a link for an existing admission portal to feed this system.",
        [],
        [r"^applications(/|$)", r"^channel/applications(/|$)", r"^me/offer"],
    ),
    "fees": (
        "Fees and payments",
        "Fee structures, invoices, PRNs, payment channels and receipts.",
        [],
        [r"^fee-categories", r"^fee-structures", r"^invoices", r"^payment-channels", r"^me/invoices", r"^me/prn",
         r"^me/payment-info", r"^payments/", r"^channel/prn", r"^channel/payments"],
    ),
    "courses": (
        "Courses and registration",
        "Courses, module map, offerings, timetable, registration and the coordinator.",
        [],
        [r"^courses(/|$)", r"^curriculum", r"^offerings", r"^timetable-slots", r"^planning", r"^me/timetable", r"^registrations", r"^me/registrations",
         r"^me/progress", r"^coordination"],
    ),
    "results": (
        "Marks, results and grading",
        "Entering and approving marks, grading scale, transcripts and CGPA.",
        ["courses"],
        [r"^grade-bands", r"^degree-classes", r"^results(/|$)", r"^me/results$", r"^me/transcript", r"^students/\d+/transcript"],
    ),
    "learning": (
        "Learning resources",
        "Course notes, assignments and marking of hand-ins.",
        ["courses"],
        [r"^resources", r"^assignments", r"^me/work", r"^submissions"],
    ),
    "documents": (
        "Graduation and documents",
        "Clearance, transcripts, certificates, letters, verifiable statements and delivery.",
        ["results"],
        [r"^clearance", r"^document-requests", r"^me/clearance", r"^me/document-requests", r"^me/documents",
         r"^me/results-statement", r"^documents/"],
    ),
    "helpdesk": (
        "Help desk",
        "Student tickets with reply deadlines.",
        [],
        [r"^tickets", r"^me/tickets"],
    ),
}

_PATTERNS = [(key, [re.compile(p) for p in data[3]]) for key, data in MODULES.items()]


def clean_modules(value):
    """Validate a list of module keys: all known, and every module's needs included.

    Raises:
        DomainError: ``bad_setting`` naming the unknown key or the missing need.

    """
    if not isinstance(value, (list, tuple)):
        raise DomainError("Modules must be a list.", "bad_setting")
    keys = list(dict.fromkeys(str(v) for v in value))
    for key in keys:
        if key not in MODULES:
            raise DomainError(f"Unknown module '{key}'.", "bad_setting")
        for need in MODULES[key][2]:
            if need not in keys:
                raise DomainError(f"{MODULES[key][0]} needs {MODULES[need][0]}.", "bad_setting")
    return keys


def enabled_modules():
    """Return the keys of the modules this university has switched on."""
    from core.settings_registry import get_setting

    return list(get_setting("modules.enabled"))


def module_for_path(path):
    """Return the module that owns an API path (without the ``api/`` prefix), or ``None``."""
    for key, patterns in _PATTERNS:
        if any(p.search(path) for p in patterns):
            return key
    return None


def catalogue():
    """Return every module with its description, needs and whether it is on."""
    on = set(enabled_modules())
    return [
        {"key": key, "name": name, "description": text, "requires": needs, "enabled": key in on}
        for key, (name, text, needs, _paths) in MODULES.items()
    ]
