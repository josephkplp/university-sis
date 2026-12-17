"""Reading and advancing a university's setup wizard."""

import datetime

from django.db import transaction
from django.utils import timezone

from core.exceptions import DomainError

from .models import SetupState
from .steps import BY_KEY, STEPS, clean_answer, current_context, visible


def _json_safe(value):
    """Store dates as ISO text inside the JSON answers."""
    return value.isoformat() if isinstance(value, datetime.date) else value


def describe():
    """Return the whole wizard for the current university, as the screens need it."""
    state = SetupState.get()
    ctx = current_context()
    steps = []
    for step in STEPS:
        applies, reason = step["applies"](ctx)
        defaults = step["defaults"](ctx)
        saved = {q["key"]: ctx.get(f"{step['key']}.{q['key']}") for q in step["questions"]}
        answers = {k: (v if v is not None else defaults.get(k)) for k, v in saved.items()}
        questions = [
            {k: v for k, v in q.items() if k != "modes"}
            for q in step["questions"] if "modes" not in q or ctx.mode in q["modes"]
        ]
        steps.append({
            "key": step["key"], "title": step["title"], "intro": step["intro"],
            "applies": applies, "skip_reason": reason, "done": step["key"] in state.done,
            "questions": questions, "answers": answers, **step["notes"](ctx),
        })
    return {
        "mode": ctx.mode, "university": ctx.tenant.name,
        "completed": state.completed_at is not None, "completed_at": state.completed_at, "steps": steps,
    }


@transaction.atomic
def save_step(key, raw_answers):
    """Check the answers for step ``key``, configure the system with them and mark the step done."""
    step = BY_KEY.get(key)
    if step is None:
        raise DomainError(f"Unknown setup step '{key}'.", "unknown_step")
    ctx = current_context()
    applies, reason = step["applies"](ctx)
    if not applies:
        raise DomainError(reason or "This step does not apply.", "step_skipped")
    raw_answers = raw_answers if isinstance(raw_answers, dict) else {}
    cleaned = {}
    for question in step["questions"]:
        if visible(question, ctx, key, raw_answers):
            cleaned[question["key"]] = clean_answer(question, raw_answers.get(question["key"]))
    step["apply"](ctx, cleaned)
    state = SetupState.objects.select_for_update().get(pk=SetupState.get().pk)
    state.answers.update({f"{key}.{k}": _json_safe(v) for k, v in cleaned.items()})
    if key not in state.done:
        state.done.append(key)
    state.save()
    return describe()


def finish():
    """Mark the setup as complete; steps that do not apply count as done."""
    state = SetupState.get()
    ctx = current_context()
    missing = [s["title"] for s in STEPS if s["key"] not in state.done and not s.get("optional") and s["applies"](ctx)[0]]
    if missing:
        raise DomainError("Still to do: " + ", ".join(missing) + ".", "setup_incomplete")
    state.completed_at = timezone.now()
    state.save(update_fields=["completed_at", "updated_at"])
    return describe()


def reopen():
    """Let the administrator go through the wizard again (nothing is undone)."""
    state = SetupState.get()
    state.completed_at = None
    state.save(update_fields=["completed_at", "updated_at"])
    return describe()


def mark_complete():
    """Record the setup as complete without the wizard (used for seeded example universities)."""
    state = SetupState.get()
    state.done = [s["key"] for s in STEPS]
    state.completed_at = timezone.now()
    state.save()


def is_complete():
    """Return True once the university has finished (or skipped through) the wizard."""
    return SetupState.objects.filter(completed_at__isnull=False).exists()
