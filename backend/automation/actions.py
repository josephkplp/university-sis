"""Actions an automation rule can run.

Only official, routine steps are automated here. Personal choices of a student
(electives, retakes, contact details) are never done for them.
Each action takes ``(student, config, context)`` and returns a short message.
"""

from datetime import timedelta

from django.utils import timezone

from core.exceptions import DomainError
from core.notifications import notify

TRIGGERS = {
    "student.admitted": "A student has been admitted",
    "payment.recorded": "A payment has been recorded",
}


def issue_invoice(student, config, context):
    """Issue the current semester's invoice (``config.due_days`` days from now, optional)."""
    from academics.models import Semester
    from fees.services import issue_invoice as issue

    semester = Semester.objects.filter(is_current=True).first()
    if semester is None:
        raise DomainError("No current semester.", "no_current_semester")
    days = config.get("due_days")
    due = timezone.localdate() + timedelta(days=int(days)) if days else None
    invoice = issue(student, semester, due)
    return f"Invoice {invoice.amount} issued for {semester}."


def enrol_core_courses(student, config, context):
    """Register the student for core courses of their year/semester (stops if fees are not cleared)."""
    from academics.models import Semester
    from courses.models import Curriculum, Offering
    from courses.services import register_student

    semester = Semester.objects.filter(is_current=True).first()
    if semester is None:
        raise DomainError("No current semester.", "no_current_semester")
    entries = Curriculum.objects.filter(
        programme=student.programme, year_of_study=student.year_of_study,
        semester_number=semester.number, is_core=True,
    )
    done = 0
    for entry in entries:
        offering = Offering.objects.filter(course=entry.course, semester=semester).first()
        if offering is None:
            continue
        try:
            register_student(student, offering)
            done += 1
        except DomainError as exc:
            if exc.code == "fees_not_cleared":
                return "Waiting for fee clearance."
            if exc.code != "already_registered":
                raise
    return f"Enrolled in {done} core course(s)."


def send_notification(student, config, context):
    """Send the student an in-app notification (``config.title`` / ``config.body``)."""
    notify(student.user, config.get("title", "Notice"), config.get("body", ""))
    return "Notification sent."


ACTIONS = {
    "issue_invoice": issue_invoice,
    "enrol_core_courses": enrol_core_courses,
    "send_notification": send_notification,
}
