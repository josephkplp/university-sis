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

    Everything else a university decides (hierarchy, roles, fee clearance,
    marks limits ...) lives inside its own schema, not on this row.
    """

    name = models.CharField(max_length=200)
    short_name = models.CharField(max_length=30, blank=True)
    google_workspace_domain = models.CharField(max_length=253, blank=True)
    google_client_id = models.CharField(max_length=255, blank=True)
    created_on = models.DateField(auto_now_add=True)

    auto_create_schema = True

    def __str__(self):
        """Return the university's display name."""
        return self.name


class Domain(DomainMixin):
    """A hostname (e.g. ``mak.example.com``) that routes to a University."""
