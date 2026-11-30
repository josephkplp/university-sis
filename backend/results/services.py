"""Marks entry, review workflow, GPA and transcripts."""

from collections import OrderedDict
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from access.services import can
from core.exceptions import DomainError
from core.settings_registry import get_number

from .models import GradeBand, Result

_TWO = Decimal("0.01")

# An example 5-point scale. Each university can edit its own bands afterwards.
DEFAULT_BANDS = [
    ("A", 80, "5.0", True),
    ("B+", 75, "4.5", True),
    ("B", 70, "4.0", True),
    ("C+", 65, "3.5", True),
    ("C", 60, "3.0", True),
    ("D+", 55, "2.5", True),
    ("D", 50, "2.0", True),
    ("E", 40, "1.0", False),
    ("F", 0, "0.0", False),
]


def seed_default_grade_bands():
    """Create the example grading scale in the current schema if none exists."""
    if GradeBand.objects.exists():
        return
    for letter, minimum, points, is_pass in DEFAULT_BANDS:
        GradeBand.objects.create(
            letter=letter, min_score=Decimal(minimum), points=Decimal(points), is_pass=is_pass
        )


def grade_for(total):
    """Return the ``GradeBand`` for ``total`` or raise if no scale is set up."""
    band = GradeBand.objects.filter(min_score__lte=total).order_by("-min_score").first()
    if band is None:
        raise DomainError("The grading scale is not configured.", "no_grading_scale")
    return band


def _assert_can_grade(user, offering):
    """Allow the offering's own lecturer, or anyone with ``marks.override`` over the course's unit."""
    if can(user, "marks.override", offering.course.unit):
        return
    lecturer = offering.lecturer
    if lecturer is None or lecturer.user_id != user.id:
        raise DomainError("Only the course lecturer can enter marks.", "not_lecturer")


@transaction.atomic
def record_marks(registration, coursework, exam, entered_by):
    """Save coursework and exam marks as a draft and compute the grade.

    Raises:
        DomainError: marks out of range, results already submitted/approved,
            the registration was dropped, or the user may not grade it.

    """
    coursework, exam = Decimal(str(coursework)), Decimal(str(exam))
    coursework_max, exam_max = get_number("marks.coursework_max"), get_number("marks.exam_max")
    _assert_can_grade(entered_by, registration.offering)
    if registration.status != registration.Status.REGISTERED:
        raise DomainError("This registration is not active.", "not_registered")
    if not Decimal("0") <= coursework <= coursework_max:
        raise DomainError(f"Coursework must be between 0 and {coursework_max}.", "bad_coursework")
    if not Decimal("0") <= exam <= exam_max:
        raise DomainError(f"Exam must be between 0 and {exam_max}.", "bad_exam")

    result, _ = Result.objects.select_for_update().get_or_create(registration=registration)
    if result.status != Result.Status.DRAFT:
        raise DomainError("Submitted or approved results are locked.", "locked")

    total = (coursework + exam).quantize(_TWO, ROUND_HALF_UP)
    band = grade_for(total)
    result.coursework, result.exam, result.total = coursework, exam, total
    result.letter, result.points, result.passed = band.letter, band.points, band.is_pass
    result.entered_by = entered_by
    result.return_note = ""
    result.save()
    return result


@transaction.atomic
def submit_result(result, user):
    """Send a complete draft for approval through the university's configured chain."""
    from approvals.services import start

    # `of=("self",)`: lock only the result row (the lecturer join is nullable).
    result = (
        Result.objects.select_for_update(of=("self",))
        .select_related("registration__offering__lecturer", "registration__offering__course__unit",
                        "registration__student")
        .get(pk=result.pk)
    )
    offering = result.registration.offering
    _assert_can_grade(user, offering)
    if result.status != Result.Status.DRAFT or result.total is None:
        raise DomainError("Only a complete draft can be submitted.", "not_submittable")
    start(
        "results.approve",
        user,
        f"Results {offering.course.code} - {result.registration.student.student_number}",
        subject_unit=offering.course.unit,
        payload={"result": result.pk},
    )
    result.status = Result.Status.SUBMITTED
    result.save(update_fields=["status", "updated_at"])
    return result


def on_result_approved(request, decided_by):
    """Approval handler: make the result official."""
    result = Result.objects.select_for_update().get(pk=request.payload["result"])
    result.status = Result.Status.APPROVED
    result.approved_by = decided_by
    result.approved_at = timezone.now()
    result.save()


def on_result_rejected(request, decided_by, note=""):
    """Approval handler: send the result back to the lecturer as a draft with the note."""
    result = Result.objects.select_for_update().get(pk=request.payload["result"])
    result.status = Result.Status.DRAFT
    result.return_note = note
    result.save()


def _gpa(rows):
    """Credit-weighted grade point average of ``rows`` as a 2-decimal Decimal."""
    credits = sum(r["credits"] for r in rows)
    if not credits:
        return Decimal("0.00")
    quality = sum(Decimal(r["points"]) * r["credits"] for r in rows)
    return (quality / credits).quantize(_TWO, ROUND_HALF_UP)


def build_transcript(student):
    """Return the student's official transcript built from approved results.

    Output: per-semester course rows with GPA, plus cumulative GPA (CGPA) and
    credits earned (credits of passed courses).
    """
    results = (
        Result.objects.filter(registration__student=student, status=Result.Status.APPROVED)
        .select_related("registration__offering__course", "registration__offering__semester")
        .order_by("registration__offering__semester__year_label", "registration__offering__semester__number")
    )
    by_semester = OrderedDict()
    all_rows = []
    for result in results:
        offering = result.registration.offering
        row = {
            "course_code": offering.course.code,
            "course_title": offering.course.title,
            "credits": offering.course.credits,
            "total": str(result.total),
            "letter": result.letter,
            "points": str(result.points),
            "passed": result.passed,
        }
        by_semester.setdefault(offering.semester, []).append(row)
        all_rows.append(row)

    return {
        "student_number": student.student_number,
        "name": student.user.full_name,
        "programme": student.programme.name,
        "semesters": [
            {"semester": str(sem), "gpa": str(_gpa(rows)), "courses": rows}
            for sem, rows in by_semester.items()
        ],
        "cgpa": str(_gpa(all_rows)),
        "credits_earned": sum(r["credits"] for r in all_rows if r["passed"]),
    }
