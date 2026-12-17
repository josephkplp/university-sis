"""Business rules for the org tree, admissions and student numbering."""

from django.db import transaction
from django.utils import timezone

from accounts.models import User
from core.exceptions import DomainError
from core.settings_registry import get_setting

from .models import Application, NumberSequence, OrgUnit, Programme, Semester, Student


def next_number(key):
    """Return the next integer for counter ``key`` (safe under concurrency)."""
    with transaction.atomic():
        NumberSequence.objects.get_or_create(key=key)
        seq = NumberSequence.objects.select_for_update().get(key=key)
        seq.last += 1
        seq.save(update_fields=["last"])
        return seq.last


@transaction.atomic
def create_unit(*, name, code, level, parent=None):
    """Create a unit under ``parent`` (or at the top) and set its path.

    A child must sit on a deeper level (higher rank) than its parent. A
    top-level unit may use any level, so a university without colleges can
    attach its departments directly at the top.

    Raises:
        DomainError: if the level ordering is violated.

    """
    if parent is not None and level.rank <= parent.level.rank:
        raise DomainError(
            f"A {level.name} cannot sit under a {parent.level.name}.", "bad_level"
        )
    unit = OrgUnit.objects.create(level=level, parent=parent, name=name, code=code)
    unit.path = f"{parent.path if parent else '/'}{unit.pk}/"
    unit.save(update_fields=["path"])
    return unit


def set_current_semester(semester):
    """Make ``semester`` the one current semester, clearing any other."""
    with transaction.atomic():
        Semester.objects.filter(is_current=True).exclude(pk=semester.pk).update(is_current=False)
        semester.is_current = True
        semester.save(update_fields=["is_current"])
    return semester


def build_student_number(programme, entry_semester):
    """Return the next student number using the university's own template."""
    from django.db import connection

    year = entry_semester.year_label[:4]
    sequence = next_number(f"student:{year}:{programme.code}")
    intake = entry_semester.start_date.strftime("%b").upper()
    univ = (getattr(connection.tenant, "short_name", "") or "UNI").upper()
    return get_setting("students.number_format").format(year=year, programme=programme.code, seq=sequence, intake=intake, univ=univ)


@transaction.atomic
def admit_application(application, decided_by, password=None, note=""):
    """Admit an applicant: create their login and ``Student`` record.

    The student number follows the university's ``students.number_format``
    setting. The new account is Google-only unless a ``password`` is given.
    After the admission is saved, the ``student.admitted`` automation rules run.

    Raises:
        DomainError: if the application was already decided or the email
            already belongs to a user at this university.

    """
    application = Application.objects.select_for_update().get(pk=application.pk)
    if application.status != Application.Status.SUBMITTED:
        raise DomainError("This application has already been decided.", "already_decided")
    if User.objects.filter(email__iexact=application.email).exists():
        raise DomainError("A user with this email already exists.", "email_taken")
    if not password:
        from django.db import connection

        from universities.services import check_google_email

        check_google_email(connection.tenant, application.email)

    user = User.objects.create_user(
        email=application.email,
        password=password,
        first_name=application.first_name,
        last_name=application.last_name,
        must_change_password=bool(password),
    )
    student = Student.objects.create(
        user=user,
        student_number=build_student_number(application.programme, application.entry_semester),
        programme=application.programme,
        entry_semester=application.entry_semester,
        fee_category=application.fee_category,
        phone=application.phone,
    )

    application.status = Application.Status.ADMITTED
    application.admission_stage = "provisional" if get_setting("admissions.two_stage") else "full"
    application.student = student
    application.decided_by = decided_by
    application.decided_at = timezone.now()
    application.decision_note = note
    application.save()

    from automation.engine import emit  # lazy: automation depends on this app

    emit("student.admitted", student)
    return student


@transaction.atomic
def reject_application(application, decided_by, note=""):
    """Reject a submitted application, recording who decided and why."""
    application = Application.objects.select_for_update().get(pk=application.pk)
    if application.status != Application.Status.SUBMITTED:
        raise DomainError("This application has already been decided.", "already_decided")
    application.status = Application.Status.REJECTED
    application.decided_by = decided_by
    application.decided_at = timezone.now()
    application.decision_note = note
    application.save()
    return application


def confirm_biodata(student):
    """Record that the student confirmed their own details (personal task)."""
    student.biodata_confirmed_at = timezone.now()
    student.save(update_fields=["biodata_confirmed_at"])
    return student


def request_deenrolment(student, requested_by, reason=""):
    """Open an approval request to de-enrol ``student`` (needs the university's configured flow)."""
    from approvals.services import start

    return start(
        "student.deenrol",
        requested_by,
        f"De-enrol {student.student_number}" + (f": {reason}" if reason else ""),
        subject_unit=student.programme.unit,
        payload={"student": student.pk, "reason": reason},
    )


def request_programme_change(student, programme, requested_by, reason=""):
    """Open an approval request to move ``student`` to another ``programme``."""
    from approvals.services import start

    if programme.pk == student.programme_id:
        raise DomainError("The student is already in this programme.", "same_programme")
    return start(
        "student.programme_change",
        requested_by,
        f"Move {student.student_number} to {programme.code}" + (f": {reason}" if reason else ""),
        subject_unit=student.programme.unit,
        payload={"student": student.pk, "programme": programme.pk, "reason": reason},
    )


def on_deenrol_approved(request, decided_by):
    """Approval handler: mark the student withdrawn and drop their active registrations."""
    from courses.models import Registration

    student = Student.objects.get(pk=request.payload["student"])
    student.status = Student.Status.WITHDRAWN
    student.save(update_fields=["status"])
    Registration.objects.filter(student=student, status=Registration.Status.REGISTERED).update(
        status=Registration.Status.DROPPED, dropped_at=timezone.now()
    )


def on_programme_change_approved(request, decided_by):
    """Approval handler: move the student to the new programme."""
    from .models import Programme

    student = Student.objects.get(pk=request.payload["student"])
    student.programme = Programme.objects.get(pk=request.payload["programme"])
    student.save(update_fields=["programme"])


def build_staff_number():
    """Return the next free staff number, e.g. ``NIU-S-006`` (prefix from the university's short name)."""
    from django.db import connection

    from .models import Staff

    prefix = (getattr(connection.tenant, "short_name", "") or "STAFF").upper().replace(" ", "")
    while True:
        number = f"{prefix}-S-{next_number('staff'):03d}"
        if not Staff.objects.filter(staff_number=number).exists():
            return number


@transaction.atomic
def enrol_staff(*, email, first_name="", last_name="", unit=None, title="", role=None, position="member",
                password=None):
    """Enrol a member of staff: login, staff record (with a staff number) and, optionally, a role at ``unit``.

    Without ``password`` the account signs in with Google, which only accepts the
    university's Google Workspace emails.

    Raises:
        DomainError: the email already has an account, or cannot use Google sign-in.

    """
    from django.db import connection

    from access.models import RoleAssignment
    from universities.services import check_google_email

    from .models import Staff

    email = (email or "").strip().lower()
    if User.objects.filter(email__iexact=email).exists():
        raise DomainError(f"{email} already has an account at this university.", "email_taken")
    if not password:
        check_google_email(connection.tenant, email)
    user = User.objects.create_user(
        email=email, password=password, first_name=first_name, last_name=last_name, must_change_password=bool(password),
    )
    staff = Staff.objects.create(user=user, staff_number=build_staff_number(), unit=unit, title=title)
    if role is not None:
        RoleAssignment.objects.create(user=user, role=role, unit=unit, position=position, title=title or role.name)
    return staff


@transaction.atomic
def receive_external_application(data, source):
    """Record an application from the university's own admission portal, so it can be tracked here.

    The portal's reference makes the call safe to repeat: the same reference
    updates the same application. ``status`` is ``submitted``, ``admitted`` or
    ``rejected``. An admitted applicant gets a student record and login here,
    exactly as if admitted in this system (the account is Google-only unless a
    ``password`` is sent).

    Returns:
        tuple: ``(application, created)``.

    Raises:
        DomainError: unknown programme, missing fields or a bad status.

    """
    reference = str(data.get("external_reference", "")).strip()
    if not reference:
        raise DomainError("external_reference is required.", "missing_reference")
    status = data.get("status", "submitted")
    if status not in Application.Status.values:
        raise DomainError("status must be submitted, admitted or rejected.", "bad_status")
    programme = Programme.objects.filter(code=data.get("programme")).first()
    if programme is None:
        raise DomainError(f"Unknown programme code '{data.get('programme')}'.", "bad_programme")
    semester = Semester.objects.filter(pk=data["entry_semester"]).first() if data.get("entry_semester") else (
        Semester.objects.filter(is_current=True).first() or Semester.objects.order_by("-start_date").first()
    )
    if semester is None:
        raise DomainError("No term exists yet for the applicant's entry.", "no_semester")
    for field in ("first_name", "last_name", "email"):
        if not str(data.get(field, "")).strip():
            raise DomainError(f"{field} is required.", "missing_field")
    application, created = Application.objects.get_or_create(
        external_reference=reference,
        defaults={"first_name": data["first_name"], "last_name": data["last_name"], "email": data["email"],
                  "phone": data.get("phone", ""), "programme": programme, "entry_semester": semester, "source": source},
    )
    if status == Application.Status.ADMITTED and application.status == Application.Status.SUBMITTED:
        admit_application(application, None, data.get("password") or None, "Admitted by the admission portal")
    elif status == Application.Status.REJECTED and application.status == Application.Status.SUBMITTED:
        reject_application(application, None, data.get("note", "Rejected by the admission portal"))
    application.refresh_from_db()
    return application, created


def offer_letter(application):
    """Render the offer letter from the university's own text, filling in this applicant's details.

    The university writes the letter under University rules (``admissions.offer_letter``);
    unknown fields are left as they are, so a typo never breaks the page.
    """
    programme = application.programme
    conditions = get_setting("admissions.conditions")
    options = get_setting("admissions.payment_options")
    numbered = "\n".join(f"{i}. {c}" for i, c in enumerate(conditions, start=1))
    from django.db import connection

    values = {
        "date": timezone.localdate().strftime("%d %B %Y"),
        "name": f"{application.first_name} {application.last_name}",
        "first_name": application.first_name,
        "programme": programme.name,
        "duration": f"{programme.duration_semesters} terms",
        "start_date": application.entry_semester.start_date.strftime("%d %B %Y"),
        "student_number": application.student.student_number if application.student_id else "(given when you are admitted)",
        "university": getattr(connection.tenant, "name", ""),
        "conditions": ("To be fully admitted you must:\n" + numbered) if conditions else "",
        "payment_options": ("Payment options:\n" + "\n".join(f"- {o}" for o in options)) if options else "",
        "signatory": get_setting("admissions.signatory"),
    }
    text = get_setting("admissions.offer_letter")
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def admission_status(application):
    """Return where an admitted student stands: stage, each condition with met or not, and acceptance."""
    conditions = get_setting("admissions.conditions")
    met = set(application.conditions_met)
    return {
        "stage": application.admission_stage,
        "accepted_at": application.accepted_at,
        "conditions": [{"text": c, "met": c in met} for c in conditions],
    }


@transaction.atomic
def set_condition(application, condition, met, by):
    """Tick or untick one condition of a provisional admission; full admission follows once all are met and the offer is accepted.

    Raises:
        DomainError: ``not_provisional`` or ``unknown_condition``.

    """
    application = Application.objects.select_for_update().get(pk=application.pk)
    if application.admission_stage != "provisional":
        raise DomainError("This admission is not provisional.", "not_provisional")
    conditions = get_setting("admissions.conditions")
    if condition not in conditions:
        raise DomainError("That is not one of the university's conditions.", "unknown_condition")
    current = [c for c in application.conditions_met if c != condition]
    application.conditions_met = [c for c in conditions if c in current or (met and c == condition)]
    application.save(update_fields=["conditions_met"])
    return _promote_if_ready(application)


def _promote_if_ready(application):
    """Make the admission full when the offer is accepted and every condition is met."""
    conditions = get_setting("admissions.conditions")
    if application.accepted_at and all(c in application.conditions_met for c in conditions):
        application.admission_stage = "full"
        application.save(update_fields=["admission_stage"])
        from core.notifications import notify

        notify(application.student.user, "You are now fully admitted", "Every condition of your offer has been met.")
    return application


@transaction.atomic
def accept_offer(student):
    """Accept the offer online (the student's signed acceptance and registration form).

    Raises:
        DomainError: ``no_offer`` when the student has no admission record here.

    """
    application = Application.objects.select_for_update().filter(student=student).first()
    if application is None:
        raise DomainError("There is no offer to accept.", "no_offer")
    if not application.accepted_at:
        application.accepted_at = timezone.now()
        application.save(update_fields=["accepted_at"])
    if application.admission_stage == "provisional":
        application = _promote_if_ready(application)
    return application
