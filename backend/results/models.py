"""Grading scale and per-registration results."""

from django.conf import settings
from django.db import models


class GradeBand(models.Model):
    """One step of the university's grading scale.

    A total score belongs to the band with the highest ``min_score`` that is
    still <= the score, so there are no gaps between bands (e.g. 79.5).
    """

    letter = models.CharField(max_length=3, unique=True)
    min_score = models.DecimalField(max_digits=5, decimal_places=2)
    points = models.DecimalField(max_digits=3, decimal_places=2)
    is_pass = models.BooleanField(default=True)

    class Meta:
        """Highest band first."""

        ordering = ["-min_score"]

    def __str__(self):
        """Return letter and minimum score."""
        return f"{self.letter} (>= {self.min_score})"


class DegreeClass(models.Model):
    """A classification awarded for a cumulative GPA (e.g. "First Class" from 4.40).

    Each university defines its own list. The class of a student is the one
    with the highest ``min_cgpa`` that is still <= their CGPA.
    """

    name = models.CharField(max_length=60, unique=True)
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, unique=True)

    class Meta:
        """Highest class first."""

        ordering = ["-min_cgpa"]
        verbose_name_plural = "degree classes"

    def __str__(self):
        """Return name and threshold."""
        return f"{self.name} (>= {self.min_cgpa})"


class Result(models.Model):
    """Marks for one registration, moving draft -> submitted -> approved.

    Only ``approved`` results appear on transcripts and count towards GPA.
    """

    class Status(models.TextChoices):
        """Review workflow state."""

        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        APPROVED = "approved", "Approved"

    registration = models.OneToOneField(
        "courses.Registration", on_delete=models.CASCADE, related_name="result"
    )
    coursework = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    exam = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    total = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    letter = models.CharField(max_length=3, blank=True)
    points = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    passed = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    return_note = models.CharField(max_length=500, blank=True)
    entered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
