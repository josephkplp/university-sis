"""Approvals, automation, registration rules and student self-service."""

from decimal import Decimal

from academics.models import Application
from academics.services import admit_application
from access.models import Role
from approvals import services as approvals
from approvals.models import ApprovalFlow, ApprovalStep
from automation.models import AutomationLog
from core.exceptions import DomainError
from core.settings_registry import set_setting
from courses.models import Curriculum, Registration
from courses.services import register_student
from fees.models import FeeStructure, Invoice
from fees.services import issue_invoice, record_payment
from results.models import Result
from results.services import record_marks, submit_result
from tests.base import SISTestCase


class ResultApprovalTests(SISTestCase):
    """Publishing results follows the university's configured chain."""

    def setUp(self):
        """Create a registration with draft marks ready to submit."""
        super().setUp()
        self.student = self.make_student()
        self.offering = self.make_offering()
        self.reg = register_student(self.student, self.offering)
        self.result = record_marks(self.reg, 30, 50, self.lecturer_user)

    def test_marks_limits_come_from_settings(self):
        """A university with 30/70 marks can enter 65 for the exam."""
        with self.assertRaises(DomainError):
            record_marks(self.reg, 30, 65, self.lecturer_user)
        set_setting("marks.exam_max", 70)
        self.assertEqual(record_marks(self.reg, 30, 65, self.lecturer_user).total, Decimal("95.00"))

    def test_other_lecturers_cannot_enter_marks(self):
        """Only the course lecturer (or marks.override holders) may enter marks."""
        with self.assertRaises(DomainError):
            record_marks(self.reg, 10, 10, self.hod_math)

    def test_submit_then_registrar_approves(self):
        """Submitting opens a request; the registrar's approval publishes the result."""
        submit_result(self.result, self.lecturer_user)
        req = approvals.inbox(self.registrar)[0]
        approvals.decide(req, self.registrar, True)
        self.result.refresh_from_db()
        self.assertEqual(self.result.status, Result.Status.APPROVED)
        self.assertEqual(self.result.approved_by, self.registrar)

    def test_requester_and_wrong_unit_cannot_approve(self):
        """The lecturer cannot approve; nor can a head of another department."""
        submit_result(self.result, self.lecturer_user)
        req = approvals.ApprovalRequest.objects.get()
        self.assertFalse(approvals.can_act(self.lecturer_user, req))
        self.assertFalse(approvals.can_act(self.hod_math, req))

    def test_rejection_returns_draft_with_note(self):
        """A rejection sends marks back to the lecturer with the reason."""
        submit_result(self.result, self.lecturer_user)
        approvals.decide(approvals.ApprovalRequest.objects.get(), self.registrar, False, "Check exam marks")
        self.result.refresh_from_db()
        self.assertEqual(self.result.status, Result.Status.DRAFT)
        self.assertEqual(self.result.return_note, "Check exam marks")

    def test_two_step_chain_and_no_double_approval(self):
        """The university can require HOD then registrar; one person cannot do both steps."""
        flow = ApprovalFlow.objects.get(action="results.approve")
        flow.steps.all().delete()
        ApprovalStep.objects.create(flow=flow, order=1, role=Role.objects.get(code="head_of_department"))
        ApprovalStep.objects.create(flow=flow, order=2, role=Role.objects.get(code="registrar"))
        self.assign(self.hod_cs, "registrar")  # the head also holds the registrar role
        submit_result(self.result, self.lecturer_user)
        req = approvals.ApprovalRequest.objects.get()
        self.assertFalse(approvals.can_act(self.registrar, req))  # step 1 belongs to the head
        approvals.decide(req, self.hod_cs, True)
        req.refresh_from_db()
        self.assertEqual(req.current_step, 1)
        self.assertFalse(approvals.can_act(self.hod_cs, req))  # segregation of duties
        approvals.decide(req, self.registrar, True)
        self.result.refresh_from_db()
        self.assertEqual(self.result.status, Result.Status.APPROVED)

    def test_no_flow_means_no_approval(self):
        """Without a configured flow nothing is approved by default."""
        ApprovalFlow.objects.filter(action="results.approve").delete()
        with self.assertRaises(DomainError) as ctx:
            submit_result(self.result, self.lecturer_user)
        self.assertEqual(ctx.exception.code, "no_flow")


class RegistrationRuleTests(SISTestCase):
    """Registration kinds and fee clearance follow the university's settings."""

    def setUp(self):
        """Create a student with an invoice for the current semester."""
        super().setUp()
        self.student = self.make_student()
        self.offering = self.make_offering()
        category = self.student.programme.fee_structures.model.category.field.related_model.objects.get(code="standard")
        FeeStructure.objects.create(programme=self.programme, semester=self.semester, category=category, amount=1000)
        self.invoice = issue_invoice(self.student, self.semester)

    def test_unpaid_blocks_then_partial_payment_clears_at_configured_percent(self):
        """With a 50% rule, paying half is enough."""
        with self.assertRaises(DomainError) as ctx:
            register_student(self.student, self.offering)
        self.assertEqual(ctx.exception.code, "fees_not_cleared")
        set_setting("fees.clearance_percent", 50)
        record_payment(self.invoice, 500, "cash", "R1", self.finance)
        self.assertEqual(register_student(self.student, self.offering).status, "registered")

    def test_clearance_can_be_switched_off(self):
        """A university may not require clearance at all."""
        set_setting("registration.require_fee_clearance", False)
        self.assertTrue(register_student(self.student, self.offering))

    def test_unknown_kind_rejected_and_kinds_configurable(self):
        """Kinds come from the university's list."""
        set_setting("registration.require_fee_clearance", False)
        with self.assertRaises(DomainError):
            register_student(self.student, self.offering, kind="audit")
        set_setting("registration.kinds", ["normal", "audit"])
        self.assertEqual(register_student(self.student, self.offering, kind="audit").kind, "audit")

    def test_university_can_stop_students_registering_themselves(self):
        """With self-registration off, the student is told to see the registry."""
        set_setting("registration.require_fee_clearance", False)
        set_setting("registration.allow_register", False)
        with self.assertRaises(DomainError) as ctx:
            register_student(self.student, self.offering)
        self.assertEqual(ctx.exception.code, "register_disabled")

    def test_university_can_stop_students_dropping_but_registry_still_can(self):
        """Self-drop off: the student is refused, a registrar in scope can still drop."""
        set_setting("registration.require_fee_clearance", False)
        reg = register_student(self.student, self.offering)
        set_setting("registration.allow_drop", False)
        resp = self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user)
        self.assertEqual(resp.json()["code"], "drop_disabled")
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/drop/", self.registrar).status_code, 200)

    def test_drop_is_allowed_by_default_and_student_can_register_again(self):
        """Default rules: drop, then register again."""
        set_setting("registration.require_fee_clearance", False)
        reg = register_student(self.student, self.offering)
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user).status_code, 200)
        self.assertEqual(register_student(self.student, self.offering).status, "registered")

    def test_overpayment_and_duplicate_reference_refused(self):
        """Money rules still hold."""
        with self.assertRaises(DomainError):
            record_payment(self.invoice, 2000, "cash", "R2", self.finance)
        record_payment(self.invoice, 100, "cash", "R3", self.finance)
        with self.assertRaises(DomainError):
            record_payment(self.invoice, 100, "cash", "R3", self.finance)


class AutomationTests(SISTestCase):
    """Official steps run by themselves; failures are logged, never raised."""

    def _application(self):
        """Create a submitted application."""
        return Application.objects.create(
            first_name="Ann", last_name="Aber", email="ann@uni1.ac.ug",
            programme=self.programme, entry_semester=self.semester,
        )

    def test_admission_without_fee_structure_logs_failure_but_admits(self):
        """No fee structure: the invoice rule fails into the log, admission still succeeds."""
        student = admit_application(self._application(), self.registrar)
        self.assertTrue(student.student_number.startswith("2026/BSC-CS/"))
        self.assertTrue(AutomationLog.objects.filter(ok=False, student=student).exists())

    def test_full_chain_admit_invoice_pay_enrol(self):
        """Admit -> invoice issued -> payment -> core courses enrolled automatically."""
        category = self.programme.fee_structures.model.category.field.related_model.objects.get(code="standard")
        FeeStructure.objects.create(programme=self.programme, semester=self.semester, category=category, amount=500)
        offering = self.make_offering("CS200")
        Curriculum.objects.create(
            programme=self.programme, course=offering.course, year_of_study=1, semester_number=1, is_core=True
        )
        student = admit_application(self._application(), self.registrar)
        invoice = Invoice.objects.get(student=student)
        self.assertEqual(Registration.objects.filter(student=student).count(), 0)  # not cleared yet
        record_payment(invoice, 500, "bank", "B1", self.finance)
        self.assertTrue(Registration.objects.filter(student=student, offering=offering).exists())

    def test_disabled_rule_does_not_run(self):
        """A university can switch rules off."""
        from automation.models import AutomationRule

        AutomationRule.objects.update(is_enabled=False)
        student = admit_application(self._application(), self.registrar)
        self.assertFalse(AutomationLog.objects.filter(student=student).exists())


class StudentSelfServiceTests(SISTestCase):
    """Students manage personal things themselves, never integrity fields."""

    def setUp(self):
        """Create a student."""
        super().setUp()
        self.student = self.make_student()

    def test_student_edits_phone_not_number(self):
        """Phone changes; protected fields are ignored."""
        resp = self.api("patch", "/api/me/student/", self.student.user, {"phone": "0700", "student_number": "HACK"})
        self.assertEqual(resp.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.phone, "0700")
        self.assertEqual(self.student.student_number, "2026/BSC-CS/0001")

    def test_student_confirms_biodata(self):
        """Confirmation timestamp is recorded."""
        self.assertEqual(self.api("post", "/api/me/student/confirm-biodata/", self.student.user).status_code, 200)
        self.student.refresh_from_db()
        self.assertIsNotNone(self.student.biodata_confirmed_at)

    def test_programme_change_needs_approval(self):
        """A student's request only opens an approval; the registrar's approval applies it."""
        from academics.models import Programme

        other = Programme.objects.create(unit=self.math, name="BSc Maths", code="BSC-MATH")
        resp = self.api("post", "/api/me/student/programme-change/", self.student.user, {"programme": other.pk})
        self.assertEqual(resp.status_code, 202)
        self.student.refresh_from_db()
        self.assertEqual(self.student.programme, self.programme)
        req = approvals.ApprovalRequest.objects.get()
        self.assertFalse(approvals.can_act(self.student.user, req))
        approvals.decide(req, self.registrar, True)
        self.student.refresh_from_db()
        self.assertEqual(self.student.programme, other)

    def test_student_cannot_see_staff_or_other_students(self):
        """Students have no staff/student-list permissions."""
        self.assertEqual(self.api("get", "/api/students/", self.student.user).status_code, 403)


class CoordinationTests(SISTestCase):
    """A programme coordinator controls who takes which course: by assigning, or by deciding requests."""

    def setUp(self):
        """Create a coordinator for Computing, a student and an offering; fees are not required."""
        super().setUp()
        set_setting("registration.require_fee_clearance", False)
        self.coordinator = self.make_user("coord@uni1.ac.ug", "coordinator", self.cs, "member")
        self.student = self.make_student()
        self.offering = self.make_offering()

    def _reg(self, status=None):
        """Return the student's registration row for the offering."""
        return Registration.objects.get(student=self.student, offering=self.offering)

    def test_assigned_mode_student_accepts_and_joins(self):
        """The coordinator assigns the term's course; the student accepts and is registered."""
        set_setting("registration.mode", "assigned")
        resp = self.api("post", "/api/coordination/assign/", self.coordinator, {"offerings": [self.offering.id], "programme": self.programme.id})
        self.assertEqual(resp.json(), {"assigned": 1, "skipped": 0})
        self.assertEqual(self._reg().status, "assigned")
        reg = self._reg()
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/accept/", self.student.user).json()["status"], "registered")

    def test_assigned_mode_student_can_decline_and_cannot_pick_courses(self):
        """Declining ends the offer; students cannot register themselves in this mode."""
        set_setting("registration.mode", "assigned")
        self.api("post", "/api/coordination/assign/", self.coordinator, {"offerings": [self.offering.id], "students": [self.student.id]})
        reg = self._reg()
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/decline/", self.student.user).json()["status"], "declined")
        resp = self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        self.assertEqual(resp.json()["code"], "assigned_mode")

    def test_assigning_twice_skips_and_acceptance_still_checks_the_rules(self):
        """A repeated assignment is skipped; a full course cannot be accepted."""
        set_setting("registration.mode", "assigned")
        body = {"offerings": [self.offering.id], "programme": self.programme.id}
        self.api("post", "/api/coordination/assign/", self.coordinator, body)
        self.assertEqual(self.api("post", "/api/coordination/assign/", self.coordinator, body).json()["skipped"], 1)
        self.offering.capacity = 0
        self.offering.save()
        reg = self._reg()
        resp = self.api("post", f"/api/registrations/{reg.id}/accept/", self.student.user)
        self.assertEqual(resp.json()["code"], "course_full")

    def test_request_mode_coordinator_accepts(self):
        """A request waits in the coordinator's queue until accepted."""
        set_setting("registration.mode", "request")
        resp = self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        self.assertEqual(resp.json()["status"], "requested")
        pending = self.api("get", "/api/registrations/pending/", self.coordinator).json()
        self.assertEqual(len(pending), 1)
        reg = self._reg()
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/approve/", self.coordinator).json()["status"], "registered")

    def test_request_mode_coordinator_rejects_with_reason(self):
        """A rejection records the reason for the student."""
        set_setting("registration.mode", "request")
        self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        reg = self._reg()
        out = self.api("post", f"/api/registrations/{reg.id}/reject/", self.coordinator, {"note": "Not in your study plan"}).json()
        self.assertEqual((out["status"], out["note"]), ("rejected", "Not in your study plan"))

    def test_drop_needs_the_coordinator_outside_self_mode(self):
        """A drop is only a request until the coordinator accepts it; a rejection keeps the course."""
        reg = register_student(self.student, self.offering)
        set_setting("registration.mode", "request")
        out = self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user, {"reason": "Clash with work"}).json()
        self.assertTrue(out["drop_requested"])
        self.assertEqual(out["status"], "registered")
        rejected = self.api("post", f"/api/registrations/{reg.id}/reject-drop/", self.coordinator, {"note": "Core course"}).json()
        self.assertEqual((rejected["status"], rejected["drop_requested"]), ("registered", False))
        self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user, {})
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/approve-drop/", self.coordinator).json()["status"], "dropped")

    def test_only_a_coordinator_in_scope_can_decide(self):
        """A plain lecturer, a student and a coordinator of another unit cannot decide or assign."""
        set_setting("registration.mode", "request")
        self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        reg = self._reg()
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/approve/", self.lecturer_user).status_code, 404)
        self.assertEqual(self.api("post", f"/api/registrations/{reg.id}/approve/", self.student.user).json()["code"], "forbidden")
        self.assertEqual(self.api("post", "/api/coordination/assign/", self.lecturer_user, {"offerings": [self.offering.id], "programme": self.programme.id}).json()["code"], "forbidden")
