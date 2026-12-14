"""Actions that can be put behind an approval flow.

Each action maps to dotted paths of two handler functions that take the
``ApprovalRequest``: one run when the final step approves and one (optional)
when any step rejects. Paths are imported lazily so apps stay independent.
"""

from importlib import import_module

ACTIONS = {
    "results.approve": {
        "label": "Publish results",
        "on_approved": "results.services.on_result_approved",
        "on_rejected": "results.services.on_result_rejected",
    },
    "student.deenrol": {
        "label": "De-enrol a student",
        "on_approved": "academics.services.on_deenrol_approved",
        "on_rejected": None,
    },
    "documents.issue": {
        "label": "Issue a transcript, certificate or letter",
        "on_approved": "credentials.services.on_document_approved",
        "on_rejected": "credentials.services.on_document_rejected",
    },
    "student.programme_change": {
        "label": "Change a student's programme",
        "on_approved": "academics.services.on_programme_change_approved",
        "on_rejected": None,
    },
}


def load(path):
    """Import and return the function at dotted ``path`` (or None)."""
    if not path:
        return None
    module, _, name = path.rpartition(".")
    return getattr(import_module(module), name)
