"""Role seeding, scope calculation and delegation.

*Scope* is the heart of the hierarchy: a role assigned at a unit applies to
that unit **and everything below it**. A role assigned with no unit applies to
the whole university.
"""

from django.db.models import Q
from django.utils import timezone

from core.exceptions import DomainError

from .catalog import DEFAULT_ROLES, PERMISSIONS
from .models import Role, RoleAssignment


def seed_default_roles():
    """Create the starting roles in the current schema (idempotent)."""
    for code, (name, permissions, protected) in DEFAULT_ROLES.items():
        Role.objects.get_or_create(
            code=code, defaults={"name": name, "permissions": permissions, "is_protected": protected}
        )


def validate_permissions(codes):
    """Raise ``DomainError`` if ``codes`` is not a list of known permission codes."""
    if not isinstance(codes, list):
        raise DomainError("permissions must be a list.", "bad_permissions")
    unknown = sorted(set(codes) - set(PERMISSIONS))
    if unknown:
        raise DomainError(f"Unknown permissions: {', '.join(unknown)}.", "bad_permissions")
    return sorted(set(codes))


def current_assignments(user, today=None):
    """Return the user's assignments that are active today."""
    today = today or timezone.localdate()
    return (
        RoleAssignment.objects.filter(user=user, is_active=True)
        .filter(Q(starts_on__isnull=True) | Q(starts_on__lte=today))
        .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
        .select_related("role", "unit")
    )


class Scope:
    """Where a user holds a permission: everywhere, under some units, or nowhere."""

    def __init__(self, everywhere=False, paths=()):
        """Store whether the scope is university-wide and the unit paths it covers."""
        self.everywhere = everywhere
        self.paths = tuple(sorted(set(paths)))

    def __bool__(self):
        """Return True if the user holds the permission anywhere at all."""
        return self.everywhere or bool(self.paths)

    def covers(self, unit):
        """Return True if ``unit`` (an ``OrgUnit`` or None) is inside this scope.

        ``None`` (no unit, e.g. a university-wide record) is covered only by a
        university-wide scope.
        """
        if self.everywhere:
            return True
        if unit is None:
            return False
        return any(unit.path.startswith(path) for path in self.paths)

    def filter(self, queryset, path_lookup):
        """Limit ``queryset`` to rows whose unit path (``path_lookup``) is in scope."""
        if self.everywhere:
            return queryset
        if not self.paths:
            return queryset.none()
        query = Q()
        for path in self.paths:
            query |= Q(**{f"{path_lookup}__startswith": path})
        return queryset.filter(query)


def scope_for(user, permission):
    """Return the ``Scope`` in which ``user`` holds ``permission``."""
    if not user or not user.is_authenticated:
        return Scope()
    if user.is_superuser:
        return Scope(everywhere=True)
    paths = []
    for assignment in current_assignments(user):
        if permission not in assignment.role.permissions:
            continue
        if assignment.unit_id is None:
            return Scope(everywhere=True)
        paths.append(assignment.unit.path)
    return Scope(paths=paths)


def can(user, permission, unit=None):
    """Return True if ``user`` holds ``permission`` (for ``unit`` when given)."""
    scope = scope_for(user, permission)
    return scope.covers(unit) if unit is not None else bool(scope)


def require(user, permission, unit=None):
    """Raise ``DomainError`` (code ``forbidden``) unless ``can(...)`` is true."""
    if not can(user, permission, unit):
        raise DomainError("You do not have permission to do this here.", "forbidden")


def require_everywhere(user, permission):
    """Raise ``DomainError`` unless ``user`` holds ``permission`` university-wide."""
    if not scope_for(user, permission).everywhere:
        raise DomainError("This needs university-wide permission.", "forbidden")


def delegate(assignment, to_user, ends_on, starts_on=None):
    """Let ``to_user`` act in ``assignment``'s role and unit until ``ends_on``.

    Delegation is how a head covers an absence. The cover is time-boxed (it
    stops automatically after ``ends_on``), cannot outlast the original, and
    cannot be passed on again.
    """
    if assignment.delegated_from_id:
        raise DomainError("An acting assignment cannot be delegated again.", "no_redelegation")
    if not assignment.is_current():
        raise DomainError("Only a current assignment can be delegated.", "not_current")
    starts_on = starts_on or timezone.localdate()
    if ends_on < starts_on:
        raise DomainError("ends_on must not be before starts_on.", "bad_dates")
    if assignment.ends_on and ends_on > assignment.ends_on:
        raise DomainError("Cover cannot outlast the original assignment.", "bad_dates")
    if to_user.pk == assignment.user_id:
        raise DomainError("You cannot delegate to yourself.", "bad_delegate")
    return RoleAssignment.objects.create(
        user=to_user, role=assignment.role, unit=assignment.unit,
        position=RoleAssignment.Position.ACTING,
        title=f"Acting {assignment.title}".strip(),
        starts_on=starts_on, ends_on=ends_on, delegated_from=assignment,
    )


def ensure_admin_remains(excluding_assignment=None, excluding_role=None):
    """Raise unless a protected-role (admin) holder would still exist.

    Called before deleting an assignment or role so a university cannot lock
    itself out of its own configuration.
    """
    admins = RoleAssignment.objects.filter(role__is_protected=True, is_active=True, unit__isnull=True)
    if excluding_assignment is not None:
        admins = admins.exclude(pk=excluding_assignment.pk)
    if excluding_role is not None:
        admins = admins.exclude(role=excluding_role)
    if not admins.exists():
        raise DomainError("At least one university administrator must remain.", "last_admin")
