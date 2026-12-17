"""Approvals, automation, registration rules and student self-service."""

import re
from decimal import Decimal

import pytest

from academics.models import Application, Staff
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
from tests.base import PASSWORD, World


class ResultApprovalTests(World):
    """Publishing results follows the university's configured chain."""

    def prepare(self):
        """Create a registration with draft marks ready to submit."""
        super().prepare()
        self.student = self.make_student()
        self.offering = self.make_offering()
        self.reg = register_student(self.student, self.offering)
        self.result = record_marks(self.reg, 30, 50, self.lecturer_user)

    def test_marks_limits_come_from_settings(self):
        """A university with 30/70 marks can enter 65 for the exam."""
        with pytest.raises(DomainError):
            record_marks(self.reg, 30, 65, self.lecturer_user)
        set_setting("marks.exam_max", 70)
        assert record_marks(self.reg, 30, 65, self.lecturer_user).total == Decimal("95.00")

    def test_other_lecturers_cannot_enter_marks(self):
        """Only the course lecturer (or marks.override holders) may enter marks."""
        with pytest.raises(DomainError):
            record_marks(self.reg, 10, 10, self.hod_math)

    def test_submit_then_registrar_approves(self):
        """Submitting opens a request; the registrar's approval publishes the result."""
        submit_result(self.result, self.lecturer_user)
        req = approvals.inbox(self.registrar)[0]
        approvals.decide(req, self.registrar, True)
        self.result.refresh_from_db()
        assert self.result.status == Result.Status.APPROVED
        assert self.result.approved_by == self.registrar

    def test_requester_and_wrong_unit_cannot_approve(self):
        """The lecturer cannot approve; nor can a head of another department."""
        submit_result(self.result, self.lecturer_user)
        req = approvals.ApprovalRequest.objects.get()
        assert not approvals.can_act(self.lecturer_user, req)
        assert not approvals.can_act(self.hod_math, req)

    def test_rejection_returns_draft_with_note(self):
        """A rejection sends marks back to the lecturer with the reason."""
        submit_result(self.result, self.lecturer_user)
        approvals.decide(approvals.ApprovalRequest.objects.get(), self.registrar, False, "Check exam marks")
        self.result.refresh_from_db()
        assert self.result.status == Result.Status.DRAFT
        assert self.result.return_note == "Check exam marks"

    def test_two_step_chain_and_no_double_approval(self):
        """The university can require HOD then registrar; one person cannot do both steps."""
        flow = ApprovalFlow.objects.get(action="results.approve")
        flow.steps.all().delete()
        ApprovalStep.objects.create(flow=flow, order=1, role=Role.objects.get(code="head_of_department"))
        ApprovalStep.objects.create(flow=flow, order=2, role=Role.objects.get(code="registrar"))
        self.assign(self.hod_cs, "registrar")  # the head also holds the registrar role
        submit_result(self.result, self.lecturer_user)
        req = approvals.ApprovalRequest.objects.get()
        assert not approvals.can_act(self.registrar, req)
        approvals.decide(req, self.hod_cs, True)
        req.refresh_from_db()
        assert req.current_step == 1
        assert not approvals.can_act(self.hod_cs, req)
        approvals.decide(req, self.registrar, True)
        self.result.refresh_from_db()
        assert self.result.status == Result.Status.APPROVED

    def test_no_flow_means_no_approval(self):
        """Without a configured flow nothing is approved by default."""
        ApprovalFlow.objects.filter(action="results.approve").delete()
        with pytest.raises(DomainError) as ctx:
            submit_result(self.result, self.lecturer_user)
        assert ctx.value.code == "no_flow"


class RegistrationRuleTests(World):
    """Registration kinds and fee clearance follow the university's settings."""

    def prepare(self):
        """Create a student with an invoice for the current semester."""
        super().prepare()
        self.student = self.make_student()
        self.offering = self.make_offering()
        category = self.student.programme.fee_structures.model.category.field.related_model.objects.get(code="standard")
        FeeStructure.objects.create(programme=self.programme, semester=self.semester, category=category, amount=1000)
        self.invoice = issue_invoice(self.student, self.semester)

    def test_unpaid_blocks_then_partial_payment_clears_at_configured_percent(self):
        """With a 50% rule, paying half is enough."""
        with pytest.raises(DomainError) as ctx:
            register_student(self.student, self.offering)
        assert ctx.value.code == "fees_not_cleared"
        set_setting("fees.clearance_percent", 50)
        record_payment(self.invoice, 500, "cash", "R1", self.finance)
        assert register_student(self.student, self.offering).status == "registered"

    def test_clearance_can_be_switched_off(self):
        """A university may not require clearance at all."""
        set_setting("registration.require_fee_clearance", False)
        assert register_student(self.student, self.offering)

    def test_unknown_kind_rejected_and_kinds_configurable(self):
        """Kinds come from the university's list."""
        set_setting("registration.require_fee_clearance", False)
        with pytest.raises(DomainError):
            register_student(self.student, self.offering, kind="audit")
        set_setting("registration.kinds", ["normal", "audit"])
        assert register_student(self.student, self.offering, kind="audit").kind == "audit"

    def test_university_can_stop_students_registering_themselves(self):
        """With self-registration off, the student is told to see the registry."""
        set_setting("registration.require_fee_clearance", False)
        set_setting("registration.allow_register", False)
        with pytest.raises(DomainError) as ctx:
            register_student(self.student, self.offering)
        assert ctx.value.code == "register_disabled"

    def test_university_can_stop_students_dropping_but_registry_still_can(self):
        """Self-drop off: the student is refused, a registrar in scope can still drop."""
        set_setting("registration.require_fee_clearance", False)
        reg = register_student(self.student, self.offering)
        set_setting("registration.allow_drop", False)
        resp = self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user)
        assert resp.json()["code"] == "drop_disabled"
        assert self.api("post", f"/api/registrations/{reg.id}/drop/", self.registrar).status_code == 200

    def test_drop_is_allowed_by_default_and_student_can_register_again(self):
        """Default rules: drop, then register again."""
        set_setting("registration.require_fee_clearance", False)
        reg = register_student(self.student, self.offering)
        assert self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user).status_code == 200
        assert register_student(self.student, self.offering).status == "registered"

    def test_overpayment_and_duplicate_reference_refused(self):
        """Money rules still hold."""
        with pytest.raises(DomainError):
            record_payment(self.invoice, 2000, "cash", "R2", self.finance)
        record_payment(self.invoice, 100, "cash", "R3", self.finance)
        with pytest.raises(DomainError):
            record_payment(self.invoice, 100, "cash", "R3", self.finance)


class AutomationTests(World):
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
        assert student.student_number.startswith("2026/BSC-CS/")
        assert AutomationLog.objects.filter(ok=False, student=student).exists()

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
        assert Registration.objects.filter(student=student).count() == 0
        record_payment(invoice, 500, "bank", "B1", self.finance)
        assert Registration.objects.filter(student=student, offering=offering).exists()

    def test_disabled_rule_does_not_run(self):
        """A university can switch rules off."""
        from automation.models import AutomationRule

        AutomationRule.objects.update(is_enabled=False)
        student = admit_application(self._application(), self.registrar)
        assert not AutomationLog.objects.filter(student=student).exists()


class StudentSelfServiceTests(World):
    """Students manage personal things themselves, never integrity fields."""

    def prepare(self):
        """Create a student."""
        super().prepare()
        self.student = self.make_student()

    def test_student_edits_phone_not_number(self):
        """Phone changes; protected fields are ignored."""
        resp = self.api("patch", "/api/me/student/", self.student.user, {"phone": "0700", "student_number": "HACK"})
        assert resp.status_code == 200
        self.student.refresh_from_db()
        assert self.student.phone == "0700"
        assert self.student.student_number == "2026/BSC-CS/0001"

    def test_student_confirms_biodata(self):
        """Confirmation timestamp is recorded."""
        assert self.api("post", "/api/me/student/confirm-biodata/", self.student.user).status_code == 200
        self.student.refresh_from_db()
        assert self.student.biodata_confirmed_at is not None

    def test_programme_change_needs_approval(self):
        """A student's request only opens an approval; the registrar's approval applies it."""
        from academics.models import Programme

        other = Programme.objects.create(unit=self.math, name="BSc Maths", code="BSC-MATH")
        resp = self.api("post", "/api/me/student/programme-change/", self.student.user, {"programme": other.pk})
        assert resp.status_code == 202
        self.student.refresh_from_db()
        assert self.student.programme == self.programme
        req = approvals.ApprovalRequest.objects.get()
        assert not approvals.can_act(self.student.user, req)
        approvals.decide(req, self.registrar, True)
        self.student.refresh_from_db()
        assert self.student.programme == other

    def test_student_cannot_see_staff_or_other_students(self):
        """Students have no staff/student-list permissions."""
        assert self.api("get", "/api/students/", self.student.user).status_code == 403


class CoordinationTests(World):
    """A programme coordinator controls who takes which course: by assigning, or by deciding requests."""

    def prepare(self):
        """Create a coordinator for Computing, a student and an offering; fees are not required."""
        super().prepare()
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
        assert resp.json() == {"assigned": 1, "skipped": 0}
        assert self._reg().status == "assigned"
        reg = self._reg()
        assert self.api("post", f"/api/registrations/{reg.id}/accept/", self.student.user).json()["status"] == "registered"

    def test_assigned_mode_student_can_decline_and_cannot_pick_courses(self):
        """Declining ends the offer; students cannot register themselves in this mode."""
        set_setting("registration.mode", "assigned")
        self.api("post", "/api/coordination/assign/", self.coordinator, {"offerings": [self.offering.id], "students": [self.student.id]})
        reg = self._reg()
        assert self.api("post", f"/api/registrations/{reg.id}/decline/", self.student.user).json()["status"] == "declined"
        resp = self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        assert resp.json()["code"] == "assigned_mode"

    def test_assigning_twice_skips_and_acceptance_still_checks_the_rules(self):
        """A repeated assignment is skipped; a full course cannot be accepted."""
        set_setting("registration.mode", "assigned")
        body = {"offerings": [self.offering.id], "programme": self.programme.id}
        self.api("post", "/api/coordination/assign/", self.coordinator, body)
        assert self.api("post", "/api/coordination/assign/", self.coordinator, body).json()["skipped"] == 1
        self.offering.capacity = 0
        self.offering.save()
        reg = self._reg()
        resp = self.api("post", f"/api/registrations/{reg.id}/accept/", self.student.user)
        assert resp.json()["code"] == "course_full"

    def test_request_mode_coordinator_accepts(self):
        """A request waits in the coordinator's queue until accepted."""
        set_setting("registration.mode", "request")
        resp = self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        assert resp.json()["status"] == "requested"
        pending = self.api("get", "/api/registrations/pending/", self.coordinator).json()
        assert len(pending) == 1
        reg = self._reg()
        assert self.api("post", f"/api/registrations/{reg.id}/approve/", self.coordinator).json()["status"] == "registered"

    def test_request_mode_coordinator_rejects_with_reason(self):
        """A rejection records the reason for the student."""
        set_setting("registration.mode", "request")
        self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        reg = self._reg()
        out = self.api("post", f"/api/registrations/{reg.id}/reject/", self.coordinator, {"note": "Not in your study plan"}).json()
        assert (out["status"], out["note"]) == ("rejected", "Not in your study plan")

    def test_drop_needs_the_coordinator_outside_self_mode(self):
        """A drop is only a request until the coordinator accepts it; a rejection keeps the course."""
        reg = register_student(self.student, self.offering)
        set_setting("registration.mode", "request")
        out = self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user, {"reason": "Clash with work"}).json()
        assert out["drop_requested"]
        assert out["status"] == "registered"
        rejected = self.api("post", f"/api/registrations/{reg.id}/reject-drop/", self.coordinator, {"note": "Core course"}).json()
        assert (rejected["status"], rejected["drop_requested"]) == ("registered", False)
        self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user, {})
        assert self.api("post", f"/api/registrations/{reg.id}/approve-drop/", self.coordinator).json()["status"] == "dropped"

    def test_lecturers_list_only_the_courses_they_teach(self):
        """``?mine=1`` keeps only the caller's own courses (used by Marks and Teaching)."""
        other = self.make_offering("CS102", lecturer=False)
        mine = self.api("get", f"/api/offerings/?mine=1&semester={self.semester.id}", self.lecturer_user).json()
        ids = {o["id"] for o in mine.get("results", mine)}
        assert self.offering.id in ids
        assert other.id not in ids
        nothing = self.api("get", "/api/offerings/?mine=1", self.coordinator).json()
        assert nothing.get("results", nothing) == []

    def test_a_finished_term_course_cannot_be_dropped(self):
        """Once the term is over, a student cannot even ask to drop its courses."""
        reg = register_student(self.student, self.offering)
        set_setting("registration.mode", "request")
        self.semester.is_current = False
        self.semester.save(update_fields=["is_current"])
        out = self.api("post", f"/api/registrations/{reg.id}/drop/", self.student.user, {"reason": "Old course"}).json()
        assert out["code"] == "past_term"
        reg.refresh_from_db()
        assert not reg.drop_requested

    def test_only_a_coordinator_in_scope_can_decide(self):
        """A plain lecturer, a student and a coordinator of another unit cannot decide or assign."""
        set_setting("registration.mode", "request")
        self.api("post", f"/api/offerings/{self.offering.id}/register/", self.student.user, {"kind": "normal"})
        reg = self._reg()
        assert self.api("post", f"/api/registrations/{reg.id}/approve/", self.lecturer_user).status_code == 404
        assert self.api("post", f"/api/registrations/{reg.id}/approve/", self.student.user).json()["code"] == "forbidden"
        assert self.api("post", "/api/coordination/assign/", self.lecturer_user, {"offerings": [self.offering.id], "programme": self.programme.id}).json()["code"] == "forbidden"


class ModuleMapTests(World):
    """Rolling intake: progress is tracked by modules completed, and the next term is proposed from it."""

    def prepare(self):
        """Create a coordinator, a student, and four modules where CS102 needs CS101 and CS103 runs only in term 2."""
        super().prepare()
        set_setting("registration.require_fee_clearance", False)
        self.coordinator = self.make_user("coord@uni1.ac.ug", "coordinator", self.cs, "member")
        self.student = self.make_student()
        self.o101 = self.make_offering("CS101")
        self.o102 = self.make_offering("CS102")
        self.o103 = self.make_offering("CS103")
        self.o104 = self.make_offering("CS104")
        self.o102.course.prerequisites.add(self.o101.course)
        self.semester.number = 1
        self.semester.save()

    def _upload(self):
        """Submit the whole module map the way a coordinator does."""
        return self.api("post", "/api/coordination/curriculum/", self.coordinator, {
            "programme": self.programme.id,
            "modules": [
                {"code": "CS101", "stage": 1, "is_core": True},
                {"code": "CS102", "stage": 2, "is_core": True},
                {"code": "CS103", "stage": 2, "is_core": True, "offered_terms": [2]},
                {"code": "CS104", "stage": 3, "is_core": False},
            ],
        })

    def _pass(self, offering, passed=True):
        """Give the student an approved result for an offering."""
        reg = Registration.objects.create(student=self.student, offering=offering, status="registered")
        Result.objects.create(registration=reg, coursework=40, exam=50 if passed else 0, total=90 if passed else 40,
                              letter="A" if passed else "F", points=5 if passed else 0, passed=passed, status="approved")

    def test_coordinator_submits_all_modules_at_once(self):
        """One upload builds the whole module map; unknown codes stop it completely."""
        assert self._upload().json() == {"saved": 4}
        bad = self.api("post", "/api/coordination/curriculum/", self.coordinator,
                       {"programme": self.programme.id, "modules": [{"code": "NOPE9", "stage": 1}]})
        assert bad.json()["code"] == "unknown_courses"

    def test_new_student_is_proposed_only_what_they_can_take_now(self):
        """Day one: CS101 only (CS102 needs it, CS103 does not run this term, CS104 is an elective)."""
        self._upload()
        progress = self.api("get", "/api/me/progress/", self.student.user).json()
        assert [p["code"] for p in progress["proposal"]] == ["CS101"]
        reasons = {m["code"]: m["reason"] for m in progress["modules"]}
        assert "Needs CS101" in reasons["CS102"]
        assert reasons["CS103"] == "Does not run this term"
        assert reasons["CS104"] == "Elective: you choose"

    def test_after_passing_the_next_modules_open_up_and_failures_come_first(self):
        """Passing CS101 opens CS102; a failed module is proposed ahead of new ones."""
        self._upload()
        self._pass(self.o101)
        progress = self.api("get", "/api/me/progress/", self.student.user).json()
        assert [p["code"] for p in progress["proposal"]] == ["CS102"]
        assert progress["summary"]["modules_passed"] == 1
        self._pass(self.o102, passed=False)
        again = self.api("get", "/api/me/progress/", self.student.user).json()
        assert again["modules"][1]["state"] == "failed"
        assert again["proposal"][0]["code"] == "CS102"

    def test_two_students_who_joined_at_different_times_get_different_next_courses(self):
        """Intake date does not matter: each student is proposed from their own record."""
        self._upload()
        other = self.make_student("late@uni1.ac.ug", "2026/BSC-CS/0002")
        self._pass(self.o101)
        resp = self.api("post", "/api/coordination/propose/", self.coordinator, {"programme": self.programme.id})
        assert resp.json()["students"] == 2
        assert Registration.objects.get(student=self.student, offering=self.o102).status == "assigned"
        assert Registration.objects.get(student=other, offering=self.o101).status == "assigned"
        assert not Registration.objects.filter(student=other, offering=self.o102).exists()

    def test_proposal_respects_the_credit_limit(self):
        """A student is never proposed more than the programme's credit limit."""
        self._upload()
        self.programme.max_credits_per_semester = 3
        self.programme.save()
        assert len(self.api("get", "/api/me/progress/", self.student.user).json()["proposal"]) == 1

    def test_coordinator_overview_lists_each_student(self):
        """The coordinator sees every student's position and what is proposed for them."""
        self._upload()
        out = self.api("get", f"/api/coordination/progress/?programme={self.programme.id}", self.coordinator).json()
        assert out["modules"] == 4
        assert out["students"][0]["proposed"] == ["CS101"]

    def test_only_a_coordinator_in_scope_can_submit_modules(self):
        """A lecturer cannot rewrite a programme's module map."""
        resp = self.api("post", "/api/coordination/curriculum/", self.lecturer_user,
                        {"programme": self.programme.id, "modules": [{"code": "CS101", "stage": 1}]})
        assert resp.json()["code"] == "forbidden"


class AdministrationRoleTests(World):
    """The university's administrative leadership exists as ordinary, editable roles."""

    def test_leadership_roles_are_seeded(self):
        """Chancellor, Vice Chancellor, both DVCs and the University Secretary are available."""
        from access.catalog import DEFAULT_ROLES

        for code in ("chancellor", "vice_chancellor", "dvc_academic", "dvc_finance_admin", "university_secretary"):
            assert code in DEFAULT_ROLES
        assert "approvals.act" in DEFAULT_ROLES["vice_chancellor"][1]
        assert "fees.manage" not in DEFAULT_ROLES["chancellor"][1]


class ModuleTests(World):
    """A university adds only the parts it needs; a part that is off answers 'module_disabled'."""

    def _modules(self, keys):
        """Set the enabled modules as the administrator would."""
        return self.api("put", "/api/modules/", self.admin, {"enabled": keys})

    def test_everything_is_on_by_default_and_profile_lists_it(self):
        """A new university has every module; the profile tells the screens what to show."""
        profile = self.api("get", "/api/me/", self.admin).json()
        assert "admissions" in profile["modules"]
        assert len(self.api("get", "/api/modules/", self.admin).json()) == 7

    def test_switching_a_module_off_closes_its_api_and_back_on_restores_it(self):
        """Fees off: its endpoints answer module_disabled; nothing else changes; on again works."""
        self._modules(["admissions", "courses", "results", "learning", "documents", "helpdesk"])
        resp = self.api("get", "/api/invoices/", self.admin)
        assert (resp.status_code, resp.json()["code"]) == (404, "module_disabled")
        assert self.api("get", "/api/students/", self.admin).status_code == 200
        self._modules(["admissions", "fees", "courses", "results", "learning", "documents", "helpdesk"])
        assert self.api("get", "/api/invoices/", self.admin).status_code == 200

    def test_a_module_cannot_be_on_without_what_it_needs(self):
        """Results needs Courses; the administrator is told, not left with a broken system."""
        resp = self._modules(["results"])
        assert resp.status_code == 400
        assert "needs" in resp.json()["detail"]

    def test_only_the_administrator_changes_modules(self):
        """A lecturer can read the list but not change it."""
        assert self.api("put", "/api/modules/", self.lecturer_user, {"enabled": []}).status_code == 403

    def test_public_verification_stays_available_with_documents_off(self):
        """Employers can still check a code that was already issued."""
        self._modules(["admissions", "fees", "courses", "results", "learning", "helpdesk"])
        assert self.client.get("/api/verify/AAAA-BBBB-CCCC/").status_code != 404


class ExternalAdmissionPortalTests(World):
    """A university's own admission portal keeps working and reports to this system with a key."""

    def prepare(self):
        """Create an admissions-portal key and a bank key."""
        super().prepare()
        from fees.services import create_channel

        self.portal_key = create_channel("Our admission portal", "admissions")[1]
        self.bank_key = create_channel("Some bank", "bank")[1]
        self.body = {"external_reference": "PORTAL-77", "first_name": "Ann", "last_name": "Auma", "email": "ann@example.org",
                     "programme": self.programme.code, "status": "submitted"}

    def _post(self, body, key=None):
        """Call the portal endpoint with a channel key."""
        return self.client.post("/api/channel/applications/", body, content_type="application/json",
                                HTTP_AUTHORIZATION=f"Channel {key or self.portal_key}")

    def test_portal_reports_an_applicant_and_repeating_is_safe(self):
        """First call creates (201), a repeat updates the same record (200)."""
        assert self._post(self.body).status_code == 201
        again = self._post(self.body)
        assert again.status_code == 200
        assert Application.objects.filter(external_reference="PORTAL-77").count() == 1
        assert Application.objects.get(external_reference="PORTAL-77").source == "Our admission portal"

    def test_admitted_applicant_becomes_a_traceable_student(self):
        """Admitted in the portal means a student number here, and the portal can ask for it."""
        resp = self._post({**self.body, "status": "admitted", "password": "Welcome#2026"})
        assert resp.json()["status"] == "admitted"
        assert resp.json()["student_number"]
        got = self.client.get("/api/channel/applications/PORTAL-77/", HTTP_AUTHORIZATION=f"Channel {self.portal_key}")
        assert got.json()["student_number"] == resp.json()["student_number"]

    def test_keys_are_not_interchangeable(self):
        """A bank key cannot post applications, and a portal key cannot report payments."""
        assert self._post(self.body, self.bank_key).status_code == 403
        pay = self.client.post("/api/channel/payments/", {"prn": "x", "amount": "1", "reference": "r"},
                               content_type="application/json", HTTP_AUTHORIZATION=f"Channel {self.portal_key}")
        assert pay.status_code == 403

    def test_unknown_programme_is_refused(self):
        """A bad programme code is a clear error, not a half-created record."""
        assert self._post({**self.body, "programme": "NOPE"}).json()["code"] == "bad_programme"


class ConfigurableAdmissionTests(World):
    """Each university sets its own admission rules: number format, provisional admission, conditions and offer letter."""

    CONDITIONS = ["Signed acceptance and registration form", "Certified copies of A-level and O-level certificates", "Payment for one module"]

    def prepare(self):
        """Configure a two-stage admission like a university that admits provisionally."""
        super().prepare()
        set_setting("students.number_format", "{univ}-{year}-{intake}-{programme}-{seq:03d}")
        set_setting("admissions.two_stage", True)
        set_setting("admissions.conditions", self.CONDITIONS)
        set_setting("admissions.payment_options", ["Pay all the fees for the term at once", "Pay a 10% deposit within one week, then instalments"])
        self.application = self.make_application()

    def make_application(self):
        """Create a submitted application for the test programme."""
        return Application.objects.create(
            first_name="Joseph", last_name="Kalibbala", email="joseph@example.org", programme=self.programme, entry_semester=self.semester
        )

    def _admit(self):
        """Admit through the API as the registrar."""
        resp = self.api("post", f"/api/applications/{self.application.id}/admit/", self.registrar, {"password": "Welcome#2026"})
        assert resp.status_code == 201, resp.content
        self.application.refresh_from_db()
        user = self.application.student.user
        user.set_password(PASSWORD)  # the tests sign in with the shared test password
        user.must_change_password = False
        user.save()
        return resp.json()

    def test_student_number_follows_the_universitys_own_format(self):
        """A format with the intake month and the programme gives numbers like UNI-2026-JAN-<programme>-001."""
        student = self._admit()
        assert re.search(rf"^[A-Z0-9]+-{self.semester.year_label[:4]}-[A-Z]{{3}}-{self.programme.code}-001$", student["student_number"])

    def test_unknown_placeholder_in_the_format_is_refused(self):
        """A typo cannot break admissions later."""
        with pytest.raises(DomainError):
            set_setting("students.number_format", "{year}-{nonsense}-{seq}")

    def test_admission_is_provisional_until_conditions_are_met_and_the_offer_accepted(self):
        """Full admission needs every condition ticked and the student's acceptance, in either order."""
        self._admit()
        assert self.application.admission_stage == "provisional"
        for condition in self.CONDITIONS:
            resp = self.api("post", f"/api/applications/{self.application.id}/condition/", self.registrar, {"condition": condition, "met": True})
            assert resp.status_code == 200
        self.application.refresh_from_db()
        assert self.application.admission_stage == "provisional"
        student = self.application.student
        done = self.api("post", "/api/me/offer/", student.user, {}).json()
        assert done["status"]["stage"] == "full"

    def test_unticking_a_condition_keeps_it_provisional(self):
        """Ticking is reversible while provisional."""
        self._admit()
        self.api("post", "/api/me/offer/", self.application.student.user, {})
        for condition in self.CONDITIONS:
            self.api("post", f"/api/applications/{self.application.id}/condition/", self.registrar, {"condition": condition, "met": True})
        self.application.refresh_from_db()
        assert self.application.admission_stage == "full"
        resp = self.api("post", f"/api/applications/{self.application.id}/condition/", self.registrar, {"condition": self.CONDITIONS[0], "met": False})
        assert resp.json()["code"] == "not_provisional"

    def test_unknown_condition_is_refused(self):
        """Only the university's own conditions can be ticked."""
        self._admit()
        resp = self.api("post", f"/api/applications/{self.application.id}/condition/", self.registrar, {"condition": "Bring a goat", "met": True})
        assert resp.json()["code"] == "unknown_condition"

    def test_without_two_stage_admission_is_full_at_once(self):
        """A university that does not use provisional admission is unaffected."""
        set_setting("admissions.two_stage", False)
        self._admit()
        assert self.application.admission_stage == "full"

    def test_offer_letter_uses_the_universitys_own_words(self):
        """The registrar's text is filled in with the applicant's details, conditions and payment options."""
        set_setting("admissions.offer_letter", "Dear {first_name}, you are offered {programme}. {conditions}\n{payment_options}\nSigned {signatory}")
        text = self.api("get", f"/api/applications/{self.application.id}/offer-letter/", self.registrar).json()["text"]
        assert "Dear Joseph" in text
        assert "1. Signed acceptance and registration form" in text
        assert "- Pay all the fees for the term at once" in text
        assert "Signed Academic Registrar" in text

    def test_student_sees_their_letter_and_checklist(self):
        """The student's own view lists each condition and whether it is met."""
        self._admit()
        out = self.api("get", "/api/me/offer/", self.application.student.user).json()
        assert "Joseph" in out["letter"]
        assert [c["met"] for c in out["status"]["conditions"]] == [False, False, False]


class PaymentPlanTests(World):
    """A university can let students pay a term's fees in instalments, as NIU does (a deposit, then equal parts)."""

    def prepare(self):
        """Create a student with a 1,000,000 invoice and switch instalments on."""
        super().prepare()
        self.student = self.make_student()
        category = self.student.programme.fee_structures.model.category.field.related_model.objects.get(code="standard")
        FeeStructure.objects.create(programme=self.programme, semester=self.semester, category=category, amount=1000000)
        self.invoice = issue_invoice(self.student, self.semester)
        set_setting("fees.payment_plans", ["instalments | 10% deposit then 3 parts | 10 | 3 | 30", "two_part | Half now, half later | 50 | 1 | 60"])

    def _choose(self, plan):
        """Choose a plan through the API as the student."""
        return self.api("post", f"/api/me/invoices/{self.invoice.id}/plan/", self.student.user, {"plan": plan})

    def test_full_payment_is_the_default_with_one_part(self):
        """Without a choice the whole amount is one part."""
        from fees.services import payment_schedule

        parts = payment_schedule(self.invoice)
        assert len(parts) == 1
        assert parts[0]["amount"] == "1000000.00"

    def test_instalments_split_a_deposit_and_equal_parts_that_add_up(self):
        """10% deposit, then three parts; the parts always add up to the invoice."""
        resp = self._choose("instalments")
        assert resp.status_code == 200, resp.content
        parts = resp.json()["schedule"]
        assert [p["label"] for p in parts] == ["Deposit", "Instalment 1 of 3", "Instalment 2 of 3", "Instalment 3 of 3"]
        assert parts[0]["amount"] == "100000"
        assert sum(Decimal(p["amount"]) for p in parts) == Decimal("1000000")

    def test_payments_cover_the_parts_in_order(self):
        """Paying the deposit marks only the deposit as done."""
        self._choose("instalments")
        record_payment(self.invoice, 100000, "cash", "DEP-1")
        parts = self._choose_parts()
        assert parts[0]["done"]
        assert not parts[1]["done"]

    def _choose_parts(self):
        """Read the schedule back through the student's invoice list."""
        data = self.api("get", "/api/me/invoices/", self.student.user).json()
        rows = data["results"] if isinstance(data, dict) else data
        return rows[0]["schedule"]

    def test_plan_cannot_change_after_a_payment(self):
        """Once money is in, the plan is fixed."""
        record_payment(self.invoice, 1000, "cash", "X-1")
        resp = self._choose("instalments")
        assert resp.status_code == 400
        assert resp.json()["code"] == "plan_locked"

    def test_a_university_can_define_its_own_plan(self):
        """A 50/50 plan gives a deposit and one part of equal size."""
        parts = self._choose("two_part").json()["schedule"]
        assert [p["amount"] for p in parts] == ["500000", "500000"]

    def test_a_plan_the_university_does_not_offer_is_refused(self):
        """With no plans configured only full payment is possible."""
        set_setting("fees.payment_plans", [])
        resp = self._choose("instalments")
        assert resp.status_code == 400
        assert resp.json()["code"] == "bad_plan"

    def test_a_badly_written_plan_is_refused_when_saved(self):
        """A typo in the plan line cannot break fees later."""
        with pytest.raises(DomainError):
            set_setting("fees.payment_plans", ["instalments | label | ten | 3 | 30"])

    def test_a_student_cannot_change_another_students_plan(self):
        """Another student's invoice is not found."""
        other = self.make_student("other@uni1.ac.ug", "2026/BSC-CS/0002")
        resp = self.api("post", f"/api/me/invoices/{self.invoice.id}/plan/", other.user, {"plan": "instalments"})
        assert resp.status_code == 404


class TeachingPlanTests(World):
    """Coordinators and heads of department choose each course's lecturer and design the timetable; students see both."""

    def prepare(self):
        """Create a coordinator in Computing, a course on offer and a registered student."""
        super().prepare()
        self.offering = self.make_offering("CS201", lecturer=False)
        self.coordinator = self.make_user("coord@uni1.ac.ug", "coordinator", self.cs, "member")
        self.other_lecturer_user = self.make_user("lect2@uni1.ac.ug", "lecturer", self.cs, "member")
        self.other_lecturer = Staff.objects.create(user=self.other_lecturer_user, staff_number="S002", unit=self.cs)
        self.student = self.make_student()
        Registration.objects.create(student=self.student, offering=self.offering)

    def _lecturer(self, user, staff_id, offering=None):
        """Choose a lecturer through the API as ``user``."""
        return self.api("put", f"/api/planning/offerings/{(offering or self.offering).id}/lecturer/", user, {"staff": staff_id})

    def _slot(self, user, offering=None, **extra):
        """Add a timetable slot through the API as ``user``."""
        body = {"weekday": 0, "start_time": "09:00", "end_time": "11:00", "venue": "Lab 1", **extra}
        return self.api("post", f"/api/planning/offerings/{(offering or self.offering).id}/slots/", user, body)

    def test_coordinator_and_head_choose_the_lecturer_and_students_see_the_name(self):
        """Both roles can do it; the lecturer is notified; the student's course list carries the name."""
        assert self._lecturer(self.coordinator, self.other_lecturer.id).status_code == 200
        assert self._lecturer(self.hod_cs, self.lecturer.id).status_code == 200
        self.offering.refresh_from_db()
        assert self.offering.lecturer_id == self.lecturer.id
        rows = self.api("get", f"/api/offerings/?semester={self.semester.id}", self.student.user).json()
        rows = rows["results"] if isinstance(rows, dict) else rows
        assert next(r for r in rows if r["id"] == self.offering.id)["lecturer_name"]

    def test_a_head_of_another_department_cannot_plan_this_course(self):
        """Scope: Mathematics' head cannot choose lecturers for a Computing course."""
        assert self._lecturer(self.hod_math, self.lecturer.id).status_code == 403
        assert self._slot(self.hod_math).status_code == 403

    def test_students_and_lecturers_cannot_plan(self):
        """Only holders of the planning permission can."""
        assert self._lecturer(self.student.user, self.lecturer.id).status_code == 403
        assert self._slot(self.lecturer_user).status_code == 403

    def test_timetable_slots_refuse_clashes_and_show_on_the_students_timetable(self):
        """The venue clash is refused; the student sees the slot with course, venue and lecturer."""
        self._lecturer(self.coordinator, self.other_lecturer.id)
        assert self._slot(self.coordinator).status_code == 201
        second = self.make_offering("CS202", lecturer=False)
        clash = self._slot(self.coordinator, offering=second)
        assert clash.status_code == 400
        assert clash.json()["code"] == "venue_clash"
        rows = self.api("get", "/api/me/timetable/", self.student.user).json()
        assert rows == [{
            "weekday": 0, "start_time": "09:00", "end_time": "11:00", "venue": "Lab 1", "course_code": "CS201",
            "course_title": "Course CS201", "lecturer_name": self.other_lecturer_user.full_name, "semester": self.semester.id,
        }]

    def test_a_lecturer_cannot_be_double_booked_by_choosing_them(self):
        """Choosing a lecturer who already teaches at that time is refused."""
        other = self.make_offering("CS203", lecturer=False)
        self._lecturer(self.coordinator, self.other_lecturer.id, other)
        self._slot(self.coordinator, offering=other, venue="Room A")
        self._slot(self.coordinator, venue="Room B")
        resp = self._lecturer(self.coordinator, self.other_lecturer.id)
        assert resp.status_code == 400
        assert resp.json()["code"] == "lecturer_clash"

    def test_planning_overview_lists_only_the_users_area_and_removing_a_slot_works(self):
        """The overview is scoped; a slot can be removed."""
        slot = self._slot(self.coordinator).json()
        view = self.api("get", "/api/planning/", self.coordinator).json()
        assert [o["course_code"] for o in view["offerings"]] == ["CS201"]
        assert self.api("get", "/api/planning/", self.hod_math).json()["offerings"] == []
        assert self.api("delete", f"/api/planning/slots/{slot['id']}/", self.coordinator).status_code == 204
