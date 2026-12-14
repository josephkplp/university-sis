"""Provisioning of universities (tenants).

Creating a university is an explicit service call, not a hidden signal, so the
steps are visible and testable: create tenant -> map domain -> seed roles, grading
scale, default fee category, approval flows and automation rules inside the new schema -> create the first administrator.
"""

import secrets

from django.db import transaction
from django_tenants.utils import schema_context

from core.exceptions import DomainError

from .models import Domain, University


def ensure_public_tenant(domain):
    """Create the platform's public tenant row and domain if missing.

    ``django-tenants`` needs a tenant for the ``public`` schema so that the
    platform's own domain (admin site, health check) resolves.
    """
    tenant, _ = University.objects.get_or_create(
        schema_name="public", defaults={"name": "Platform"}
    )
    Domain.objects.get_or_create(
        domain=domain, defaults={"tenant": tenant, "is_primary": True}
    )
    return tenant


def provision_university(
    *,
    name,
    schema_name,
    domain,
    admin_email,
    short_name="",
    google_workspace_domain="",
    admin_password=None,
    admin_first_name="",
    admin_last_name="",
):
    """Create a new university and its first administrator.

    Args:
        name: Display name, e.g. ``"Example University"``.
        schema_name: PostgreSQL schema, lowercase letters/digits/underscores.
        domain: Hostname that will route to this university.
        admin_email: Email of the first administrator (holds the protected ``admin`` role university-wide).
        short_name: Optional short label, e.g. ``"MAK"``.
        admin_first_name: Optional first name of the first administrator.
        admin_last_name: Optional last name of the first administrator.
        google_workspace_domain: Optional Workspace domain for Google sign-in.
        admin_password: Optional password; when omitted a random one is
            generated. Pass ``None`` together with a Workspace domain and the
            admin can sign in with Google only.

    Returns:
        ``(university, admin_user, generated_password_or_None)``.

    Raises:
        DomainError: if the schema name or domain is already taken.

    """
    # Imported here: tenant apps are only importable once the schema exists.
    from access.models import Role, RoleAssignment
    from access.services import seed_default_roles
    from accounts.models import User
    from approvals.services import seed_default_flows
    from automation.services import seed_default_rules
    from credentials.services import seed_default_clearance
    from fees.services import seed_default_category
    from results.services import seed_default_degree_classes, seed_default_grade_bands

    if University.objects.filter(schema_name=schema_name).exists():
        raise DomainError(f"Schema '{schema_name}' already exists.", "schema_taken")
    if Domain.objects.filter(domain=domain).exists():
        raise DomainError(f"Domain '{domain}' is already in use.", "domain_taken")

    generated = None
    if admin_password is None and not google_workspace_domain:
        generated = secrets.token_urlsafe(12)
        admin_password = generated

    with transaction.atomic():
        university = University(
            schema_name=schema_name,
            name=name,
            short_name=short_name,
            google_workspace_domain=google_workspace_domain.lower(),
        )
        university.save()  # creates the schema and runs tenant migrations
        Domain.objects.create(domain=domain, tenant=university, is_primary=True)

        with schema_context(schema_name):
            seed_default_roles()
            seed_default_grade_bands()
            seed_default_degree_classes()
            seed_default_category()
            seed_default_flows()
            seed_default_rules()
            seed_default_clearance()
            admin = User.objects.create_user(
                email=admin_email,
                password=admin_password,
                first_name=admin_first_name,
                last_name=admin_last_name,
                must_change_password=generated is not None,
            )
            RoleAssignment.objects.create(
                user=admin, role=Role.objects.get(code="admin"), unit=None,
                position=RoleAssignment.Position.HEAD, title="University Administrator",
            )
    return university, admin, generated
