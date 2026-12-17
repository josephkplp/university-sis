"""Tests for the first-run setup wizard: each answer configures the system and steers the next steps."""

import pytest
from django.db import connection
from django.test import override_settings
from django_tenants.test.client import TenantClient
from django_tenants.utils import schema_context

from access.models import Role, RoleAssignment
from access.services import seed_default_roles
from accounts.models import User
from approvals.models import ApprovalFlow
from approvals.services import seed_default_flows
from core.exceptions import DomainError
from core.settings_registry import get_setting
from onboarding import services
from results.models import GradeBand
from results.services import seed_default_degree_classes, seed_default_grade_bands
from tests.base import PASSWORD, World
from universities.models import Domain, University


def chain(action):
    """Return the role codes of an approval flow, in order."""
    return list(ApprovalFlow.objects.get(action=action).steps.values_list("role__code", flat=True))


class WizardOnExistingUniversityTests(World):
    """The wizard on a university that already has a School > Department structure."""

    def step(self, key, answers, user=None):
        """Post one step's answers."""
        return self.api("post", f"/api/setup/steps/{key}/", user or self.admin, {"answers": answers})

    def test_only_university_wide_administrators_may_use_it(self):
        """A lecturer, or a head of department, cannot open the wizard."""
        assert self.api("get", "/api/setup/", self.lecturer_user).status_code == 403
        assert self.api("get", "/api/setup/", self.hod_cs).status_code == 403
        assert self.api("get", "/api/setup/", self.admin).status_code == 200

    def test_structure_step_is_skipped_when_a_structure_exists(self):
        """An existing structure is never overwritten: the step explains why it is skipped."""
        steps = {s["key"]: s for s in self.api("get", "/api/setup/", self.admin).json()["steps"]}
        assert not steps["structure"]["applies"]
        assert "School > Department" in steps["structure"]["skip_reason"]
        assert self.step("structure", {"template": "faculty"}).json()["code"] == "step_skipped"

    def test_google_answer_asks_for_the_workspace_domain(self):
        """Choosing Google makes the domain question required; the domain is stored on the university."""
        assert self.step("signin", {"method": "google"}).json()["code"] == "missing_answer"
        assert self.step("signin", {"method": "both", "google_domain": "Uni1.ac.ug"}).status_code == 200
        self.tenant.refresh_from_db()
        assert self.tenant.google_workspace_domain == "uni1.ac.ug"
        self.step("signin", {"method": "password", "google_domain": "ignored.ac.ug"})
        self.tenant.refresh_from_db()
        assert self.tenant.google_workspace_domain == ""

    def test_fee_percent_is_asked_only_when_clearance_is_required(self):
        """With clearance off, the percent question is hidden and not required."""
        assert self.step("fees", {"require_clearance": False}).status_code == 200
        assert not get_setting("registration.require_fee_clearance")
        self.step("fees", {"require_clearance": True, "clearance_percent": 60})
        assert get_setting("fees.clearance_percent") == 60
        assert self.step("fees", {"require_clearance": True, "clearance_percent": 150}).json()["code"] == "bad_answer"

    def test_approval_chain_follows_the_structure(self):
        """With departments the Head of Department comes first; strict adds the Dean."""
        self.step("approvals", {"level": "standard"})
        assert chain("results.approve") == ["head_of_department", "registrar"]
        self.step("approvals", {"level": "strict"})
        assert chain("results.approve") == ["head_of_department", "dean", "registrar"]
        self.step("approvals", {"level": "light"})
        assert chain("student.deenrol") == ["registrar"]

    def test_grading_scale_and_split(self):
        """The 4-point scale replaces the bands; the split sets the mark limits."""
        self.step("grading", {"split": "30/70", "scale": "four_point"})
        assert str(GradeBand.objects.get(letter="A").points) == "4.00"
        assert (get_setting("marks.coursework_max"), get_setting("marks.exam_max")) == (30, 70)

    def test_calendar_keeps_existing_terms(self):
        """Terms already exist here, so only the term system changes."""
        self.step("calendar", {"term_system": "trimester", "year_label": "2026/2027", "first_term_start": "2027-01-11"})
        assert get_setting("academics.term_system") == "trimester"
        from academics.models import Semester

        assert Semester.objects.count() == 1

    def test_finish_needs_every_applicable_step(self):
        """Finishing early lists what is left; after all steps, the profile says setup is complete."""
        assert self.api("post", "/api/setup/finish/", self.admin).json()["code"] == "setup_incomplete"
        assert not self.api("get", "/api/me/", self.admin).json()["setup_complete"]
        self.step("address", {})
        self.step("signin", {"method": "password"})
        self.step("calendar", {"term_system": "semester", "year_label": "2026/2027"})
        self.step("grading", {"split": "40/60", "scale": "keep"})
        self.step("fees", {"require_clearance": True, "clearance_percent": 100})
        self.step("approvals", {"level": "standard"})
        body = self.api("post", "/api/setup/finish/", self.admin).json()
        assert body["completed"]
        assert self.api("get", "/api/me/", self.admin).json()["setup_complete"]

    @override_settings(DEPLOYMENT_MODE="onprem")
    def test_on_premise_address_becomes_the_primary_domain(self):
        """On-premise, the address answer is routed to the university and made primary."""
        self.step("address", {"domain": "sis.uni1.ac.ug"})
        assert self.tenant.domains.get(is_primary=True).domain == "sis.uni1.ac.ug"

    def test_hosted_address_step_asks_nothing(self):
        """Hosted, the platform team manages addresses, so the step only informs."""
        steps = {s["key"]: s for s in self.api("get", "/api/setup/", self.admin).json()["steps"]}
        assert steps["address"]["questions"] == []
        assert "hosted" in steps["address"]["notes"][0]


@pytest.fixture(scope="module")
def fresh_university(django_db_setup, django_db_blocker):
    """Create an empty university (``fresh``) once for the module and drop it afterwards."""
    from django.conf import settings

    settings.ALLOWED_HOSTS.append("fresh.localhost")
    with django_db_blocker.unblock(), schema_context("public"):
        tenant = University(schema_name="fresh", name="Fresh University")
        tenant.save(verbosity=0)
        Domain.objects.create(domain="fresh.localhost", tenant=tenant, is_primary=True)
    yield tenant
    with django_db_blocker.unblock(), schema_context("public"):
        tenant.delete(force_drop=True)


class WizardOnEmptyUniversityTests:
    """A university fresh from onboarding: no structure yet."""

    @pytest.fixture(autouse=True)
    def _fresh(self, db, fresh_university):
        """Seed what provisioning seeds, and an administrator."""
        self.tenant = fresh_university
        connection.set_tenant(fresh_university)
        seed_default_roles()
        seed_default_grade_bands()
        seed_default_degree_classes()
        seed_default_flows()
        self.admin = User.objects.create_user(email="admin@fresh.ac.ug", password=PASSWORD)
        RoleAssignment.objects.create(user=self.admin, role=Role.objects.get(code="admin"))
        self.client = TenantClient(self.tenant)
        yield
        connection.set_schema_to_public()

    def test_faculty_only_structure_makes_the_dean_the_first_approver(self):
        """Faculties without departments: the structure is built and the Dean heads approvals."""
        services.save_step("structure", {"template": "faculty", "top_units": ["Faculty of Computing", "Faculty of Business"]})
        from academics.models import OrgLevel, OrgUnit

        assert list(OrgLevel.objects.values_list("name", flat=True)) == ["Faculty"]
        assert sorted(OrgUnit.objects.values_list("code", flat=True)) == ["FB", "FC"]
        services.save_step("approvals", {"level": "standard"})
        assert chain("results.approve") == ["dean", "registrar"]
        steps = {s["key"]: s for s in services.describe()["steps"]}
        assert (steps["structure"]["applies"] and steps["structure"]["done"])

    def test_calendar_creates_the_first_term(self):
        """With no terms yet, the start date creates the current term with registration open."""
        services.save_step("calendar", {"term_system": "trimester", "year_label": "2026/2027", "first_term_start": "2027-01-11"})
        from academics.models import Semester

        term = Semester.objects.get()
        assert (term.is_current and term.registration_open)
        assert str(term.end_date) == "2027-04-05"
        with pytest.raises(DomainError):
            services.save_step("calendar", {"term_system": "semester", "year_label": "next year"})

    def test_duplicate_unit_names_are_refused(self):
        """Each top-level unit must be named once."""
        with pytest.raises(DomainError):
            services.save_step("structure", {"template": "faculty", "top_units": ["Science", "science"]})
