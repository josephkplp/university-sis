"""Pytest fixtures: the shared test university, created once per session."""

import pytest
from django.conf import settings
from django.db import connection

from universities.models import Domain, University

TEST_SCHEMA = "uni1"
TEST_DOMAIN = "uni1.localhost"


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Create the ``uni1`` university (schema, migrations and address) once for the whole session."""
    if TEST_DOMAIN not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS += [TEST_DOMAIN]
    with django_db_blocker.unblock():
        connection.set_schema_to_public()
        if not University.objects.filter(schema_name=TEST_SCHEMA).exists():
            tenant = University(
                schema_name=TEST_SCHEMA, name="University One",
                google_workspace_domain="uni1.ac.ug", google_client_id="test-client-id",
            )
            tenant.save(verbosity=0)
            Domain.objects.create(tenant=tenant, domain=TEST_DOMAIN)
        connection.set_schema_to_public()


@pytest.fixture
def university(django_db_setup, db):
    """Return the shared ``uni1`` university row."""
    connection.set_schema_to_public()
    return University.objects.get(schema_name=TEST_SCHEMA)
