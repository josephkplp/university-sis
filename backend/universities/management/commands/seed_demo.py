"""Create a ready-to-explore demo university with sample people and data."""

import datetime

from django.core.management.base import BaseCommand
from django_tenants.utils import schema_context

from universities.models import University
from universities.services import provision_university

PASSWORD = "Demo@12345"
SCHEMA = "demo"


class Command(BaseCommand):
    """``manage.py seed_demo`` - safe to run on every deploy (does nothing if already seeded)."""

    help = "Provision the 'demo' university with a hierarchy, staff, a student and a few courses."

    def add_arguments(self, parser):
        """Declare the options."""
        parser.add_argument("--domain", default="demo", help="Domain key the browser app sends as X-University.")

    def handle(self, *args, **options):
        """Provision the demo university once, then fill it with sample data."""
        if University.objects.filter(schema_name=SCHEMA).exists():
            self.stdout.write("Demo university already exists - nothing to do.")
            return
        provision_university(
            name="Demo University", short_name="DEMO", schema_name=SCHEMA, domain=options["domain"],
            admin_email="admin@demo.edu", admin_password=PASSWORD, admin_first_name="Demo", admin_last_name="Admin",
        )
        with schema_context(SCHEMA):
            self._fill()
        self.stdout.write(self.style.SUCCESS(f"Demo ready. Sign in as admin@demo.edu / {PASSWORD}"))

    def _user(self, email, first, last, role=None, unit=None, position="member"):
        """Create a user and (optionally) give them a role at ``unit``."""
        from access.models import Role, RoleAssignment
        from accounts.models import User

        user = User.objects.create_user(email=email, password=PASSWORD, first_name=first, last_name=last)
        if role:
            RoleAssignment.objects.create(
                user=user, role=Role.objects.get(code=role), unit=unit, position=position, title=role.replace("_", " ").title()
            )
        return user

    def _fill(self):
        """Create hierarchy, programme, people, courses, fees and one student."""
        from academics.models import OrgLevel, Programme, Semester, Staff, Student
        from academics.services import create_unit
        from courses.models import Course, Curriculum, Offering
        from fees.models import FeeCategory, FeeStructure

        school_level = OrgLevel.objects.create(name="School", rank=1)
        dept_level = OrgLevel.objects.create(name="Department", rank=2)
        school = create_unit(name="School of Computing and Engineering", code="SCE", level=school_level)
        dept = create_unit(name="Department of Computer Science", code="CS", level=dept_level, parent=school)
        semester = Semester.objects.create(
            year_label="2026/2027", number=1, start_date=datetime.date(2026, 8, 3),
            end_date=datetime.date(2026, 12, 18), registration_open=True, is_current=True,
        )
        programme = Programme.objects.create(
            unit=dept, name="Bachelor of Science in Computer Science", code="BSC-CS",
            duration_semesters=6, max_credits_per_semester=24,
        )
        self._user("registrar@demo.edu", "Grace", "Registrar", "registrar")
        self._user("finance@demo.edu", "Felix", "Finance", "finance")
        self._user("hod@demo.edu", "Hilda", "Head", "head_of_department", dept, "head")
        self._user("assistant@demo.edu", "Amos", "Assistant", "assistant", dept, "assistant")
        lecturer_user = self._user("lecturer@demo.edu", "Lydia", "Lecturer", "lecturer", dept)
        lecturer = Staff.objects.create(user=lecturer_user, staff_number="S-001", unit=dept, title="Lecturer")

        category = FeeCategory.objects.get(code="standard")
        FeeStructure.objects.create(programme=programme, semester=semester, category=category, amount=1500000)
        for code, title, core in [
            ("CSC1101", "Introduction to Programming", True),
            ("CSC1102", "Discrete Mathematics", True),
            ("CSC1103", "Communication Skills", False),
        ]:
            course = Course.objects.create(code=code, title=title, credits=4, unit=dept)
            Curriculum.objects.create(programme=programme, course=course, year_of_study=1, semester_number=1, is_core=core)
            Offering.objects.create(course=course, semester=semester, lecturer=lecturer, capacity=200)

        from learning.models import Assignment, Resource

        first = Offering.objects.get(course__code="CSC1101")
        Resource.objects.create(
            offering=first, title="Week 1: Variables and types (notes)", kind="notes",
            url="https://example.org/csc1101/week1.pdf", posted_by=lecturer_user,
        )
        Assignment.objects.create(
            offering=first, title="Exercise 1: Hello, world", max_score=10, created_by=lecturer_user,
            instructions="Write a program that prints your name and your programme. Share the link to your code.",
            due_at=datetime.datetime(2026, 12, 31, 17, 0, tzinfo=datetime.UTC),
        )
        student_user = self._user("student@demo.edu", "Sarah", "Student")
        Student.objects.create(
            user=student_user, student_number="2026/BSC-CS/0001", programme=programme, entry_semester=semester,
            fee_category=category,
        )
