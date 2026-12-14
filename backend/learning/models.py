"""Learning resources, assignments and student submissions for a course offering."""

from django.conf import settings
from django.db import models


class Resource(models.Model):
    """Something a lecturer shares with the class: notes, a reading, a video or a link.

    Files are shared by link (a Drive folder, a video, a PDF on the
    university's own site) so the system never has to store large uploads.
    """

    class Kind(models.TextChoices):
        """What sort of material it is."""

        NOTES = "notes", "Notes"
        SLIDES = "slides", "Slides"
        READING = "reading", "Reading"
        VIDEO = "video", "Video"
        OTHER = "other", "Other"

    offering = models.ForeignKey("courses.Offering", on_delete=models.CASCADE, related_name="resources")
    title = models.CharField(max_length=200)
    description = models.CharField(max_length=500, blank=True)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.NOTES)
    url = models.URLField(max_length=500)
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]


class Assignment(models.Model):
    """Coursework set by the lecturer, with an optional deadline and a maximum score."""

    offering = models.ForeignKey("courses.Offering", on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField(max_length=200)
    instructions = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=10)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Soonest deadline first, undated last."""

        ordering = ["due_at", "-created_at"]


class Submission(models.Model):
    """A student's answer to an assignment (text and/or a link), marked by the lecturer.

    One submission per student per assignment; the student may replace it
    until the lecturer has marked it.
    """

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey("academics.Student", on_delete=models.CASCADE, related_name="submissions")
    text = models.TextField(blank=True)
    url = models.URLField(max_length=500, blank=True)
    submitted_at = models.DateTimeField()
    is_late = models.BooleanField(default=False)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.CharField(max_length=1000, blank=True)
    graded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    graded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """One submission per student per assignment."""

        constraints = [models.UniqueConstraint(fields=["assignment", "student"], name="uniq_submission")]
        ordering = ["submitted_at"]
