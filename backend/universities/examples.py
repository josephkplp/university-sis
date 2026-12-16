"""Example universities for demonstrations, created by ``manage.py seed_demo``.

* ``demo`` - "Demo University", the small sample used by the free hosted demo.
* ``niu`` - the full demonstration, modelled on **public information** about
  Nexus International University, Kampala (niu.ac.ug). See ``niu_demo.py``.
  It is labelled "(example)" everywhere and does not claim that NIU uses or
  endorses this system.
"""

import datetime

from . import niu_demo

PASSWORD = "Demo@12345"

EXAMPLES = {
    "demo": {
        "name": "Demo University", "short_name": "DEMO", "domain": "demo", "admin": "admin@demo.edu",
        "password": PASSWORD,
        "accounts": [
            {"role": "Student", "email": "student@demo.edu"},
            {"role": "Lecturer", "email": "lecturer@demo.edu"},
            {"role": "Head of Department", "email": "hod@demo.edu"},
            {"role": "Registrar", "email": "registrar@demo.edu"},
            {"role": "Finance", "email": "finance@demo.edu"},
            {"role": "Administrator", "email": "admin@demo.edu"},
        ],
    },
    "niu": {
        "name": "Nexus International University (example)", "short_name": "NIU", "domain": "niu",
        "admin": "admin@niu.test", "password": PASSWORD,
        "accounts": niu_demo.ACCOUNTS,
    },
}


def _user(email, first, last, role=None, unit=None, position="member", title=""):
    """Create a user and (optionally) give them a role at ``unit``."""
    from access.models import Role, RoleAssignment
    from accounts.models import User

    user = User.objects.create_user(email=email, password=PASSWORD, first_name=first, last_name=last)
    if role:
        RoleAssignment.objects.create(
            user=user, role=Role.objects.get(code=role), unit=unit, position=position,
            title=title or role.replace("_", " ").title(),
        )
    return user


def _first_course(offering, lecturer_user, url):
    """Give an offering one resource and one assignment so the learning screens have content."""
    from learning.models import Assignment, Resource

    Resource.objects.create(
        offering=offering, title="Week 1: Variables and types (notes)", kind="notes", url=url, posted_by=lecturer_user,
    )
    Assignment.objects.create(
        offering=offering, title="Exercise 1: Hello, world", max_score=10, created_by=lecturer_user,
        instructions="Write a program that prints your name and your programme. Share the link to your code.",
        due_at=datetime.datetime(2027, 1, 15, 17, 0, tzinfo=datetime.UTC),
    )


def fill_demo():
    """Create the Demo University's hierarchy, programme, people, courses, fees and one student."""
    from academics.models import OrgLevel, Programme, Semester, Staff, Student
    from academics.services import create_unit
    from courses.models import Course, Curriculum, Offering
    from fees.models import FeeCategory, FeeStructure
    from onboarding.services import mark_complete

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
    _user("registrar@demo.edu", "Grace", "Registrar", "registrar")
    _user("finance@demo.edu", "Felix", "Finance", "finance")
    _user("hod@demo.edu", "Hilda", "Head", "head_of_department", dept, "head")
    _user("assistant@demo.edu", "Amos", "Assistant", "assistant", dept, "assistant")
    lecturer_user = _user("lecturer@demo.edu", "Lydia", "Lecturer", "lecturer", dept)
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
    _first_course(Offering.objects.get(course__code="CSC1101"), lecturer_user, "https://example.org/csc1101/week1.pdf")
    student_user = _user("student@demo.edu", "Sarah", "Student")
    Student.objects.create(
        user=student_user, student_number="2026/BSC-CS/0001", programme=programme, entry_semester=semester,
        fee_category=category,
    )
    mark_complete()


FILLERS = {"demo": fill_demo, "niu": niu_demo.fill}
