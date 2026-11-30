"""Tests proving one university cannot see or use another university's data."""

from django.db import connection
from django_tenants.test.client import TenantClient
from django_tenants.utils import schema_context

from academics.models import OrgUnit
from accounts.models import User
from tests.base import PASSWORD, SISTestCase
from universities.models import Domain, University


class TenantIsolationTests(SISTestCase):
    """Two universities side by side."""

    @classmethod
    def setUpClass(cls):
        """Create a second university (``uni2``) once for the class."""
        super().setUpClass()
        with schema_context("public"):
            cls.other = University(schema_name="uni2", name="University Two")
            cls.other.save()
            Domain.objects.create(domain="uni2.localhost", tenant=cls.other, is_primary=True)
        from django.conf import settings

        settings.ALLOWED_HOSTS.append("uni2.localhost")

    @classmethod
    def tearDownClass(cls):
        """Drop the second university's schema."""
        with schema_context("public"):
            cls.other.delete(force_drop=True)
        super().tearDownClass()

    def test_data_in_one_schema_is_invisible_in_the_other(self):
        """Rows created at uni1 do not exist at uni2."""
        self.assertEqual(OrgUnit.objects.count(), 3)
        with schema_context("uni2"):
            self.assertEqual(OrgUnit.objects.count(), 0)

    def test_same_email_can_exist_in_both_universities(self):
        """Each university has its own user table."""
        with schema_context("uni2"):
            User.objects.create_user(email="registrar@uni1.ac.ug", password=PASSWORD)
            self.assertEqual(User.objects.count(), 1)
        self.assertTrue(User.objects.filter(email="registrar@uni1.ac.ug").exists())

    def test_token_from_one_university_is_rejected_at_another(self):
        """A valid uni1 token must not authenticate on uni2, even for a matching user id."""
        token = self.auth(self.registrar)["HTTP_AUTHORIZATION"]
        with schema_context("uni2"):
            # Make a user with the SAME primary key as the uni1 registrar.
            User.objects.create(id=self.registrar.id, email="x@uni2.ac.ug", is_superuser=True)
        other_client = TenantClient(self.other)
        resp = other_client.get("/api/org-units/", HTTP_AUTHORIZATION=token)
        self.assertEqual(resp.status_code, 401)
        connection.set_tenant(self.tenant)  # the request switched the connection to uni2
