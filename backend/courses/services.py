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
def register_student(student, offering, kind="normal", enforce_fees=True):
    """Register ``student`` for ``offering`` after checking every rule.

    Rules, in order: student is active; registration is open for the
    semester; not already registered; capacity left; prerequisites passed;
    credit limit of the programme not exceeded; no timetable clash with the
    student's other courses; fees cleared per the university's policy.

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

    if not get_setting("registration.allow_register"):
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

    if existing:  # re-registering after a drop
        existing.status = Registration.Status.REGISTERED
        existing.dropped_at = None
        existing.kind = kind
        existing.save(update_fields=["status", "dropped_at", "kind"])
        return existing
    return Registration.objects.create(student=student, offering=offering, kind=kind)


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
