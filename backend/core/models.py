"""Per-university configuration values and in-app notifications."""

from django.conf import settings
from django.db import models


class Setting(models.Model):
    """One configuration value chosen by the university (key -> JSON value).

    Keys and their defaults are declared in ``core.settings_registry``; a row
    exists only once a university has overridden the default.
    """

    key = models.CharField(max_length=100, unique=True)
    value = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        """Return the key."""
        return self.key


class Notification(models.Model):
    """A message shown to one user inside the app."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]
