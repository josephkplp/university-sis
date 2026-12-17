"""Hierarchy, scoped roles, assistants, delegation and per-university settings."""

import datetime

import pytest

from academics.services import create_unit
from access.services import Scope, delegate, ensure_admin_remains, scope_for
from core.exceptions import DomainError
from core.settings_registry import get_setting, set_setting
from tests.base import World


class HierarchyTests(World):
    """The university-defined tree."""

    def test_paths_nest(self):
        """A child's path extends its parent's path."""
        assert self.cs.path.startswith(self.school.path)
        assert self.cs.path != self.math.path

    def test_child_must_sit_on_deeper_level(self):
        """A school cannot be created under a department."""
        with pytest.raises(DomainError):
            create_unit(name="X", code="X", level=self.level_school, parent=self.cs)

    def test_head_scope_covers_own_unit_only(self):
        """A department head covers their department, not the neighbour."""
        scope = scope_for(self.hod_cs, "structure.manage")
        assert scope.covers(self.cs)
        assert not scope.covers(self.math)

    def test_scope_flows_down_the_tree(self):
        """A role at the school covers its departments."""
        dean = self.make_user("dean@uni1.ac.ug", "dean", self.school, "head")
        scope = scope_for(dean, "structure.manage")
        assert (scope.covers(self.cs) and scope.covers(self.math))

    def test_university_wide_role_is_everywhere(self):
        """Registrar holds the permission everywhere."""
        assert isinstance(scope_for(self.registrar, "structure.manage"), Scope)
        assert scope_for(self.registrar, "structure.manage").everywhere


class ScopedWriteTests(World):
    """Heads and assistants act only within their unit and permissions."""

    def _course(self, unit):
        """Return a course payload for ``unit``."""
        return {"code": f"C{unit.pk}", "title": "T", "credits": 3, "unit": unit.pk, "prerequisites": []}

    def test_head_creates_course_in_own_department_only(self):
        """The CS head can add a CS course but not a Maths course."""
        assert self.api("post", "/api/courses/", self.hod_cs, self._course(self.cs)).status_code == 201
        assert self.api("post", "/api/courses/", self.hod_cs, self._course(self.math)).status_code == 403

    def test_assistant_has_fewer_permissions_than_head(self):
        """An assistant can read staff but cannot change the structure."""
        assert self.api("get", "/api/staff/", self.assistant_cs).status_code == 200
        assert self.api("post", "/api/courses/", self.assistant_cs, self._course(self.cs)).status_code == 403

    def test_university_can_edit_a_role(self):
        """Giving the assistant a permission changes what they can do (no code change)."""
        from access.models import Role

        role = Role.objects.get(code="assistant")
        role.permissions = [*role.permissions, "structure.manage"]
        role.save()
        assert self.api("post", "/api/courses/", self.assistant_cs, self._course(self.cs)).status_code == 201

    def test_staff_list_is_scoped(self):
        """The Maths head does not see Computing staff."""
        rows = self.api("get", "/api/staff/", self.hod_math).json()
        rows = rows["results"] if isinstance(rows, dict) else rows
        assert rows == []


class DelegationTests(World):
    """Acting cover for a head."""

    def prepare(self):
        """Find the CS head's assignment."""
        super().prepare()
        self.head_assignment = self.hod_cs.assignments.get()

    def test_delegate_gives_temporary_power(self):
        """The assistant acts as head until the end date, then loses it."""
        today = datetime.date.today()
        acting = delegate(self.head_assignment, self.assistant_cs, today + datetime.timedelta(days=3))
        assert acting.is_current()
        assert scope_for(self.assistant_cs, "approvals.act").covers(self.cs)
        acting.ends_on = today - datetime.timedelta(days=1)
        acting.starts_on = today - datetime.timedelta(days=5)
        acting.save()
        assert not scope_for(self.assistant_cs, "approvals.act")

    def test_no_redelegation(self):
        """Acting cover cannot be passed on."""
        acting = delegate(self.head_assignment, self.assistant_cs, datetime.date.today())
        with pytest.raises(DomainError):
            delegate(acting, self.lecturer_user, datetime.date.today())

    def test_cover_cannot_outlast_original(self):
        """An original with an end date limits the cover."""
        self.head_assignment.ends_on = datetime.date.today() + datetime.timedelta(days=2)
        self.head_assignment.save()
        with pytest.raises(DomainError):
            delegate(self.head_assignment, self.assistant_cs, datetime.date.today() + datetime.timedelta(days=9))

    def test_admin_cannot_be_removed_when_last(self):
        """The last admin assignment is protected."""
        with pytest.raises(DomainError):
            ensure_admin_remains(excluding_assignment=self.admin.assignments.get())


class SettingsTests(World):
    """Per-university rules."""

    def test_defaults_and_override(self):
        """A university can change a default."""
        assert get_setting("marks.coursework_max") == 40
        set_setting("marks.coursework_max", 30)
        assert get_setting("marks.coursework_max") == 30

    def test_invalid_values_rejected(self):
        """Bad values and unknown keys are refused."""
        with pytest.raises(DomainError):
            set_setting("marks.coursework_max", 500)
        with pytest.raises(DomainError):
            set_setting("nonsense", 1)

    def test_api_needs_settings_manage(self):
        """Only holders of settings.manage may change settings."""
        assert self.api("patch", "/api/settings/", self.registrar, {"fees.clearance_percent": 50}).status_code == 403
        resp = self.api("patch", "/api/settings/", self.admin, {"fees.clearance_percent": 50})
        assert resp.status_code == 200
        assert get_setting("fees.clearance_percent") == 50
