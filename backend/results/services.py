"""Marks entry, review workflow, GPA and transcripts."""

from collections import OrderedDict
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from access.services import can
from core.exceptions import DomainError
from core.settings_registry import get_number, get_setting

from .models import DegreeClass, GradeBand, Result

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


# Example classification on the 5-point scale; each university edits its own.
DEFAULT_CLASSES = [("First Class", "4.40"), ("Second Class Upper", "3.60"), ("Second Class Lower", "2.80"), ("Pass", "2.00")]


def seed_default_degree_classes():
    """Create the example degree classes in the current schema if none exist."""
    if DegreeClass.objects.exists():
        return
    for name, minimum in DEFAULT_CLASSES:
        DegreeClass.objects.create(name=name, min_cgpa=Decimal(minimum))


def classification_for(cgpa):
    """Return the name of the degree class for ``cgpa`` or ``""`` if none applies."""
    row = DegreeClass.objects.filter(min_cgpa__lte=Decimal(str(cgpa))).order_by("-min_cgpa").first()
    return row.name if row else ""


@transaction.atomic
def replace_grade_scale(bands):
    """Replace the whole grading scale with ``bands`` after checking it is coherent.

    Rules: letters are unique; minimum scores are unique and within 0-100;
    some band starts at 0 (no score is left ungraded); points never rise as the
    score falls; at least one band is a pass. Marks already entered keep the
    grade they were given, so a new scale only affects marks entered afterwards.

    Args:
        bands: list of dicts with ``letter``, ``min_score``, ``points`` and ``is_pass``.

    Returns:
        The saved ``GradeBand`` rows, highest first.

    Raises:
        DomainError: the scale is incomplete or contradicts itself.

    """
    clean = []
    for raw in bands:
        try:
            letter = str(raw["letter"]).strip().upper()
            minimum = Decimal(str(raw["min_score"]))
            points = Decimal(str(raw["points"]))
        except (KeyError, ArithmeticError) as exc:
            raise DomainError("Each band needs a letter, minimum score and points.", "bad_scale") from exc
        if not letter or len(letter) > 3:
            raise DomainError("A letter must be 1-3 characters.", "bad_scale")
        if not Decimal("0") <= minimum <= Decimal("100"):
            raise DomainError("Minimum scores must be between 0 and 100.", "bad_scale")
        if not Decimal("0") <= points <= Decimal("10"):
            raise DomainError("Points must be between 0 and 10.", "bad_scale")
        clean.append({"letter": letter, "min_score": minimum, "points": points, "is_pass": bool(raw.get("is_pass", True))})
    if not clean:
        raise DomainError("Provide at least one band.", "bad_scale")
    if len({b["letter"] for b in clean}) != len(clean):
        raise DomainError("Letters must be unique.", "bad_scale")
    if len({b["min_score"] for b in clean}) != len(clean):
        raise DomainError("Two bands cannot start at the same score.", "bad_scale")
    clean.sort(key=lambda b: b["min_score"], reverse=True)
    if clean[-1]["min_score"] != 0:
        raise DomainError("One band must start at 0 so every score gets a grade.", "bad_scale")
    if any(a["points"] < b["points"] for a, b in zip(clean, clean[1:], strict=False)):
        raise DomainError("Points must not rise as the score falls.", "bad_scale")
    if not any(b["is_pass"] for b in clean):
        raise DomainError("At least one band must be a pass.", "bad_scale")
    GradeBand.objects.all().delete()
    return [GradeBand.objects.create(**b) for b in clean]


@transaction.atomic
def replace_degree_classes(classes):
    """Replace the degree classes with ``classes`` (list of ``name``/``min_cgpa`` dicts).

    An empty list is allowed: the university then prints no classification.
    """
    clean = []
    for raw in classes:
        try:
            name, minimum = str(raw["name"]).strip(), Decimal(str(raw["min_cgpa"]))
        except (KeyError, ArithmeticError) as exc:
            raise DomainError("Each class needs a name and a minimum CGPA.", "bad_classes") from exc
        if not name or not Decimal("0") <= minimum <= Decimal("10"):
            raise DomainError("Give a name and a CGPA between 0 and 10.", "bad_classes")
        clean.append((name, minimum))
    if len({n.lower() for n, _ in clean}) != len(clean) or len({m for _, m in clean}) != len(clean):
        raise DomainError("Class names and thresholds must be unique.", "bad_classes")
    DegreeClass.objects.all().delete()
    return [DegreeClass.objects.create(name=n, min_cgpa=m) for n, m in clean]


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


def _counted(rows, policy):
    """Return the rows that count towards the CGPA under the retake ``policy``.

    * ``all`` - every attempt counts.
    * ``latest`` - only the most recent attempt of each course counts.
    * ``best`` - only the attempt with the most points counts (latest on a tie).

    ``rows`` must already be in term order (oldest first).
    """
    if policy == "all":
        return list(rows)
    chosen = {}
    for row in rows:
        old = chosen.get(row["course_code"])
        if old is None or policy == "latest" or Decimal(row["points"]) >= Decimal(old["points"]):
            chosen[row["course_code"]] = row
    return list(chosen.values())


def term_name(number):
    """Return "Semester" or "Trimester" for the university's term system, with ``number``."""
    word = "Trimester" if get_setting("academics.term_system") == "trimester" else "Semester"
    return f"{word} {number}"


def build_transcript(student):
    """Return the student's official transcript built from approved results.

    The university's rules shape the output: terms are semesters or trimesters
    (``academics.term_system``), repeated courses follow ``grading.retake_policy``
    and the classification comes from its degree classes.

    Output keys: ``terms`` (each with a GPA and its courses), ``years`` (GPA per
    academic year), ``cgpa``, ``classification``, ``credits_earned`` (credits of
    passed courses, each course once), ``retake_policy`` and ``term_system``.
    """
    policy = get_setting("grading.retake_policy")
    results = (
        Result.objects.filter(registration__student=student, status=Result.Status.APPROVED)
        .select_related("registration__offering__course", "registration__offering__semester")
        .order_by("registration__offering__semester__year_label", "registration__offering__semester__number", "id")
    )
    ordered, terms = [], OrderedDict()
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
            "counted": False,
        }
        ordered.append(row)
        terms.setdefault(offering.semester, []).append(row)
    for row in _counted(ordered, policy):
        row["counted"] = True

    years = OrderedDict()
    for semester, rows in terms.items():
        years.setdefault(semester.year_label, []).extend(rows)
    counted = [r for r in ordered if r["counted"]]
    earned = {r["course_code"]: r["credits"] for r in ordered if r["passed"] and (policy == "all" or r["counted"])}
    cgpa = _gpa(counted)
    return {
        "student_number": student.student_number,
        "name": student.user.full_name,
        "programme": student.programme.name,
        "term_system": get_setting("academics.term_system"),
        "retake_policy": policy,
        "terms": [
            {
                "term": f"{sem.year_label} {term_name(sem.number)}",
                "year_label": sem.year_label,
                "number": sem.number,
                "gpa": str(_gpa(rows)),
                "courses": rows,
            }
            for sem, rows in terms.items()
        ],
        "years": [{"year_label": y, "gpa": str(_gpa(rows))} for y, rows in years.items()],
        "cgpa": str(cgpa),
        "classification": classification_for(cgpa) if counted else "",
        "credits_earned": sum(earned.values()),
    }
