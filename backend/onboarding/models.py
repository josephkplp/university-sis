"""Progress of a university through its first-run setup wizard."""

from django.db import models


class SetupState(models.Model):
    """One row per university schema (``pk=1``): what was answered, which steps are done.

    ``answers`` maps ``"step.question"`` to the value given, so a later step can
    depend on an earlier answer (for example, the approval chain on the shape of
    the structure). ``done`` lists the keys of finished steps.
    """

    answers = models.JSONField(default=dict, blank=True)
    done = models.JSONField(default=list, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get(cls):
        """Return the single row, creating it on first use."""
        return cls.objects.get_or_create(pk=1)[0]

    def __str__(self):
        """Return a short status label."""
        return "complete" if self.completed_at else f"{len(self.done)} steps done"
