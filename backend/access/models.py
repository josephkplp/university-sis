"""University-defined roles and who holds them where."""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Role(models.Model):
    """A named bundle of permissions, defined by the university.

    ``permissions`` is a list of codes from ``access.catalog.PERMISSIONS``.
    ``is_protected`` roles (the admin role) cannot be edited or deleted.
    """

    code = models.SlugField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    permissions = models.JSONField(default=list)
    is_protected = models.BooleanField(default=False)

    class Meta:
        """Order by name."""

        ordering = ["name"]

    def __str__(self):
        """Return the role name."""
        return self.name


class RoleAssignment(models.Model):
    """A person holding a role, optionally limited to one unit and everything below it.

    * ``unit`` empty -> the role applies across the whole university.
    * ``position`` records the place in the hierarchy: the unit's ``head``, an
      ``assistant`` to the head, someone ``acting`` through delegation, or an
      ordinary ``member``. Assistants have their *own* role, usually with
      fewer permissions than the head.
    * ``starts_on`` / ``ends_on`` limit the period (used for acting cover).
    * ``delegated_from`` links an acting assignment to the original one.
    """

    class Position(models.TextChoices):
        """Place of the holder in the unit."""

        HEAD = "head", "Head"
        ASSISTANT = "assistant", "Assistant"
        ACTING = "acting", "Acting"
        MEMBER = "member", "Member"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assignments")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="assignments")
    unit = models.ForeignKey(
        "academics.OrgUnit", null=True, blank=True, on_delete=models.CASCADE, related_name="assignments"
    )
    position = models.CharField(max_length=10, choices=Position.choices, default=Position.MEMBER)
    title = models.CharField(max_length=100, blank=True, help_text='e.g. "Dean, School of Science"')
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    delegated_from = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="delegations"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def is_current(self, today=None):
        """Return True if the assignment is active and inside its date window."""
        today = today or timezone.localdate()
        if not self.is_active:
            return False
        if self.starts_on and self.starts_on > today:
            return False
        return not (self.ends_on and self.ends_on < today)
