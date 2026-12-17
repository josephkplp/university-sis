"""Tests for the two ways to run the system: routing, on-premise install, and the Platform Console."""

import re
from unittest import mock

import pytest
from django.core.management import call_command
from django.db import connection
from django.test import Client, override_settings
from django_tenants.utils import schema_context, tenant_context

from accounts.models import User
from core.exceptions import DomainError
from tests.base import PASSWORD, World
from universities import services
from universities.models import Domain, Installation, University

CONSOLE = "console.localhost"


def make_platform(*domains):
    """Create the public tenant (mapped to ``domains``) from inside any schema."""
    with schema_context("public"):
        return services.ensure_public_tenant(*(domains or (CONSOLE,)))


def make_operator(email="ops@sis.test", staff=True):
    """Create a platform operator (a staff user of the public schema)."""
    with schema_context("public"):
        return User.objects.create_user(email=email, password=PASSWORD, is_staff=staff)


class RoutingTests(World):
    """Which university (or the platform) answers at which address."""

    def prepare(self):
        """Add the platform's own address."""
        super().prepare()
        make_platform()

    def test_university_home_page_lists_faculties_and_programmes(self):
        """``/api/site/`` gives the public catalogue: top units, their programmes with level, the current term."""
        body = Client(HTTP_HOST="uni1.localhost").get("/api/site/").json()
        science = body["catalogue"]["faculties"][0]
        assert science["name"] == "Science"
        assert science["programmes"][0]["code"] == "BSC-CS"
        assert science["programmes"][0]["level"] == "Bachelor's"
        assert body["catalogue"]["current_term"]["registration_open"]

    def test_university_address_describes_the_university(self):
        """``/api/site/`` on a university's domain names it and shows no example accounts."""
        body = Client(HTTP_HOST="uni1.localhost").get("/api/site/").json()
        assert body["scope"] == "university"
        assert body["name"] == "University One"
        assert "example" not in body

    def test_platform_address_shows_the_console(self):
        """The platform's own address is the Platform Console."""
        body = Client(HTTP_HOST=CONSOLE).get("/api/site/").json()
        assert body["scope"] == "platform"
        connection.set_tenant(self.tenant)

    def test_unknown_address_is_refused_when_hosted(self):
        """Hosted: an address that belongs to nobody gets a 404, never someone's data."""
        response = Client(HTTP_HOST="stranger.localhost").get("/api/site/")
        assert (response.status_code, response.json()["code"]) == (404, "unknown_address")

    @override_settings(DEPLOYMENT_MODE="onprem")
    def test_any_address_opens_the_only_university_on_premise(self):
        """On-premise: an unmapped name or IP opens the installation's single university."""
        body = Client(HTTP_HOST="sis-server.localhost").get("/api/site/").json()
        assert body["name"] == "University One"

    @override_settings(ALLOW_TENANT_HEADER=True)
    def test_platform_key_opens_the_console_in_header_mode(self):
        """With one shared API address, the key ``platform`` selects the console."""
        body = Client(HTTP_HOST="127.0.0.1").get("/api/site/", HTTP_X_UNIVERSITY="platform").json()
        assert body["scope"] == "platform"
        connection.set_tenant(self.tenant)

    def test_health_answers_on_any_address(self):
        """Container health checks reach the server by IP, which maps to no tenant."""
        assert Client(HTTP_HOST="127.0.0.1").get("/health/").status_code == 200
        connection.set_tenant(self.tenant)

    def test_certificates_only_for_known_domains(self):
        """The web server may only request certificates for addresses that belong to someone."""
        client = Client(HTTP_HOST="127.0.0.1")
        assert client.get("/internal/tls-allowed/", {"domain": "uni1.localhost"}).status_code == 200
        assert client.get("/internal/tls-allowed/", {"domain": "evil.example"}).status_code == 404
        connection.set_tenant(self.tenant)

    def test_example_university_lists_its_sample_accounts(self):
        """Only a university marked as an example shows its demo accounts."""
        University.objects.filter(pk=self.tenant.pk).update(is_example=True)
        sample = {"uni1": {"password": "x", "accounts": [{"role": "R", "email": "e"}]}}
        with mock.patch.dict("universities.views.EXAMPLES", sample):
            body = Client(HTTP_HOST="uni1.localhost").get("/api/site/").json()
        assert body["example"]["accounts"][0]["email"] == "e"


class PlatformConsoleTests(World):
    """The University SIS team's console."""

    def prepare(self):
        """Create the platform address and an operator."""
        super().prepare()
        make_platform()
        self.operator = make_operator()
        self.console = Client(HTTP_HOST=CONSOLE)

    def login(self, email="ops@sis.test"):
        """Sign in to the console and return the auth header."""
        response = self.console.post(
            "/api/auth/login/", {"email": email, "password": PASSWORD}, content_type="application/json"
        )
        return response

    def headers(self):
        """Auth header for the operator."""
        return {"HTTP_AUTHORIZATION": f"Bearer {self.login().json()['access']}"}

    def test_operator_signs_in_and_lists_universities(self):
        """An operator sees every university with its addresses and setup progress."""
        rows = self.console.get("/api/platform/universities/", **self.headers()).json()
        uni1 = next(r for r in rows if r["schema_name"] == "uni1")
        assert uni1["domains"][0]["domain"] == "uni1.localhost"
        assert not uni1["setup"]["complete"]

    def test_operator_creates_and_resets_university_administrators(self):
        """The platform team adds administrators (password or Workspace Google) and resets passwords."""
        url = f"/api/platform/universities/{self.tenant.pk}/admins/"
        made = self.console.post(url, {"email": "ict@uni1.ac.ug", "first_name": "Ivy"},
                                 content_type="application/json", **self.headers())
        assert made.status_code == 201
        one_time = made.json()["one_time_password"]
        google = self.console.post(url, {"email": "head.ict@uni1.ac.ug", "signin": "google"},
                                   content_type="application/json", **self.headers())
        assert google.json()["one_time_password"] is None
        gmail = self.console.post(url, {"email": "someone@gmail.com", "signin": "google"},
                                  content_type="application/json", **self.headers())
        assert gmail.json()["code"] == "google_wrong_domain"

        admins = {a["email"]: a for a in self.console.get(url, **self.headers()).json()}
        assert admins["ict@uni1.ac.ug"]["signin"] == "password"
        assert admins["ict@uni1.ac.ug"]["must_change_password"]
        assert admins["head.ict@uni1.ac.ug"]["signin"] == "google"
        assert "admin@uni1.ac.ug" in admins

        connection.set_tenant(self.tenant)
        signed_in = self.client.post("/api/auth/login/", {"email": "ict@uni1.ac.ug", "password": one_time},
                                     content_type="application/json")
        assert signed_in.json()["user"]["must_change_password"]
        assert "users.manage" in signed_in.json()["user"]["permissions"]

        reset = self.console.post(f"{url}{admins['ict@uni1.ac.ug']['id']}/reset/", **self.headers())
        assert reset.json()["one_time_password"] != one_time
        connection.set_tenant(self.tenant)
        old = self.client.post("/api/auth/login/", {"email": "ict@uni1.ac.ug", "password": one_time},
                               content_type="application/json")
        assert old.status_code == 401

    def test_enquiry_from_the_home_page_becomes_a_university(self):
        """A visitor asks for a quote; an operator sees it, onboards from it, and it is marked signed up."""
        sent = self.console.post("/api/enquiries/", {
            "name": "Grace N.", "email": "ict@example.ac.ug", "institution": "Example University",
            "students": 4000, "plan": "standard", "deployment": "hosted", "message": "We would like a demonstration.",
        }, content_type="application/json")
        assert sent.status_code == 201
        enquiry = self.console.get("/api/platform/enquiries/", **self.headers()).json()[0]
        assert enquiry["status"] == "new"
        assert self.console.get("/api/platform/overview/", **self.headers()).json()["new_enquiries"] == 1

        made = self.console.post("/api/platform/universities/", {
            "name": "Example University", "short_name": "EXU", "domain": "exu.localhost",
            "admin_email": "admin@example.ac.ug", "plan": "enterprise", "paid_until": "2027-09-30",
            "enquiry": enquiry["id"],
        }, content_type="application/json", **self.headers())
        assert made.status_code == 201
        assert made.json()["university"]["plan"] == "enterprise"
        assert made.json()["university"]["paid_until"] == "2027-09-30"
        enquiry = self.console.get("/api/platform/enquiries/", **self.headers()).json()[0]
        assert enquiry["status"] == "won"
        assert enquiry["university"] == made.json()["university"]["id"]

    def test_operator_changes_plan_and_paid_until(self):
        """The subscription is edited in the console; a lapsing one counts as a renewal due."""
        url = f"/api/platform/universities/{self.tenant.pk}/"
        row = self.console.patch(url, {"plan": "starter", "paid_until": "2026-01-31"},
                                 content_type="application/json", **self.headers()).json()
        assert (row["plan"], row["paid_until"]) == ("starter", "2026-01-31")
        assert self.console.get("/api/platform/overview/", **self.headers()).json()["renewals_due"] == 1

    def test_home_page_lists_universities_automatically(self):
        """Onboarded universities appear on the product's home page, unless paused or unlisted."""
        site = self.console.get("/api/site/").json()
        assert {"name": "University One", "short_name": "", "address": "uni1.localhost", "is_example": False} in site["universities"]
        self.console.patch(f"/api/platform/universities/{self.tenant.pk}/", {"listed": False},
                           content_type="application/json", **self.headers())
        assert self.console.get("/api/site/").json()["universities"] == []

    def test_enquiries_are_only_for_operators(self):
        """Anonymous visitors can send enquiries but not read them."""
        assert self.console.get("/api/platform/enquiries/").status_code == 401

    def test_non_staff_and_university_tokens_are_refused(self):
        """Only staff of the platform may use it; a university admin's token does not work there."""
        make_operator("not-staff@sis.test", staff=False)
        assert self.login("not-staff@sis.test").status_code == 401
        connection.set_tenant(self.tenant)
        university_token = self.auth(self.admin)["HTTP_AUTHORIZATION"]
        response = self.console.get("/api/platform/universities/", HTTP_AUTHORIZATION=university_token)
        assert response.status_code == 401

    def test_console_is_not_served_on_a_university_address(self):
        """``/api/platform/`` does not exist at a university's address."""
        response = self.client.get("/api/platform/universities/", **self.auth(self.admin))
        assert response.status_code == 404

    def test_suspending_a_university_closes_its_address(self):
        """A paused university answers with a notice; resuming restores it."""
        headers = self.headers()
        self.console.patch(
            f"/api/platform/universities/{self.tenant.pk}/", {"is_active": False},
            content_type="application/json", **headers,
        )
        response = Client(HTTP_HOST="uni1.localhost").get("/api/site/")
        assert response.status_code == 403
        assert response.json()["code"] == "university_suspended"
        self.console.patch(
            f"/api/platform/universities/{self.tenant.pk}/", {"is_active": True},
            content_type="application/json", **headers,
        )
        assert Client(HTTP_HOST="uni1.localhost").get("/api/site/").status_code == 200

    def test_domains_can_be_added_checked_and_removed(self):
        """Add an address, check its DNS, remove it; the last address cannot be removed."""
        headers = self.headers()
        body = self.console.post(
            f"/api/platform/universities/{self.tenant.pk}/domains/", {"domain": "https://SIS.Uni1.ac.ug/"},
            content_type="application/json", **headers,
        ).json()
        added = next(d for d in body["domains"] if d["domain"] == "sis.uni1.ac.ug")
        with override_settings(PLATFORM_PUBLIC_IPS=["203.0.113.10"]), \
                mock.patch("universities.services._addresses", return_value={"203.0.113.10"}):
            check = self.console.get(f"/api/platform/domains/{added['id']}/check/", **headers).json()
        assert check["status"] == "ok"
        assert check["record"] == {"type": "A", "name": "sis.uni1.ac.ug", "value": "203.0.113.10"}
        self.console.delete(f"/api/platform/domains/{added['id']}/", **headers)
        only = Domain.objects.get(domain="uni1.localhost")
        response = self.console.delete(f"/api/platform/domains/{only.id}/", **headers)
        assert response.json()["code"] == "last_domain"

    def test_dns_check_reports_missing_and_elsewhere(self):
        """Before the record exists it is missing; pointing at another server is reported."""
        with override_settings(PLATFORM_CNAME_TARGET="edge.sis.test"), \
                mock.patch("universities.services._addresses", side_effect=lambda h: set() if h == "a.ac.ug" else {"1.1.1.1"} if h == "b.ac.ug" else {"9.9.9.9"}):
            assert services.check_domain("a.ac.ug")["status"] == "missing"
            result = services.check_domain("b.ac.ug")
        assert result["status"] == "elsewhere"
        assert result["record"]["type"] == "CNAME"

    def test_onboarding_creates_a_university_ready_for_its_wizard(self):
        """Onboarding provisions the university, a one-time admin password, and leaves setup to the wizard."""
        response = self.console.post("/api/platform/universities/", {
            "name": "Example Institute", "short_name": "EXI", "domain": "sis.exi.ac.ug",
            "admin_email": "it@exi.ac.ug", "google_workspace_domain": "exi.ac.ug",
        }, content_type="application/json", **self.headers())
        assert response.status_code == 201, response.content
        body = response.json()
        assert body["admin"]["one_time_password"]
        assert body["university"]["schema_name"] == "exi"
        assert not body["university"]["setup"]["complete"]
        # The new schema is rolled back with the test's transaction.


class OnPremiseInstallTests:
    """The first-run install screen of an on-premise installation."""

    @pytest.fixture(autouse=True)
    def _installation(self, db, settings):
        """Start from a brand-new on-premise installation: only the platform tenant exists."""
        settings.DEPLOYMENT_MODE = "onprem"
        connection.set_schema_to_public()
        # The shared test university persists between classes; hide it (rolled back after each test).
        University.objects.exclude(schema_name="public").delete()
        services.ensure_public_tenant("localhost")
        self.client = Client(HTTP_HOST="sis.localhost")

    def install(self, code, **extra):
        """Post the install form."""
        data = {"setup_code": code, "name": "Nexus International University (example)", "short_name": "NIU",
                "admin_email": "admin@niu.test", "admin_password": "a-long-password", **extra}
        return self.client.post("/api/install/", data, content_type="application/json")

    def test_install_screen_needs_the_code_and_works_once(self):
        """The wrong code is refused; the right one creates the university; then the screen is gone."""
        assert self.client.get("/api/site/").json()["scope"] == "install"
        code = services.new_setup_code()
        assert self.install("WRONG-CODE").json()["code"] == "bad_setup_code"
        response = self.install(code.lower())
        assert response.status_code == 201, response.content
        connection.set_schema_to_public()
        assert Installation.get().installed_at is not None
        assert Domain.objects.get(tenant__schema_name="niu").domain == "sis.localhost"
        body = self.client.get("/api/site/").json()
        assert (body["scope"], body["short_name"]) == ("university", "NIU")
        connection.set_schema_to_public()
        # The address now opens the university, where no install screen exists ...
        assert self.install(code).status_code == 404
        connection.set_schema_to_public()
        # ... and the service itself refuses a second installation.
        with pytest.raises(DomainError, match=re.escape("already set up")):
            services.install(setup_code=code, name="X", short_name="X", domain="x.localhost",
                             admin_email="x@x.test", admin_password="a-long-password")

    def test_setup_code_command_prints_a_code_only_when_needed(self):
        """``manage.py setup_code`` prints a code before installation."""
        with mock.patch("sys.stdout"):
            call_command("setup_code", "--if-needed")
        assert Installation.get().setup_code_hash


class ExampleUniversityTests:
    """``seed_demo --example niu`` configures the NIU example through the wizard."""

    @pytest.fixture(autouse=True)
    def _public(self, db):
        """Start on the public schema, as the command does."""
        connection.set_schema_to_public()

    def test_niu_example_follows_its_answers(self):
        """Five faculties, trimesters, Dean then Registrar for results, setup complete, a student."""
        call_command("seed_demo", "--example", "niu", "--domain", "niu.localhost", "--domain", "niu", stdout=mock.Mock())
        niu = University.objects.get(schema_name="niu")
        assert niu.is_example
        assert sorted(niu.domains.values_list("domain", flat=True)) == ["niu", "niu.localhost"]
        with tenant_context(niu):
            from academics.models import OrgUnit
            from approvals.models import ApprovalFlow
            from core.settings_registry import get_setting
            from onboarding.services import is_complete

            assert OrgUnit.objects.count() == 5
            assert get_setting("academics.term_system") == "trimester"
            assert get_setting("fees.clearance_percent") == 50
            chain = list(ApprovalFlow.objects.get(action="results.approve").steps.values_list("role__code", flat=True))
            assert chain == ["dean", "registrar"]
            assert is_complete()
            self.full_demo_is_consistent()
        connection.set_schema_to_public()

    def full_demo_is_consistent(self):
        """Every faculty has programmes; history, fees, approvals and services are in place."""
        from academics.models import Application, OrgUnit, Programme, Student
        from approvals.models import ApprovalRequest
        from credentials.services import verify
        from fees.services import fee_clearance
        from results.models import Result
        from results.services import build_transcript
        from support.models import Ticket
        from universities import niu_demo

        for faculty in OrgUnit.objects.all():
            assert Programme.objects.filter(unit=faculty).exists(), faculty.name
        assert Programme.objects.count() == sum(len(p) for p in niu_demo.CATALOGUE.values())
        assert Student.objects.count() == (len(niu_demo.CONTINUING) + len(niu_demo.NEW))

        sarah = Student.objects.get(user__email="student@niu.test")
        assert sarah.student_number == "2025/BSC-CS/0001"
        transcript = build_transcript(sarah)
        assert transcript["credits_earned"] == (15 * 3 + 3)
        assert fee_clearance(sarah, sarah.registrations.latest("pk").offering.semester)[0]

        brian = Student.objects.get(user__email="brian.ssemakula@niu.test")
        this_term = brian.registrations.filter(offering__semester__is_current=True)
        assert set(this_term.values_list("status", flat=True)) == {"assigned"}  # offered, not joined
        reason = fee_clearance(brian, sarah.registrations.latest("pk").offering.semester)[1]
        assert " 50% of the invoice" in reason
        from core.exceptions import DomainError
        from courses.services import answer_assignment

        try:
            answer_assignment(this_term.first(), accept=True)
            raise AssertionError("Brian should not be able to accept before paying 50%")
        except DomainError as exc:
            assert exc.code == "fees_not_cleared"

        statuses = set(Result.objects.values_list("status", flat=True))
        assert statuses == {"draft", "submitted", "approved"}
        pending = ApprovalRequest.objects.filter(action="results.approve", status="pending")
        assert ({r.current_step for r in pending}) == {0, 1}
        assert Application.objects.filter(status="submitted").count() == len(niu_demo.APPLICANTS)
        assert Ticket.objects.count() == 2
        assert verify("NIUX-2026-DEMO")["valid"]
