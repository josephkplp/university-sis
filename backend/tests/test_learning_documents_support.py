"""Course resources and assignments, certificate requests with clearance and verification, and the help desk."""

import datetime

from django.utils import timezone

from access.models import Role
from approvals.models import ApprovalRequest
from approvals.services import decide
from core.settings_registry import set_setting
from courses.models import Registration
from credentials.models import ClearanceItem, DocumentRequest, IssuedDocument
from fees.models import FeeCategory, FeeStructure
from fees.services import issue_invoice
from results.models import Result
from tests.base import SISTestCase


class LearningTests(SISTestCase):
    """Lecturers share material and set work; registered students see and submit it."""

    def setUp(self):
        """Create a registered student, an unregistered one and an offering."""
        super().setUp()
        self.offering = self.make_offering()
        self.student = self.make_student()
        self.outsider = self.make_student("out@uni1.ac.ug", "2026/BSC-CS/0002")
        Registration.objects.create(student=self.student, offering=self.offering)

    def _assignment(self, **extra):
        """Create an assignment through the API as the lecturer."""
        body = {"offering": self.offering.pk, "title": "Essay 1", "max_score": "10", **extra}
        return self.api("post", "/api/assignments/", self.lecturer_user, body)

    def test_only_the_lecturer_posts_resources_and_only_the_class_sees_them(self):
        """Students cannot post; unregistered students see nothing."""
        body = {"offering": self.offering.pk, "title": "Week 1 notes", "kind": "notes", "url": "https://example.org/n.pdf"}
        self.assertEqual(self.api("post", "/api/resources/", self.student.user, body).status_code, 403)
        self.assertEqual(self.api("post", "/api/resources/", self.lecturer_user, body).status_code, 201)
        seen = self.api("get", "/api/resources/", self.student.user).json()["results"]
        hidden = self.api("get", "/api/resources/", self.outsider.user).json()["results"]
        self.assertEqual((len(seen), len(hidden)), (1, 0))

    def test_submit_mark_and_lock(self):
        """Hand in, get marked (and notified), then the work is locked."""
        a = self._assignment(due_at=(timezone.now() + datetime.timedelta(days=2)).isoformat()).json()
        sent = self.api("post", f"/api/assignments/{a['id']}/submit/", self.student.user, {"text": "My answer"})
        self.assertEqual(sent.status_code, 201, sent.content)
        self.assertFalse(sent.json()["is_late"])
        marked = self.api("post", f"/api/submissions/{sent.json()['id']}/mark/", self.lecturer_user, {"score": "8.5", "feedback": "Good"})
        self.assertEqual(marked.status_code, 200, marked.content)
        again = self.api("post", f"/api/assignments/{a['id']}/submit/", self.student.user, {"text": "changed"})
        self.assertEqual(again.json()["code"], "locked")
        work = self.api("get", "/api/me/work/", self.student.user).json()
        self.assertEqual(work[0]["assignments"][0]["my_submission"]["score"], "8.50")

    def test_score_above_maximum_and_outsider_submission_refused(self):
        """Scores are capped by the assignment; unregistered students cannot hand in."""
        a = self._assignment().json()
        sub = self.api("post", f"/api/assignments/{a['id']}/submit/", self.student.user, {"url": "https://example.org/x"}).json()
        over = self.api("post", f"/api/submissions/{sub['id']}/mark/", self.lecturer_user, {"score": "11"})
        self.assertEqual(over.json()["code"], "bad_score")
        self.assertEqual(self.api("post", f"/api/assignments/{a['id']}/submit/", self.outsider.user, {"text": "x"}).status_code, 404)

    def test_late_work_is_flagged(self):
        """Work handed in after the deadline is accepted but marked late."""
        a = self._assignment(due_at=(timezone.now() - datetime.timedelta(days=1)).isoformat()).json()
        sent = self.api("post", f"/api/assignments/{a['id']}/submit/", self.student.user, {"text": "late"})
        self.assertTrue(sent.json()["is_late"])


class DocumentTests(SISTestCase):
    """Certificates need eligibility and clearance; every step is visible; documents are verifiable."""

    def setUp(self):
        """Create a student with one approved passed result and a paid invoice."""
        super().setUp()
        self.student = self.make_student()
        offering = self.make_offering("CS101", 4)
        reg = Registration.objects.create(student=self.student, offering=offering)
        Result.objects.create(
            registration=reg, coursework=40, exam=50, total=90, letter="A", points=5, passed=True, status="approved"
        )
        FeeStructure.objects.create(
            programme=self.programme, semester=self.semester, category=FeeCategory.objects.first(), amount=1000
        )
        self.invoice = issue_invoice(self.student, self.semester)

    def _ask(self, kind="certificate", delivery="download", **extra):
        """Request a document as the student."""
        return self.api("post", "/api/me/document-requests/", self.student.user, {"kind": kind, "delivery": delivery, **extra})

    def _pay(self):
        """Pay the invoice in full through finance."""
        ref = self.api("post", f"/api/me/invoices/{self.invoice.pk}/prn/", self.student.user, {}).json()
        body = {"prn": ref["prn"], "amount": "1000", "method": "cash", "reference": "R1"}
        self.assertEqual(self.api("post", "/api/payments/by-prn/", self.finance, body).status_code, 201)

    def _clear_all_manual(self):
        """Let the registrar clear the manual items for the student."""
        for item in ClearanceItem.objects.filter(rule="manual"):
            resp = self.api("post", "/api/clearance/set/", self.registrar, {"student": self.student.pk, "item": item.code, "cleared": True})
            self.assertEqual(resp.status_code, 200, resp.content)

    def test_certificate_blocked_until_eligible_and_cleared_with_reasons(self):
        """The message names what is missing: credits first, then clearance (fees, department, library)."""
        set_setting("graduation.required_credits", 8)
        self.assertEqual(self._ask().json()["code"], "not_eligible")
        set_setting("graduation.required_credits", 4)
        blocked = self._ask().json()
        self.assertEqual(blocked["code"], "not_cleared")
        for name in ("Tuition", "Department", "Library"):
            self.assertIn(name, blocked["detail"])
        self._pay()
        self._clear_all_manual()
        self.assertEqual(self._ask().status_code, 201)

    def test_full_digital_flow_issue_and_public_verification(self):
        """Request, registrar approves, document is ready with a code anyone can verify."""
        self._pay()
        self._clear_all_manual()
        made = self._ask().json()
        approval = ApprovalRequest.objects.get(action="documents.issue")
        decide(approval, self.registrar, True)
        row = self.api("get", "/api/me/document-requests/", self.student.user).json()[0]
        self.assertEqual(row["status"], "ready")
        self.assertEqual([e["status"] for e in row["events"]], ["submitted", "ready"])
        code = self.api("get", "/api/me/documents/", self.student.user).json()[0]["printed_code"]
        public = self.client.get(f"/api/verify/{code.lower()}/")
        self.assertEqual(public.status_code, 200, public.content)
        body = public.json()
        self.assertTrue(body["valid"])
        self.assertEqual(body["classification"], "First Class")
        self.assertNotIn("student_number", body)
        self.assertEqual(made["status"], "submitted")

    def test_revoked_document_fails_verification_with_reason(self):
        """A document issued in error shows as invalid, with the reason."""
        self._pay()
        self._clear_all_manual()
        self._ask(kind="letter")
        decide(ApprovalRequest.objects.get(action="documents.issue"), self.registrar, True)
        doc = IssuedDocument.objects.get()
        self.assertEqual(self.api("post", f"/api/documents/{doc.pk}/revoke/", self.registrar, {"reason": ""}).status_code, 400)
        self.api("post", f"/api/documents/{doc.pk}/revoke/", self.registrar, {"reason": "Issued in error"})
        body = self.client.get(f"/api/verify/{doc.code}/").json()
        self.assertEqual((body["valid"], body["revoked_reason"]), (False, "Issued in error"))
        self.assertEqual(self.client.get("/api/verify/NOSUCHCODE12/").json()["code"], "unknown_code")

    def test_courier_flow_needs_address_and_tracking(self):
        """Courier requests need an address; dispatch needs a tracking reference; the student sees both."""
        self.assertEqual(self._ask("transcript", "courier").json()["code"], "address_required")
        sent = self._ask("transcript", "courier", address="12 Example Street, Lagos").json()
        decide(ApprovalRequest.objects.get(action="documents.issue"), self.registrar, True)
        url = f"/api/document-requests/{sent['id']}/advance/"
        self.assertEqual(self.api("post", url, self.registrar, {"status": "dispatched"}).json()["code"], "tracking_required")
        ok = self.api("post", url, self.registrar, {"status": "dispatched", "tracking_ref": "DHL123"})
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertEqual(self.api("post", url, self.registrar, {"status": "completed"}).json()["status"], "completed")
        self.assertEqual(self.api("post", url, self.registrar, {"status": "ready"}).json()["code"], "bad_transition")
        mine = self.api("get", "/api/me/document-requests/", self.student.user).json()[0]
        self.assertEqual(mine["tracking_ref"], "DHL123")

    def test_delivery_options_are_configurable_and_one_open_request_per_kind(self):
        """A university can switch courier off; duplicates are refused."""
        set_setting("documents.delivery_options", ["download", "collect"])
        self.assertEqual(self._ask("transcript", "courier", address="x").json()["code"], "bad_delivery")
        self.assertEqual(self._ask("transcript", "collect").status_code, 201)
        self.assertEqual(self._ask("transcript", "collect").json()["code"], "already_requested")

    def test_clearance_office_roles_and_automatic_fees_item(self):
        """Only the item's office role may clear it; the fees item cannot be ticked by hand."""
        library = ClearanceItem.objects.get(code="library")
        library.office_role = Role.objects.get(code="finance")
        library.save()
        body = {"student": self.student.pk, "item": "library", "cleared": True}
        self.assertEqual(self.api("post", "/api/clearance/set/", self.registrar, body).status_code, 403)
        self.assertEqual(self.api("post", "/api/clearance/set/", self.finance, body).status_code, 200)
        auto = self.api("post", "/api/clearance/set/", self.registrar, {**body, "item": "fees"})
        self.assertEqual(auto.json()["code"], "automatic_item")
        mine = self.api("get", "/api/me/clearance/", self.student.user).json()
        self.assertFalse(mine["clearance"]["all_cleared"])
        self.assertEqual([r["cleared"] for r in mine["clearance"]["items"]], [False, False, True])

    def test_decided_document_requests_show_in_registry_list_only_for_staff(self):
        """The registry sees the queue; a student cannot."""
        self._ask("transcript", "collect")
        self.assertEqual(self.api("get", "/api/document-requests/", self.registrar).json()["count"], 1)
        self.assertEqual(self.api("get", "/api/document-requests/", self.student.user).status_code, 403)
        self.assertEqual(DocumentRequest.objects.count(), 1)


class SupportTests(SISTestCase):
    """Tickets get an owner, a deadline and an overdue flag."""

    def setUp(self):
        """Create a student."""
        super().setUp()
        self.student = self.make_student()

    def _open(self):
        """Open a ticket as the student and return its JSON."""
        resp = self.api("post", "/api/me/tickets/", self.student.user,
                        {"category": "documents", "subject": "Certificate delay", "body": "When will it be ready?"})
        self.assertEqual(resp.status_code, 201, resp.content)
        return resp.json()

    def test_reply_closes_the_loop_and_notifies(self):
        """The office replies, the student is notified, and a student reply re-opens it."""
        ticket = self._open()
        reply = self.api("post", f"/api/tickets/{ticket['id']}/reply/", self.registrar, {"body": "Ready on Friday."})
        self.assertEqual(reply.json()["status"], "answered")
        notes = self.api("get", "/api/me/notifications/", self.student.user).json()
        self.assertTrue(any("Reply to your ticket" in n["title"] for n in notes))
        back = self.api("post", f"/api/me/tickets/{ticket['id']}/reply/", self.student.user, {"body": "Thanks, but which time?"})
        self.assertEqual(back.json()["status"], "open")

    def test_overdue_flag_follows_the_university_deadline(self):
        """A ticket with no reply past the configured hours is overdue and listed first by the filter."""
        ticket = self._open()
        self.assertFalse(ticket["overdue"])
        set_setting("support.response_hours", 1)
        from support.models import Ticket

        Ticket.objects.filter(pk=ticket["id"]).update(created_at=timezone.now() - datetime.timedelta(hours=2))
        overdue = self.api("get", "/api/tickets/?overdue=1", self.registrar).json()
        self.assertEqual(len(overdue["results"] if isinstance(overdue, dict) else overdue), 1)

    def test_students_cannot_read_the_office_queue_or_each_others_tickets(self):
        """The queue needs tickets.handle; replies to someone else's ticket are refused."""
        ticket = self._open()
        other = self.make_student("o@uni1.ac.ug", "2026/BSC-CS/0003")
        self.assertEqual(self.api("get", "/api/tickets/", other.user).status_code, 403)
        self.assertEqual(self.api("post", f"/api/me/tickets/{ticket['id']}/reply/", other.user, {"body": "x"}).status_code, 404)


class ResultsStatementTests(SISTestCase):
    """Continuing students get a verifiable statement of approved results at once, with no approval."""

    def setUp(self):
        """Create a student with one approved result, and one with none."""
        super().setUp()
        self.student = self.make_student()
        offering = self.make_offering("CS101", 4)
        reg = Registration.objects.create(student=self.student, offering=offering)
        Result.objects.create(
            registration=reg, coursework=40, exam=50, total=90, letter="A", points=5, passed=True, status="approved"
        )
        self.newcomer = self.make_student("new@uni1.ac.ug", "2026/BSC-CS/0009")

    def _get(self, student=None):
        """Ask for a statement as a student."""
        return self.api("post", "/api/me/results-statement/", (student or self.student).user, {})

    def test_issued_at_once_without_approval_or_clearance(self):
        """No request, approval or clearance is needed; the statement is verifiable at once."""
        resp = self._get()
        self.assertEqual(resp.status_code, 201)
        doc = resp.json()
        self.assertEqual(doc["kind"], "results")
        self.assertTrue(doc["snapshot"]["interim"])
        self.assertEqual(len(doc["snapshot"]["transcript"]["terms"]), 1)
        from credentials.services import verify

        facts = verify(doc["code"])
        self.assertTrue(facts["valid"])
        self.assertEqual(facts["kind"], "Statement of results")
        self.assertTrue(facts["interim"])
        self.assertIsNotNone(facts["cgpa"])

    def test_same_day_repeat_returns_the_same_document(self):
        """Asking again with nothing changed does not create a second code."""
        first = self._get().json()["code"]
        self.assertEqual(self._get().json()["code"], first)
        self.assertEqual(IssuedDocument.objects.filter(kind="results").count(), 1)

    def test_nothing_approved_means_no_statement(self):
        """A student with no approved results is told so."""
        resp = self._get(self.newcomer)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["code"], "no_results")

    def test_university_can_switch_it_off(self):
        """The setting turns instant statements off for the whole university."""
        set_setting("documents.results_statement", False)
        self.assertEqual(self._get().json()["code"], "disabled")

    def test_revoked_statement_is_shown_as_withdrawn(self):
        """Revoking changes what the public check says."""
        from credentials.services import revoke_document, verify

        doc = IssuedDocument.objects.get(code=self._get().json()["code"])
        revoke_document(doc, "Issued in error", self.registrar)
        self.assertFalse(verify(doc.code)["valid"])

    def test_requesting_it_through_the_request_form_is_refused(self):
        """It is self-service, so the approval-request route refuses it with a clear message."""
        resp = self.api("post", "/api/me/document-requests/", self.student.user, {"kind": "results", "delivery": "download"})
        self.assertEqual(resp.json()["code"], "self_service")

    def test_staff_cannot_use_the_student_route(self):
        """Only students have this route."""
        self.assertEqual(self.api("post", "/api/me/results-statement/", self.registrar, {}).status_code, 403)
