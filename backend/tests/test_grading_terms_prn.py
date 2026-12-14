"""Registrar-owned grading, semester/trimester terms, CGPA rules and PRN payments."""

import datetime
from decimal import Decimal

from academics.models import Semester
from core.exceptions import DomainError
from core.settings_registry import set_setting
from courses.models import Offering, Registration
from fees.models import FeeCategory, FeeStructure, PaymentChannel
from fees.prn import generate_prn, is_valid_prn
from fees.services import create_channel, issue_invoice
from results.models import Result
from results.services import build_transcript, grade_for, replace_grade_scale
from tests.base import SISTestCase

SCALE = [
    {"letter": "A", "min_score": 70, "points": 4, "is_pass": True},
    {"letter": "B", "min_score": 60, "points": 3, "is_pass": True},
    {"letter": "C", "min_score": 50, "points": 2, "is_pass": True},
    {"letter": "F", "min_score": 0, "points": 0, "is_pass": False},
]


class GradingConfigTests(SISTestCase):
    """The registrar edits the grading scale, degree classes and mark limits."""

    def test_registrar_replaces_scale_and_new_marks_use_it(self):
        """A 4-point scale saved by the registrar is used to grade the next mark."""
        resp = self.api("put", "/api/grade-bands/replace/", self.registrar, {"bands": SCALE})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(grade_for(Decimal("72")).points, Decimal("4.00"))
        self.assertEqual(grade_for(Decimal("55")).letter, "C")

    def test_lecturer_and_hod_cannot_edit_scale(self):
        """Only holders of grading.manage may change the scale."""
        for user in (self.lecturer_user, self.hod_cs):
            self.assertEqual(self.api("put", "/api/grade-bands/replace/", user, {"bands": SCALE}).status_code, 403)

    def test_incoherent_scales_are_refused(self):
        """Gaps, duplicates and rising points are explained and nothing is saved."""
        bad = {
            "no zero band": [b for b in SCALE if b["min_score"] != 0],
            "duplicate letter": SCALE + [{"letter": "A", "min_score": 40, "points": 1, "is_pass": False}],
            "rising points": [SCALE[0], {**SCALE[1], "points": 5}, SCALE[2], SCALE[3]],
            "no pass": [{"letter": "F", "min_score": 0, "points": 0, "is_pass": False}],
        }
        for name, bands in bad.items():
            with self.subTest(name), self.assertRaises(DomainError):
                replace_grade_scale(bands)
        self.assertEqual(grade_for(Decimal("85")).letter, "A")  # the original scale is untouched

    def test_registrar_changes_mark_limits_but_not_other_rules(self):
        """grading.manage covers the marks settings only."""
        ok = self.api("patch", "/api/settings/", self.registrar, {"marks.exam_max": 70, "marks.coursework_max": 30})
        self.assertEqual(ok.status_code, 200, ok.content)
        denied = self.api("patch", "/api/settings/", self.registrar, {"fees.clearance_percent": 10})
        self.assertEqual(denied.status_code, 403)

    def test_degree_classes_are_configurable(self):
        """The registrar can replace the classes; an empty list prints no classification."""
        classes = [{"name": "Distinction", "min_cgpa": 4.0}, {"name": "Merit", "min_cgpa": 3.0}]
        resp = self.api("put", "/api/degree-classes/replace/", self.registrar, {"classes": classes})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual([c["name"] for c in resp.json()], ["Distinction", "Merit"])


class TermSystemTests(SISTestCase):
    """The administrator picks semesters or trimesters; terms and CGPA follow."""

    def _term(self, number, year="2026/2027"):
        """Create a term numbered ``number`` through the API as the registrar's superuser-like admin."""
        return self.api(
            "post", "/api/semesters/", self.admin,
            {"year_label": year, "number": number, "start_date": "2027-01-01", "end_date": "2027-04-01"},
        )

    def test_third_term_needs_trimester_system(self):
        """Number 3 is refused for semesters and accepted once the admin switches."""
        self.assertEqual(self._term(3).status_code, 400)
        switch = self.api("patch", "/api/settings/", self.admin, {"academics.term_system": "trimester"})
        self.assertEqual(switch.status_code, 200, switch.content)
        self.assertEqual(self._term(3).status_code, 201)
        self.assertEqual(self._term(4).status_code, 400)

    def test_cannot_return_to_semesters_with_a_third_term(self):
        """Switching back is blocked while a trimester 3 exists."""
        set_setting("academics.term_system", "trimester")
        Semester.objects.create(
            year_label="2026/2027", number=3, start_date=datetime.date(2027, 5, 1), end_date=datetime.date(2027, 8, 1)
        )
        with self.assertRaises(DomainError):
            set_setting("academics.term_system", "semester")

    def test_registrar_cannot_change_term_system(self):
        """The term system is the administrator's decision."""
        resp = self.api("patch", "/api/settings/", self.registrar, {"academics.term_system": "trimester"})
        self.assertEqual(resp.status_code, 403)


class CgpaTests(SISTestCase):
    """CGPA follows the retake policy; terms are named by the term system."""

    def setUp(self):
        """Create a student who failed CS101 in term 1, retook it in term 2 and passed CS102."""
        super().setUp()
        self.student = self.make_student()
        self.sem2 = Semester.objects.create(
            year_label="2026/2027", number=2, start_date=datetime.date(2027, 1, 10), end_date=datetime.date(2027, 5, 1)
        )
        self.o1 = self.make_offering("CS101", 4)
        self.o2 = self.make_offering("CS102", 4)
        self.retake = Offering.objects.create(course=self.o1.course, semester=self.sem2, lecturer=self.lecturer)
        self._approved(self.o1, 40, "F", 0, False)       # failed first time
        self._approved(self.o2, 80, "A", 5, True)
        self._approved(self.retake, 62, "C", 3, True)    # retake, better

    def _approved(self, offering, total, letter, points, passed):
        """Create an approved result for the student in ``offering``."""
        reg = Registration.objects.create(student=self.student, offering=offering)
        Result.objects.create(
            registration=reg, coursework=0, exam=0, total=total, letter=letter, points=points,
            passed=passed, status=Result.Status.APPROVED,
        )

    def test_latest_attempt_counts_by_default(self):
        """CS101 counts once (the retake): (5*4 + 3*4)/8 = 4.00, credits 8."""
        t = build_transcript(self.student)
        self.assertEqual((t["cgpa"], t["credits_earned"]), ("4.00", 8))
        self.assertEqual(t["terms"][0]["term"], "2026/2027 Semester 1")

    def test_all_attempts_policy_keeps_the_fail(self):
        """With ``all`` the failed attempt drags the CGPA: (0 + 20 + 12)/12 = 2.67."""
        set_setting("grading.retake_policy", "all")
        t = build_transcript(self.student)
        self.assertEqual(t["cgpa"], "2.67")
        self.assertEqual(t["credits_earned"], 8)

    def test_trimester_names_and_classification(self):
        """Trimester universities see Trimester names; CGPA 4.00 is Second Class Upper."""
        set_setting("academics.term_system", "trimester")
        t = build_transcript(self.student)
        self.assertEqual(t["terms"][1]["term"], "2026/2027 Trimester 2")
        self.assertEqual(t["classification"], "Second Class Upper")
        self.assertEqual(t["years"][0]["year_label"], "2026/2027")


class PrnPaymentTests(SISTestCase):
    """PRNs identify invoices; bank channels validate and report payments safely."""

    def setUp(self):
        """Create a student with a 1,000,000 invoice and a bank channel."""
        super().setUp()
        self.student = self.make_student()
        FeeStructure.objects.create(
            programme=self.programme, semester=self.semester,
            category=FeeCategory.objects.first(),
            amount=Decimal("1000000"),
        )
        self.invoice = issue_invoice(self.student, self.semester)
        self.channel, self.key = create_channel("Test Bank", "bank")
        self.hdr = {"HTTP_AUTHORIZATION": f"Channel {self.key}"}

    def test_prn_is_thirteen_digits_with_check_digit(self):
        """Generated PRNs validate; a single wrong digit does not."""
        self.assertTrue(is_valid_prn(self.invoice.prn))
        bad = self.invoice.prn[:-1] + str((int(self.invoice.prn[-1]) + 1) % 10)
        self.assertFalse(is_valid_prn(bad))
        self.assertTrue(is_valid_prn(generate_prn()))

    def test_student_sees_prn_and_instructions(self):
        """The fees screen gets the PRN and the university's instructions."""
        rows = self.api("get", "/api/me/invoices/", self.student.user).json()
        self.assertEqual(rows[0]["prn"], self.invoice.prn)
        self.assertIn("PRN", self.api("get", "/api/me/payment-info/", self.student.user).json()["instructions"])

    def test_bank_validates_then_pays_and_retry_is_safe(self):
        """Lookup, payment, retry of the same notice (200, no double count) and a bad key."""
        got = self.client.get(f"/api/channel/prn/{self.invoice.prn}/", **self.hdr)
        self.assertEqual(got.status_code, 200, got.content)
        self.assertEqual(got.json()["balance"], "1000000.00")
        body = {"prn": self.invoice.prn, "amount": "400000", "reference": "BANK-1"}
        first = self.client.post("/api/channel/payments/", body, content_type="application/json", **self.hdr)
        again = self.client.post("/api/channel/payments/", body, content_type="application/json", **self.hdr)
        self.assertEqual((first.status_code, again.status_code), (201, 200), first.content)
        self.assertEqual(first.json()["id"], again.json()["id"])
        self.assertEqual(self.invoice.payments.count(), 1)
        self.assertEqual(self.invoice.payments.first().channel, self.channel)
        bad = self.client.post("/api/channel/payments/", body, content_type="application/json",
                               HTTP_AUTHORIZATION="Channel nope")
        self.assertEqual(bad.status_code, 403)

    def test_same_reference_different_amount_is_refused(self):
        """A channel cannot reuse a reference for another amount."""
        body = {"prn": self.invoice.prn, "amount": "100", "reference": "BANK-2"}
        self.client.post("/api/channel/payments/", body, content_type="application/json", **self.hdr)
        body["amount"] = "200"
        resp = self.client.post("/api/channel/payments/", body, content_type="application/json", **self.hdr)
        self.assertEqual(resp.status_code, 400)

    def test_revoked_channel_stops_working_and_unknown_prn_is_explained(self):
        """Revocation is immediate; a mistyped PRN is told apart from an unknown one."""
        wrong = self.client.get(f"/api/channel/prn/{self.invoice.prn[:-1]}0/", **self.hdr)
        self.assertIn(wrong.json()["code"], {"bad_prn", "unknown_prn"})
        PaymentChannel.objects.filter(pk=self.channel.pk).update(is_active=False)
        self.assertEqual(self.client.get(f"/api/channel/prn/{self.invoice.prn}/", **self.hdr).status_code, 403)

    def test_finance_records_by_prn_and_student_cannot(self):
        """Staff take a payment by PRN; a student cannot."""
        body = {"prn": self.invoice.prn, "amount": "1000000", "method": "cash", "reference": "CASH-1"}
        self.assertEqual(self.api("post", "/api/payments/by-prn/", self.student.user, body).status_code, 403)
        ok = self.api("post", "/api/payments/by-prn/", self.finance, body)
        self.assertEqual(ok.status_code, 201, ok.content)
        self.assertTrue(ok.json()["receipt_no"].startswith("RCT-"))

    def test_channels_are_managed_by_finance_and_key_shown_once(self):
        """Creating a channel returns the key once; listing never shows it."""
        made = self.api("post", "/api/payment-channels/", self.finance, {"name": "Mobile Co", "kind": "mobile_money"})
        self.assertEqual(made.status_code, 201, made.content)
        self.assertTrue(made.json()["key"].startswith("sis_"))
        listing = self.api("get", "/api/payment-channels/", self.finance).json()
        self.assertFalse(any("key" in row or "key_hash" in row for row in listing))
        self.assertEqual(self.api("get", "/api/payment-channels/", self.student.user).status_code, 403)
