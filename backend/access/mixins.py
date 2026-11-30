"""Reusable viewset behaviour for unit-scoped writes."""

from django.db.models import ProtectedError

from core.exceptions import DomainError

from .services import require, require_everywhere


class UnitScopedWriteMixin:
    """Allow writes only inside the unit subtree where the user holds ``write_perm``.

    A head of department with ``structure.manage`` at their department can
    create courses there but not in a neighbouring department. Subclasses
    implement ``unit_of_data`` (unit for incoming data) and ``unit_of_instance``
    (unit of an existing row); ``None`` means "university-wide only".
    """

    def unit_of_data(self, data):
        """Return the ``OrgUnit`` the incoming ``data`` belongs to."""
        raise NotImplementedError

    def unit_of_instance(self, instance):
        """Return the ``OrgUnit`` an existing row belongs to."""
        raise NotImplementedError

    def _check(self, unit):
        """Require ``write_perm`` over ``unit`` (university-wide when None)."""
        if unit is None:
            require_everywhere(self.request.user, self.write_perm)
        else:
            require(self.request.user, self.write_perm, unit)

    def perform_create(self, serializer):
        """Check scope for the new row, then save.

        If the data names no unit (``KeyError``) the row is university-wide,
        which needs university-wide permission.
        """
        try:
            unit = self.unit_of_data(serializer.validated_data)
        except KeyError:
            unit = None
        self._check(unit)
        serializer.save()

    def perform_update(self, serializer):
        """Check scope for the existing row and, if it moves, the new unit."""
        self._check(self.unit_of_instance(serializer.instance))
        try:
            new_unit = self.unit_of_data(serializer.validated_data)
        except KeyError:
            new_unit = None
        if new_unit is not None:
            self._check(new_unit)
        serializer.save()

    def perform_destroy(self, instance):
        """Check scope, then delete; turn database protection into a clear error."""
        self._check(self.unit_of_instance(instance))
        try:
            instance.delete()
        except ProtectedError as exc:
            raise DomainError("This record is in use and cannot be deleted.", "in_use") from exc
