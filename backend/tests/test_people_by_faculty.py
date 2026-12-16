"""Students and staff organised by faculty; administrators enrol staff."""

from academics.models import Staff
from access.models import Role
from tests.base import SISTestCase


class FacultyGroupingTests(SISTestCase):
    """Student and staff lists name the faculty (top-level unit) each record belongs to."""

    def test_students_carry_their_faculty(self):
        """A student in a Computing programme belongs to the Science school."""
        self.make_student()
        row = self.api("get", "/api/students/", self.registrar).json()
        row = (row["results"] if isinstance(row, dict) else row)[0]
        self.assertEqual((row["faculty"], row["faculty_name"]), (self.school.id, "Science"))
        self.assertEqual(row["programme_name"], "BSc Computer Science")

    def test_staff_carry_faculty_unit_and_roles(self):
        """The lecturer's row shows the department, the faculty above it and the role held."""
        rows = self.api("get", "/api/staff/", self.admin).json()
        row = next(r for r in (rows["results"] if isinstance(rows, dict) else rows) if r["staff_number"] == "S001")
        self.assertEqual((row["unit_name"], row["faculty_name"]), ("Computing", "Science"))
        self.assertEqual(row["roles"], ["Lecturer"])


class EnrolStaffTests(SISTestCase):
    """``POST /api/staff/enrol/`` creates the login, the staff record and the role."""

    def enrol(self, user, **data):
        """Enrol a member of staff as ``user``."""
        return self.api("post", "/api/staff/enrol/", user, data)

    def test_admin_enrols_a_lecturer_with_a_temporary_password(self):
        """Staff number, unit, role and a one-time password that must be changed."""
        lecturer = Role.objects.get(code="lecturer")
        resp = self.enrol(self.admin, email="Mary.Ateng@uni1.ac.ug", first_name="Mary", last_name="Ateng",
                          unit=self.math.id, title="Lecturer", role=lecturer.id)
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertTrue(body["one_time_password"])
        self.assertEqual(body["staff"]["faculty_name"], "Science")
        self.assertEqual(body["staff"]["roles"], ["Lecturer"])
        staff = Staff.objects.get(user__email="mary.ateng@uni1.ac.ug")
        self.assertTrue(staff.staff_number.endswith("-S-001"))
        self.assertTrue(staff.user.must_change_password)
        login = self.client.post("/api/auth/login/", {"email": "mary.ateng@uni1.ac.ug",
                                 "password": body["one_time_password"]}, content_type="application/json")
        self.assertIn("marks.enter", login.json()["user"]["permissions"])

    def test_google_enrolment_needs_a_workspace_email(self):
        """Google sign-in staff must have an email in the university's Workspace domain."""
        ok = self.enrol(self.admin, email="john@uni1.ac.ug", signin="google", unit=self.cs.id)
        self.assertEqual(ok.status_code, 201)
        self.assertIsNone(ok.json()["one_time_password"])
        gmail = self.enrol(self.admin, email="john@gmail.com", signin="google")
        self.assertEqual(gmail.json()["code"], "google_wrong_domain")

    def test_numbers_are_unique_and_emails_too(self):
        """Each enrolment gets the next number; an email cannot be enrolled twice."""
        first = self.enrol(self.admin, email="a@uni1.ac.ug").json()["staff"]["staff_number"]
        second = self.enrol(self.admin, email="b@uni1.ac.ug").json()["staff"]["staff_number"]
        self.assertNotEqual(first, second)
        self.assertEqual(self.enrol(self.admin, email="a@uni1.ac.ug").json()["code"], "email_taken")

    def test_only_user_managers_may_enrol(self):
        """A registrar (no ``users.manage``) is refused."""
        self.assertEqual(self.enrol(self.registrar, email="c@uni1.ac.ug").status_code, 403)
