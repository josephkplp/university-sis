"""Course catalogue, offerings per semester, timetable and registrations."""

from django.db import models


class Course(models.Model):
    """A course in the catalogue (independent of any semester)."""

    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    credits = models.PositiveSmallIntegerField(default=3)
    unit = models.ForeignKey("academics.OrgUnit", on_delete=models.PROTECT, related_name="courses")
    prerequisites = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="required_by")

    class Meta:
        """Order by code."""

        ordering = ["code"]

    def __str__(self):
        """Return code and title."""
        return f"{self.code} {self.title}"


class Curriculum(models.Model):
    """A course placed in a programme's study plan.

    ``is_core`` courses are enrolled automatically (by an automation rule) once
    a student is cleared; others are electives the student chooses.
    """

    programme = models.ForeignKey("academics.Programme", on_delete=models.CASCADE, related_name="curriculum")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="curriculum_entries")
    year_of_study = models.PositiveSmallIntegerField(default=1)
    semester_number = models.PositiveSmallIntegerField(default=1)
    is_core = models.BooleanField(default=True)
    stage = models.PositiveSmallIntegerField(default=1, help_text="Order in the programme: 1 is first. Not tied to the calendar.")
    offered_terms = models.JSONField(default=list, blank=True, help_text="Term numbers the module runs in; empty means every term")

    class Meta:
        """A course appears once per programme; order by year and semester."""

        verbose_name_plural = "curricula"
        constraints = [models.UniqueConstraint(fields=["programme", "course"], name="uniq_curriculum")]
        ordering = ["programme", "stage", "year_of_study", "semester_number", "course"]


class Offering(models.Model):
    """A course taught in a particular semester by a lecturer."""

    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="offerings")
    semester = models.ForeignKey("academics.Semester", on_delete=models.PROTECT, related_name="offerings")
    lecturer = models.ForeignKey(
        "academics.Staff", null=True, blank=True, on_delete=models.SET_NULL, related_name="offerings"
    )
    capacity = models.PositiveIntegerField(default=100)

    class Meta:
        """A course is offered at most once per semester."""

        constraints = [models.UniqueConstraint(fields=["course", "semester"], name="uniq_offering")]
        ordering = ["semester", "course"]

    def __str__(self):
        """Return course and semester."""
        return f"{self.course.code} {self.semester}"


class TimetableSlot(models.Model):
    """A weekly teaching slot of an offering (weekday 0 = Monday)."""

    offering = models.ForeignKey(Offering, on_delete=models.CASCADE, related_name="slots")
    weekday = models.PositiveSmallIntegerField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    venue = models.CharField(max_length=100)

    class Meta:
        """Order by day and time."""

        ordering = ["weekday", "start_time"]


class Registration(models.Model):
    """A student's enrolment in an offering. Dropped rows are kept for history."""

    class Status(models.TextChoices):
        """Registration state."""

        REGISTERED = "registered", "Registered"
        DROPPED = "dropped", "Dropped"
        REQUESTED = "requested", "Waiting for the coordinator"
        ASSIGNED = "assigned", "Offered by the coordinator"
        DECLINED = "declined", "Declined by the student"
        REJECTED = "rejected", "Rejected by the coordinator"

    student = models.ForeignKey("academics.Student", on_delete=models.CASCADE, related_name="registrations")
    offering = models.ForeignKey(Offering, on_delete=models.PROTECT, related_name="registrations")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.REGISTERED)
    kind = models.CharField(max_length=20, default="normal")  # validated against setting registration.kinds
    registered_at = models.DateTimeField(auto_now_add=True)
    dropped_at = models.DateTimeField(null=True, blank=True)
    drop_requested = models.BooleanField(default=False)  # student asked to drop; the coordinator decides
    note = models.CharField(max_length=300, blank=True)  # coordinator's reason when rejecting

    class Meta:
        """One row per student per offering."""

        constraints = [models.UniqueConstraint(fields=["student", "offering"], name="uniq_registration")]
        ordering = ["-registered_at"]
