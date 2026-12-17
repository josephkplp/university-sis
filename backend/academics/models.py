"""University structure, people records and admissions.

Everything here lives inside one university's schema. The structure is
**defined by each university**: it names its own levels (e.g. College >
School > Department) and builds its own tree of units.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q


class OrgLevel(models.Model):
    """A named level of the hierarchy, e.g. "College" (rank 1), "Department" (rank 3).

    A unit's parent must sit on a level with a *lower* rank, so each university
    can have as many or as few levels as it needs.
    """

    name = models.CharField(max_length=100, unique=True)
    rank = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        """Top of the hierarchy first."""

        ordering = ["rank"]

    def __str__(self):
        """Return the level name."""
        return self.name


class OrgUnit(models.Model):
    """One node of the university tree (a college, school, department ...).

    ``path`` is a materialised path such as ``/1/4/9/`` (ancestor ids). It lets
    "this unit and everything below it" be answered with a single prefix
    match, which is how role scope works.
    """

    level = models.ForeignKey(OrgLevel, on_delete=models.PROTECT, related_name="units")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=30, unique=True)
    path = models.CharField(max_length=500, blank=True, db_index=True)

    class Meta:
        """Order by path so parents come before their children."""

        ordering = ["path"]

    def __str__(self):
        """Return code and name."""
        return f"{self.code} {self.name}"


class Programme(models.Model):
    """A degree programme owned by a unit and offered to students."""

    unit = models.ForeignKey(OrgUnit, on_delete=models.PROTECT, related_name="programmes")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    duration_semesters = models.PositiveSmallIntegerField(default=6)
    max_credits_per_semester = models.PositiveSmallIntegerField(default=24)

    class Meta:
        """Order by code."""

        ordering = ["code"]

    def __str__(self):
        """Return code and name."""
        return f"{self.code} {self.name}"


class Semester(models.Model):
    """A teaching term, e.g. "2026/2027 Semester 1" (or "Trimester 1" on a three-term year).

    ``registration_open`` gates course registration. At most one semester can
    be ``is_current`` at a time (enforced by a database constraint).
    """

    year_label = models.CharField(max_length=9, help_text='e.g. "2026/2027"')
    number = models.PositiveSmallIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()
    registration_open = models.BooleanField(default=False)
    is_current = models.BooleanField(default=False)

    class Meta:
        """One row per (year, number); a single current semester."""

        ordering = ["-year_label", "-number"]
        constraints = [
            models.UniqueConstraint(fields=["year_label", "number"], name="uniq_semester"),
            models.UniqueConstraint(
                fields=["is_current"], condition=Q(is_current=True), name="one_current_semester"
            ),
        ]

    def __str__(self):
        """Return e.g. ``2026/2027 S1`` (``T1`` when the university uses trimesters)."""
        from core.settings_registry import get_setting  # lazy: avoids an import cycle

        letter = "T" if get_setting("academics.term_system") == "trimester" else "S"
        return f"{self.year_label} {letter}{self.number}"


class Staff(models.Model):
    """A lecturer or other staff member (linked to a login)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="staff")
    staff_number = models.CharField(max_length=30, unique=True)
    unit = models.ForeignKey(OrgUnit, null=True, blank=True, on_delete=models.SET_NULL, related_name="staff")
    title = models.CharField(max_length=50, blank=True)

    class Meta:
        """Plural name for the admin."""

        verbose_name_plural = "staff"
        ordering = ["staff_number"]

    def __str__(self):
        """Return staff number and name."""
        return f"{self.staff_number} {self.user.full_name}"


class Student(models.Model):
    """An enrolled student (linked to a login).

    Integrity fields (``student_number``, ``programme``, ``status``,
    ``fee_category``, ``year_of_study``) are changed only by staff or through
    an approval. The student may edit only ``phone`` and confirm their bio-data.
    """

    class Status(models.TextChoices):
        """Lifecycle state; only ``active`` students may register for courses."""

        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        GRADUATED = "graduated", "Graduated"
        WITHDRAWN = "withdrawn", "Withdrawn"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student")
    student_number = models.CharField(max_length=40, unique=True)
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, related_name="students")
    entry_semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="entrants")
    fee_category = models.ForeignKey(
        "fees.FeeCategory", null=True, blank=True, on_delete=models.SET_NULL, related_name="students"
    )
    year_of_study = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    phone = models.CharField(max_length=30, blank=True)
    biodata_confirmed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """Return student number and name."""
        return f"{self.student_number} {self.user.full_name}"


class Application(models.Model):
    """An admission application, reviewed by staff with the right scope.

    Admitting an application creates the student's login and ``Student`` row
    (see ``academics.services.admit_application``).
    """

    class Status(models.TextChoices):
        """Review outcome."""

        SUBMITTED = "submitted", "Submitted"
        ADMITTED = "admitted", "Admitted"
        REJECTED = "rejected", "Rejected"

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT)
    entry_semester = models.ForeignKey(Semester, on_delete=models.PROTECT)
    fee_category = models.ForeignKey("fees.FeeCategory", null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED)
    decision_note = models.CharField(max_length=500, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    student = models.OneToOneField(Student, null=True, blank=True, on_delete=models.SET_NULL)
    admission_stage = models.CharField(max_length=12, blank=True, default="", help_text="provisional or full, once admitted")
    conditions_met = models.JSONField(default=list, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    source = models.CharField(max_length=20, default="here", help_text="here, or the name of the external admission portal")
    external_reference = models.CharField(max_length=80, blank=True, null=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]

    def __str__(self):
        """Return the applicant's name and status."""
        return f"{self.first_name} {self.last_name} ({self.status})"


class NumberSequence(models.Model):
    """A named counter used to hand out gap-free, race-safe student numbers."""

    key = models.CharField(max_length=60, unique=True)
    last = models.PositiveIntegerField(default=0)
