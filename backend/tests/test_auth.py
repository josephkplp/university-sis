"""Tests for password login and Google Workspace sign-in."""

from unittest import mock

from tests.base import PASSWORD, SISTestCase


class LoginTests(SISTestCase):
    """Password login and role enforcement."""

    def test_login_success_returns_tokens_and_roles(self):
        """A valid login returns tokens and the user's roles."""
        resp = self.client.post(
            "/api/auth/login/", {"email": "REGISTRAR@uni1.ac.ug", "password": PASSWORD},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn("access", body)
        self.assertEqual([a["role"] for a in body["user"]["assignments"]], ["registrar"])
        self.assertEqual(body["user"]["university"], "University One")

    def test_login_wrong_password_is_401(self):
        """A wrong password gives a generic 401."""
        resp = self.client.post(
            "/api/auth/login/", {"email": "registrar@uni1.ac.ug", "password": "nope"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 401)

    def test_anonymous_cannot_read_api(self):
        """Endpoints require a token."""
        self.assertEqual(self.api("get", "/api/programmes/").status_code, 401)

    def test_student_cannot_write_structure_but_registrar_can(self):
        """Writes to the structure need a permission; reads are open to signed-in users."""
        student = self.make_student().user
        payload = {"name": "Arts", "code": "ART", "level": self.level_school.pk}
        self.assertEqual(self.api("post", "/api/org-units/", student, payload).status_code, 403)
        self.assertEqual(self.api("get", "/api/org-units/", student).status_code, 200)
        self.assertEqual(self.api("post", "/api/org-units/", self.registrar, payload).status_code, 201)

    def test_user_admin_is_admin_only(self):
        """Only university admins can list or create users."""
        self.assertEqual(self.api("get", "/api/users/", self.registrar).status_code, 403)

    def test_refresh_returns_new_access_token(self):
        """A refresh token yields a working access token."""
        resp = self.client.post(
            "/api/auth/login/", {"email": self.registrar.email, "password": PASSWORD},
            content_type="application/json",
        )
        refreshed = self.client.post(
            "/api/auth/refresh/", {"refresh": resp.json()["refresh"]}, content_type="application/json"
        )
        self.assertEqual(refreshed.status_code, 200)
        me = self.client.get("/api/me/", HTTP_AUTHORIZATION=f"Bearer {refreshed.json()['access']}")
        self.assertEqual(me.status_code, 200)


class RegisterPeopleTests(SISTestCase):
    """Administrators register people with a temporary password or Google Workspace sign-in."""

    def test_password_account_must_change_it(self):
        """A person registered with a temporary password must change it at first sign-in."""
        resp = self.api("post", "/api/users/", self.admin,
                        {"email": "new.lecturer@uni1.ac.ug", "first_name": "New", "password": "Temp-pass-2026"})
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.json()["must_change_password"])

    def test_google_account_needs_a_workspace_email(self):
        """Without a password the email must belong to the university's Google Workspace domain."""
        ok = self.api("post", "/api/users/", self.admin, {"email": "new.lecturer@uni1.ac.ug"})
        self.assertEqual(ok.status_code, 201)
        gmail = self.api("post", "/api/users/", self.admin, {"email": "new.lecturer@gmail.com"})
        self.assertEqual(gmail.json()["code"], "google_wrong_domain")

    def test_google_account_refused_when_google_is_off(self):
        """With Google sign-in off, a password is required."""
        self.tenant.google_workspace_domain = ""
        self.tenant.save()
        resp = self.api("post", "/api/users/", self.admin, {"email": "new.lecturer@uni1.ac.ug"})
        self.assertEqual(resp.json()["code"], "google_disabled")


class GoogleLoginTests(SISTestCase):
    """Google Workspace ID-token sign-in (token verification is mocked)."""

    def _login(self, claims):
        """Post a fake Google token whose verified claims are ``claims``."""
        with mock.patch("accounts.google.verify_google_token", return_value=claims):
            return self.client.post(
                "/api/auth/google/", {"id_token": "fake"}, content_type="application/json"
            )

    def test_invited_workspace_user_signs_in(self):
        """An invited user with a verified Workspace account gets tokens."""
        resp = self._login({"email": "registrar@uni1.ac.ug", "email_verified": True, "hd": "uni1.ac.ug"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["user"]["email"], "registrar@uni1.ac.ug")

    def test_wrong_workspace_domain_rejected(self):
        """A Google account from another domain is refused."""
        resp = self._login({"email": "registrar@uni1.ac.ug", "email_verified": True, "hd": "evil.com"})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["code"], "google_wrong_domain")

    def test_personal_gmail_without_hd_rejected(self):
        """A personal Gmail account (no hd claim) is refused."""
        resp = self._login({"email": "someone@gmail.com", "email_verified": True})
        self.assertEqual(resp.json()["code"], "google_wrong_domain")

    def test_unverified_email_rejected(self):
        """An unverified Google email is refused."""
        resp = self._login({"email": "registrar@uni1.ac.ug", "email_verified": False, "hd": "uni1.ac.ug"})
        self.assertEqual(resp.json()["code"], "google_unverified")

    def test_uninvited_user_rejected_and_not_created(self):
        """Google sign-in never creates accounts (invite-only)."""
        resp = self._login({"email": "new@uni1.ac.ug", "email_verified": True, "hd": "uni1.ac.ug"})
        self.assertEqual(resp.json()["code"], "not_invited")
        from accounts.models import User

        self.assertFalse(User.objects.filter(email="new@uni1.ac.ug").exists())

    def test_invalid_token_rejected(self):
        """A token that fails Google verification is refused."""
        with mock.patch("accounts.google.verify_google_token", side_effect=ValueError("bad")):
            resp = self.client.post(
                "/api/auth/google/", {"id_token": "x"}, content_type="application/json"
            )
        self.assertEqual(resp.json()["code"], "google_invalid")
