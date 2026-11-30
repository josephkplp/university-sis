"""Automation rules (configured by each university) and their run log."""

from django.db import models


class AutomationRule(models.Model):
    """Do ``action`` for a student when ``trigger`` happens."""

    name = models.CharField(max_length=120)
    trigger = models.CharField(max_length=40)
    action = models.CharField(max_length=40)
    config = models.JSONField(default=dict, blank=True)
    is_enabled = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        """Run in order."""

        ordering = ["trigger", "order", "id"]

    def __str__(self):
        """Return the rule name."""
        return self.name


class AutomationLog(models.Model):
    """What happened when a rule ran, so staff can see and retry failures."""

    rule = models.ForeignKey(AutomationRule, null=True, on_delete=models.SET_NULL, related_name="logs")
    trigger = models.CharField(max_length=40)
    student = models.ForeignKey("academics.Student", null=True, on_delete=models.SET_NULL, related_name="+")
    ok = models.BooleanField()
    message = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]
