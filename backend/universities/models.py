"""Platform-level models: the universities (tenants) and their domains."""

from django.db import models
from django_tenants.models import DomainMixin, TenantMixin


class University(TenantMixin):
    """One university = one tenant = one PostgreSQL schema.

    Besides identifying the tenant, this row stores the university's own
    settings that other apps read through ``connection.tenant``:

    * ``google_workspace_domain`` - the Google Workspace domain whose accounts
      may sign in (e.g. ``students.example.ac.ug``). Empty disables Google sign-in.
    * ``google_client_id`` - optional per-university OAuth client ID; falls back
      to the platform-wide ``GOOGLE_OAUTH_CLIENT_ID`` setting.
    * ``is_active`` - the platform team can suspend a university; its address
      then answers with a notice instead of the system.
    * ``is_example`` - a demonstration university; the sign-in screen shows its
      sample accounts.

    Everything else a university decides (hierarchy, roles, fee clearance,
    marks limits ...) lives inside its own schema, not on this row.
    """

    name = models.CharField(max_length=200)
    short_name = models.CharField(max_length=30, blank=True)
    google_workspace_domain = models.CharField(max_length=253, blank=True)
    google_client_id = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    is_example = models.BooleanField(default=False)
    created_on = models.DateField(auto_now_add=True)

    auto_create_schema = True

    def __str__(self):
        """Return the university's display name."""
        return self.name


class Domain(DomainMixin):
    """A hostname (e.g. ``mak.example.com``) that routes to a University."""


class Installation(models.Model):
    """Facts about this installation as a whole (one row, ``pk=1``).

    On-premise, the first visit shows an install screen. Only someone who can
    read the server's logs knows the one-time ``setup_code`` it prints, so a
    stranger who finds the address first cannot take over the installation.
    """

    setup_code_hash = models.CharField(max_length=128, blank=True)
    installed_at = models.DateTimeField(null=True, blank=True)

    @classmethod
    def get(cls):
        """Return the single row, creating it on first use."""
        return cls.objects.get_or_create(pk=1)[0]

    def __str__(self):
        """Return a short status label."""
        return "installed" if self.installed_at else "not installed"
