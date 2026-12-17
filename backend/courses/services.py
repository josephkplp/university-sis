"""Business rules for timetable slots and course registration."""

from django.db import transaction
from django.utils import timezone

from academics.models import Student
from core.exceptions import DomainError
from core.settings_registry import get_setting

from .models import Offering, Registration, TimetableSlot


def _overlaps(a_start, a_end, b_start, b_end):
    """Return True if two time ranges on the same day overlap."""
    return a_start < b_end and b_start < a_end


@transaction.atomic
def add_slot(offering, weekday, start_time, end_time, venue):
    """Add a weekly slot, refusing venue or lecturer double-booking.

    Raises:
        DomainError: invalid times, or the venue/lecturer is already booked
            at that time in the same semester.

    """
    if not 0 <= weekday <= 6:
        raise DomainError("weekday must be 0 (Monday) to 6 (Sunday).", "bad_weekday")
    if end_time <= start_time:
        raise DomainError("end_time must be after start_time.", "bad_times")

    same_day = TimetableSlot.objects.filter(
        offering__semester=offering.semester, weekday=weekday
    ).select_related("offering")
    for slot in same_day:
        if not _overlaps(start_time, end_time, slot.start_time, slot.end_time):
            continue
        if slot.venue.strip().lower() == venue.strip().lower():
            raise DomainError(f"{venue} is already booked at that time.", "venue_clash")
        if offering.lecturer_id and slot.offering.lecturer_id == offering.lecturer_id:
            raise DomainError("The lecturer already teaches at that time.", "lecturer_clash")
    return TimetableSlot.objects.create(
        offering=offering, weekday=weekday, start_time=start_time, end_time=end_time, venue=venue
    )


@transaction.atomic
def register_student(student, offering, kind="normal", enforce_fees=True, by_staff=False):
    """Register ``student`` for ``offering`` after checking every rule.

    Rules, in order: student is active; registration is open for the
    semester; not already registered; capacity left; prerequisites passed;
    credit limit of the programme not exceeded; no timetable clash with the
    student's other courses; fees cleared per the university's policy.
    ``by_staff`` is set when a coordinator's decision or the student's acceptance of
    an assigned course completes the registration, so the self-registration switch
    does not apply.

    Raises:
        DomainError: with a specific ``code`` for the first rule that fails.

    """
    # Imported lazily so the apps stay independent at import time.
    from fees.services import fee_clearance
    from results.models import Result

    offering = (
        Offering.objects.select_for_update().select_related("course", "semester").get(pk=offering.pk)
    )
    semester = offering.semester

    if not by_staff and not get_setting("registration.allow_register"):
        raise DomainError("Your university does not let students register themselves; see the registry.", "register_disabled")
    if kind not in get_setting("registration.kinds"):
        raise DomainError(f"Unknown registration kind '{kind}'.", "bad_kind")
    if student.status != Student.Status.ACTIVE:
        raise DomainError("Only active students can register.", "student_inactive")
    if not semester.registration_open:
        raise DomainError("Registration is closed for this semester.", "registration_closed")

    existing = Registration.objects.filter(student=student, offering=offering).first()
    if existing and existing.status == Registration.Status.REGISTERED:
        raise DomainError("Already registered for this course.", "already_registered")

    taken = Registration.objects.filter(offering=offering, status=Registration.Status.REGISTERED).count()
    if taken >= offering.capacity:
        raise DomainError("This course is full.", "course_full")

    passed = Result.objects.filter(
        registration__student=student, status=Result.Status.APPROVED, passed=True
    ).values_list("registration__offering__course_id", flat=True)
    missing = offering.course.prerequisites.exclude(pk__in=list(passed))
    if missing.exists():
        codes = ", ".join(missing.values_list("code", flat=True))
        raise DomainError(f"Missing prerequisites: {codes}.", "missing_prerequisites")

    current = Registration.objects.filter(
        student=student, offering__semester=semester, status=Registration.Status.REGISTERED
    ).select_related("offering__course")
    credits = sum(r.offering.course.credits for r in current) + offering.course.credits
    if credits > student.programme.max_credits_per_semester:
        raise DomainError(
            f"This would exceed the {student.programme.max_credits_per_semester}-credit limit.",
            "credit_limit",
        )

    new_slots = list(offering.slots.all())
    for reg in current:
        for mine in reg.offering.slots.all():
            for new in new_slots:
                if mine.weekday == new.weekday and _overlaps(
                    new.start_time, new.end_time, mine.start_time, mine.end_time
                ):
                    raise DomainError(
                        f"Timetable clash with {reg.offering.course.code}.", "timetable_clash"
                    )

    if enforce_fees and get_setting("registration.require_fee_clearance"):
        cleared, reason = fee_clearance(student, semester)
        if not cleared:
            raise DomainError(reason, "fees_not_cleared")

    if existing:  # re-registering after a drop, or completing a request or an assignment
        existing.status = Registration.Status.REGISTERED
        existing.dropped_at = None
        existing.drop_requested = False
        existing.note = ""
        existing.kind = kind
        existing.save(update_fields=["status", "dropped_at", "kind", "drop_requested", "note"])
        return existing
    return Registration.objects.create(student=student, offering=offering, kind=kind)


def submit_registration(student, offering, kind="normal"):
    """Register a student the way the university has set it up (own registration).

    ``self``: registered at once. ``request``: every rule is checked now, then the
    request waits for a coordinator. ``assigned``: students cannot pick courses;
    the coordinator assigns them.

    Raises:
        DomainError: ``assigned_mode`` or any rule of :func:`register_student`.

    """
    mode = get_setting("registration.mode")
    if mode == "assigned":
        raise DomainError("Your coordinator assigns your courses each term; accept them under My courses.", "assigned_mode")
    if mode == "self":
        return register_student(student, offering, kind)
    if not get_setting("registration.allow_register"):
        raise DomainError("Your university does not let students register themselves; see the registry.", "register_disabled")
    # Run every rule now without keeping the registration, so the student hears of a problem at once.
    try:
        with transaction.atomic():
            register_student(student, offering, kind, by_staff=True)
            raise _Rollback
    except _Rollback:
        pass
    registration, _ = Registration.objects.update_or_create(
        student=student, offering=offering,
        defaults={"status": Registration.Status.REQUESTED, "kind": kind, "drop_requested": False, "note": "", "dropped_at": None},
    )
    return registration


class _Rollback(Exception):
    """Raised on purpose to undo a trial registration."""


def _notify_student(registration, title, body=""):
    """Tell the student about a decision on one of their registrations."""
    from core.notifications import notify

    notify(registration.student.user, title, body or f"{registration.offering.course.code} {registration.offering.course.title}")


@transaction.atomic
def propose_courses(students, by):
    """Offer each student the next courses on their own module map (coordinator).

    Each student gets what they have not passed, whose prerequisites are met and
    that run this term, failed modules first, within the credit limit. They then
    accept or decline as for any assigned course.

    Returns:
        dict: ``{"students": n, "assigned": n, "skipped": n}``.

    """
    from .progress import build_progress

    counts = {"students": 0, "assigned": 0, "skipped": 0}
    for student in students:
        offerings = list(Offering.objects.filter(pk__in=[p["offering"] for p in build_progress(student)["proposal"]]).select_related("course"))
        if not offerings:
            continue
        done = assign_courses(offerings, [student], by)
        counts["students"] += 1
        counts["assigned"] += done["assigned"]
        counts["skipped"] += done["skipped"]
    return counts


@transaction.atomic
def upload_modules(programme, modules):
    """Create or update a programme's module map from a list of modules (coordinator).

    Each module is ``{"code", "stage", "is_core", "offered_terms"}``. Courses must
    exist already; unknown codes stop the whole upload so nothing is half applied.

    Raises:
        DomainError: ``unknown_courses`` naming the codes, or ``bad_module``.

    """
    from .models import Course, Curriculum

    codes = [str(m.get("code", "")).strip() for m in modules]
    found = {c.code: c for c in Course.objects.filter(code__in=codes)}
    unknown = sorted({c for c in codes if c not in found})
    if unknown:
        raise DomainError(f"Unknown course codes: {', '.join(unknown)}. Add the courses first.", "unknown_courses")
    for m in modules:
        try:
            stage = int(m.get("stage", 1))
            terms = [int(t) for t in (m.get("offered_terms") or [])]
        except (TypeError, ValueError) as exc:
            raise DomainError(f"Stage and terms must be numbers ({m.get('code')}).", "bad_module") from exc
        Curriculum.objects.update_or_create(
            programme=programme, course=found[str(m["code"]).strip()],
            defaults={"stage": max(stage, 1), "is_core": bool(m.get("is_core", True)), "offered_terms": terms},
        )
    return len(modules)


@transaction.atomic
def decide_request(registration, approve, by, note=""):
    """Accept or reject a student's registration request (coordinator).

    Raises:
        DomainError: ``not_requested`` when there is no pending request, or any registration rule when accepting.

    """
    registration = Registration.objects.select_for_update().get(pk=registration.pk)
    if registration.status != Registration.Status.REQUESTED:
        raise DomainError("There is no pending request for this course.", "not_requested")
    if approve:
        registration = register_student(registration.student, registration.offering, registration.kind, by_staff=True)
        _notify_student(registration, "Registration accepted")
    else:
        registration.status = Registration.Status.REJECTED
        registration.note = note[:300]
        registration.save(update_fields=["status", "note"])
        _notify_student(registration, "Registration rejected", note)
    return registration


@transaction.atomic
def assign_courses(offerings, students, by, kind="normal"):
    """Assign courses to students for the term (coordinator); each student then accepts or declines.

    Students who already hold, or have been offered, a course are skipped.

    Returns:
        dict: ``{"assigned": n, "skipped": n}``.

    """
    if kind not in get_setting("registration.kinds"):
        raise DomainError(f"Unknown registration kind '{kind}'.", "bad_kind")
    assigned = skipped = 0
    for offering in offerings:
        for student in students:
            if student.status != Student.Status.ACTIVE:
                skipped += 1
                continue
            existing = Registration.objects.filter(student=student, offering=offering).first()
            if existing and existing.status in (Registration.Status.REGISTERED, Registration.Status.ASSIGNED):
                skipped += 1
                continue
            reg, _ = Registration.objects.update_or_create(
                student=student, offering=offering,
                defaults={"status": Registration.Status.ASSIGNED, "kind": kind, "drop_requested": False, "note": "", "dropped_at": None},
            )
            _notify_student(reg, "A course was assigned to you", f"{offering.course.code} {offering.course.title}: open My courses to accept it.")
            assigned += 1
    return {"assigned": assigned, "skipped": skipped}


@transaction.atomic
def answer_assignment(registration, accept):
    """Accept (join the course, every rule checked) or decline an assigned course.

    Raises:
        DomainError: ``not_assigned`` or any registration rule when accepting.

    """
    registration = Registration.objects.select_for_update().get(pk=registration.pk)
    if registration.status != Registration.Status.ASSIGNED:
        raise DomainError("This course was not assigned to you.", "not_assigned")
    if accept:
        return register_student(registration.student, registration.offering, registration.kind, by_staff=True)
    registration.status = Registration.Status.DECLINED
    registration.save(update_fields=["status"])
    return registration


@transaction.atomic
def request_drop(registration, reason=""):
    """Record a student's request to drop; the coordinator decides.

    Raises:
        DomainError: ``not_registered``, ``past_term`` or ``has_results``.

    """
    registration = Registration.objects.select_for_update().select_related("offering__semester").get(pk=registration.pk)
    if registration.status != Registration.Status.REGISTERED:
        raise DomainError("This registration is not active.", "not_registered")
    if not registration.offering.semester.is_current:
        raise DomainError("This course belongs to a finished term; it can no longer be dropped.", "past_term")
    if hasattr(registration, "result"):
        raise DomainError("Marks already exist for this course.", "has_results")
    registration.drop_requested = True
    registration.note = reason[:300]
    registration.save(update_fields=["drop_requested", "note"])
    return registration


@transaction.atomic
def decide_drop(registration, approve, by, note=""):
    """Accept (the course is dropped) or reject a drop request (coordinator).

    Raises:
        DomainError: ``no_drop_request``.

    """
    registration = Registration.objects.select_for_update().get(pk=registration.pk)
    if not registration.drop_requested or registration.status != Registration.Status.REGISTERED:
        raise DomainError("There is no pending drop request for this course.", "no_drop_request")
    if approve:
        if hasattr(registration, "result"):
            raise DomainError("Marks already exist for this course.", "has_results")
        registration.status = Registration.Status.DROPPED
        registration.dropped_at = timezone.now()
        registration.drop_requested = False
        registration.save(update_fields=["status", "dropped_at", "drop_requested"])
        _notify_student(registration, "Drop accepted")
    else:
        registration.drop_requested = False
        registration.note = note[:300]
        registration.save(update_fields=["drop_requested", "note"])
        _notify_student(registration, "Drop request rejected", note)
    return registration


@transaction.atomic
def drop_registration(registration):
    """Drop a registration while registration is open and before marks exist."""
    registration = Registration.objects.select_for_update().select_related("offering__semester").get(
        pk=registration.pk
    )
    if registration.status != Registration.Status.REGISTERED:
        raise DomainError("This registration is not active.", "not_registered")
    if not registration.offering.semester.registration_open:
        raise DomainError("Registration is closed for this semester.", "registration_closed")
    if hasattr(registration, "result"):
        raise DomainError("Marks already exist for this course.", "has_results")
    registration.status = Registration.Status.DROPPED
    registration.dropped_at = timezone.now()
    registration.save(update_fields=["status", "dropped_at"])
    return registration


@transaction.atomic
def set_lecturer(offering, staff, by):
    """Choose (or clear, with ``None``) the lecturer of an offering; the lecturer is told.

    Raises:
        DomainError: ``lecturer_clash`` when the new lecturer already teaches at a time
            this course meets (the existing timetable is checked, so nobody is double-booked).

    """
    offering = Offering.objects.select_for_update().get(pk=offering.pk)
    if staff is not None:
        mine = list(offering.slots.all())
        for other in TimetableSlot.objects.filter(offering__semester=offering.semester, offering__lecturer=staff).exclude(offering=offering):
            for slot in mine:
                if slot.weekday == other.weekday and _overlaps(slot.start_time, slot.end_time, other.start_time, other.end_time):
                    raise DomainError(f"{staff.user.full_name} already teaches at that time ({other.offering.course.code}).", "lecturer_clash")
    offering.lecturer = staff
    offering.save(update_fields=["lecturer"])
    if staff is not None:
        from core.notifications import notify

        notify(staff.user, "You teach a course", f"You have been chosen to teach {offering.course.code} {offering.course.title}.")
    return offering


def student_timetable(student):
    """Return the weekly slots of the courses the student is registered for, in time order."""
    rows = []
    regs = student.registrations.filter(status=Registration.Status.REGISTERED).select_related("offering__course", "offering__lecturer__user")
    for reg in regs:
        offering = reg.offering
        for slot in offering.slots.all():
            rows.append({
                "weekday": slot.weekday, "start_time": slot.start_time.strftime("%H:%M"), "end_time": slot.end_time.strftime("%H:%M"),
                "venue": slot.venue, "course_code": offering.course.code, "course_title": offering.course.title,
                "lecturer_name": offering.lecturer.user.full_name if offering.lecturer_id else "",
                "semester": offering.semester_id,
            })
    return sorted(rows, key=lambda r: (r["weekday"], r["start_time"]))
