"""Shared test fixtures: one university tenant with its own hierarchy, roles and a few people."""

import datetime
from decimal import Decimal

from django.core.cache import cache
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient

from academics.models import OrgLevel, Programme, Semester, Staff, Student
from academics.services import create_unit
from access.models import Role, RoleAssignment
from access.services import seed_default_roles
from accounts.models import User
from approvals.services import seed_default_flows
from automation.services import seed_default_rules
from courses.models import Course, Offering
from credentials.services import seed_default_clearance
from fees.services import seed_default_category
from results.services import seed_default_degree_classes, seed_default_grade_bands

PASSWORD = "S3cure-pass-123"


class SISTestCase(FastTenantTestCase):
    """A test case running inside the ``uni1`` university schema.

    Hierarchy: School of Science > (Computing, Mathematics departments).

    The ``uni1`` schema is created (and migrated) once per test database and
    reused by every test class; each test runs in a transaction that is rolled
    back, so tests still start from the same state. This, together with
    ``manage.py test --parallel``, keeps the suite fast.
    """

    @classmethod
    def get_test_tenant_domain(cls):
        """Hostname that routes to the test university."""
        return "uni1.localhost"

    @classmethod
    def get_test_schema_name(cls):
        """Return the schema name of the test university."""
        return "uni1"

    @classmethod
    def setup_tenant(cls, tenant):
        """Configure the test university's name and Google Workspace domain."""
        tenant.name = "University One"
        tenant.google_workspace_domain = "uni1.ac.ug"
        tenant.google_client_id = "test-client-id"
        return tenant

    def setUp(self):
        """Seed the university's configuration and a small academic world."""
        super().setUp()
        self.tenant.refresh_from_db()  # undo in-memory changes an earlier test made to the shared tenant
        cache.clear()  # reset login throttling between tests
        self.client = TenantClient(self.tenant)
        seed_default_roles()
        seed_default_grade_bands()
        seed_default_degree_classes()
        seed_default_category()
        seed_default_flows()
        seed_default_rules()
        seed_default_clearance()

        self.level_school = OrgLevel.objects.create(name="School", rank=1)
        self.level_dept = OrgLevel.objects.create(name="Department", rank=2)
        self.school = create_unit(name="Science", code="SCI", level=self.level_school)
        self.cs = create_unit(name="Computing", code="CS", level=self.level_dept, parent=self.school)
        self.math = create_unit(name="Mathematics", code="MATH", level=self.level_dept, parent=self.school)
        self.programme = Programme.objects.create(
            unit=self.cs, name="BSc Computer Science", code="BSC-CS", max_credits_per_semester=9
        )
        self.semester = Semester.objects.create(
            year_label="2026/2027", number=1, start_date=datetime.date(2026, 8, 1),
            end_date=datetime.date(2026, 12, 15), registration_open=True, is_current=True,
        )
        self.admin = self.make_user("admin@uni1.ac.ug", "admin")
        self.registrar = self.make_user("registrar@uni1.ac.ug", "registrar")
        self.finance = self.make_user("finance@uni1.ac.ug", "finance")
        self.hod_cs = self.make_user("hod.cs@uni1.ac.ug", "head_of_department", self.cs, "head")
        self.assistant_cs = self.make_user("asst.cs@uni1.ac.ug", "assistant", self.cs, "assistant")
        self.hod_math = self.make_user("hod.math@uni1.ac.ug", "head_of_department", self.math, "head")
        self.lecturer_user = self.make_user("lect@uni1.ac.ug", "lecturer", self.cs, "member")
        self.lecturer = Staff.objects.create(user=self.lecturer_user, staff_number="S001", unit=self.cs)

    def make_user(self, email, role=None, unit=None, position="member"):
        """Create a user, optionally holding ``role`` at ``unit`` (None = university-wide)."""
        user = User.objects.create_user(email=email, password=PASSWORD)
        if role:
            self.assign(user, role, unit, position)
        return user

    def assign(self, user, role, unit=None, position="member"):
        """Give ``user`` the role ``role`` at ``unit`` and return the assignment."""
        return RoleAssignment.objects.create(
            user=user, role=Role.objects.get(code=role), unit=unit, position=position
        )

    def make_student(self, email="stu@uni1.ac.ug", number="2026/BSC-CS/0001"):
        """Create an active student with a login."""
        user = self.make_user(email)
        return Student.objects.create(
            user=user, student_number=number, programme=self.programme, entry_semester=self.semester
        )

    def make_offering(self, code="CS101", credits=3, capacity=100, lecturer=True, unit=None):
        """Create a course and offer it in the current semester."""
        course = Course.objects.create(code=code, title=f"Course {code}", credits=credits, unit=unit or self.cs)
        return Offering.objects.create(
            course=course, semester=self.semester, capacity=capacity,
            lecturer=self.lecturer if lecturer else None,
        )

    def auth(self, user):
        """Return request kwargs that authenticate as ``user`` via the API."""
        resp = self.client.post(
            "/api/auth/login/", {"email": user.email, "password": PASSWORD}, content_type="application/json"
        )
        assert resp.status_code == 200, resp.content
        return {"HTTP_AUTHORIZATION": f"Bearer {resp.json()['access']}"}

    def api(self, method, path, user=None, data=None):
        """Call the API as ``user`` (or anonymously) and return the response."""
        kwargs = self.auth(user) if user else {}
        if data is not None:
            kwargs["data"] = data
            kwargs["content_type"] = "application/json"
        return getattr(self.client, method)(path, **kwargs)

    @staticmethod
    def money(value):
        """Shorthand for a Decimal amount."""
        return Decimal(str(value))
