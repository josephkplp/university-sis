"""Rules for sharing resources, setting assignments, submitting and marking work."""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from access.services import can
from core.exceptions import DomainError
from core.notifications import notify
from courses.models import Registration

from .models import Submission


def can_teach(user, offering):
    """Return True for the offering's lecturer or anyone with ``marks.override`` over the course's unit."""
    lecturer = offering.lecturer
    return bool(lecturer and lecturer.user_id == user.id) or can(user, "marks.override", offering.course.unit)


def require_teacher(user, offering):
    """Raise ``forbidden`` unless ``user`` may manage this offering's learning material."""
    if not can_teach(user, offering):
        raise DomainError("Only the course lecturer can do this.", "forbidden")


def is_enrolled(student, offering):
    """Return True if ``student`` is currently registered in ``offering``."""
    return Registration.objects.filter(
        student=student, offering=offering, status=Registration.Status.REGISTERED
    ).exists()


@transaction.atomic
def submit_work(assignment, student, text="", url=""):
    """Save (or replace) a student's submission.

    Raises:
        DomainError: the student is not registered, nothing was provided, or the work was already marked.

    """
    if not is_enrolled(student, assignment.offering):
        raise DomainError("You are not registered for this course.", "not_registered")
    if not (text or "").strip() and not url:
        raise DomainError("Write your answer or add a link.", "empty_submission")
    now = timezone.now()
    existing = Submission.objects.select_for_update().filter(assignment=assignment, student=student).first()
    if existing and existing.score is not None:
        raise DomainError("This work has been marked and can no longer be changed.", "locked")
    late = bool(assignment.due_at and now > assignment.due_at)
    values = {"text": text or "", "url": url or "", "submitted_at": now, "is_late": late}
    if existing:
        for key, value in values.items():
            setattr(existing, key, value)
        existing.save()
        return existing
    return Submission.objects.create(assignment=assignment, student=student, **values)


@transaction.atomic
def mark_submission(submission, score, feedback, graded_by):
    """Give a submission a score (0 to the assignment's maximum) and feedback; tell the student."""
    require_teacher(graded_by, submission.assignment.offering)
    score = Decimal(str(score))
    if not Decimal("0") <= score <= submission.assignment.max_score:
        raise DomainError(f"The score must be between 0 and {submission.assignment.max_score}.", "bad_score")
    submission.score, submission.feedback = score, feedback or ""
    submission.graded_by, submission.graded_at = graded_by, timezone.now()
    submission.save()
    notify(
        submission.student.user,
        f"Marked: {submission.assignment.title}",
        f"{score} / {submission.assignment.max_score}. {submission.feedback}".strip(),
    )
    return submission
