"""Platform-level models: the universities (tenants) and their domains."""

from django.db import models
from django_tenants.models import DomainMixin, TenantMixin

PLANS = [("starter", "Starter"), ("standard", "Standard"), ("enterprise", "Enterprise")]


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
    * ``listed`` - shown (with a link to its portal) on the product's home page;
      on by default, so a university appears there as soon as it is onboarded.
    * ``plan`` and ``paid_until`` - the university's subscription with the
      company that runs University SIS (shown and changed in the Platform
      Console; the team pauses a university that stops paying).

    Everything else a university decides (hierarchy, roles, fee clearance,
    marks limits ...) lives inside its own schema, not on this row.
    """

    name = models.CharField(max_length=200)
    short_name = models.CharField(max_length=30, blank=True)
    google_workspace_domain = models.CharField(max_length=253, blank=True)
    google_client_id = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    is_example = models.BooleanField(default=False)
    listed = models.BooleanField(default=True)
    plan = models.CharField(max_length=20, choices=PLANS, default="standard")
    paid_until = models.DateField(null=True, blank=True)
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


class Enquiry(models.Model):
    """A request for a demonstration or a quote, sent from the product's home page.

    The platform team follows it up in the Platform Console and, once the
    university signs up, onboards it from the enquiry.
    """

    class Status(models.TextChoices):
        """Where the enquiry stands."""

        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        WON = "won", "Signed up"
        CLOSED = "closed", "Closed"

    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    institution = models.CharField(max_length=200)
    website = models.CharField(max_length=200, blank=True)
    students = models.PositiveIntegerField(null=True, blank=True)
    plan = models.CharField(max_length=20, choices=PLANS, default="standard")
    deployment = models.CharField(max_length=10, choices=[("hosted", "Hosted"), ("onprem", "On-premise")],
                                  default="hosted")
    message = models.TextField(max_length=2000, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    university = models.ForeignKey(University, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="enquiries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Newest first."""

        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        """Return the institution and contact."""
        return f"{self.institution} ({self.name})"
