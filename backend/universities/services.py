"""Provisioning of universities (tenants).

Creating a university is an explicit service call, not a hidden signal, so the
steps are visible and testable: create tenant -> map domain -> seed roles, grading
scale, default fee category, approval flows and automation rules inside the new schema -> create the first administrator.
"""

import re
import secrets
import socket

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone
from django_tenants.utils import get_public_schema_name, schema_context

from core.exceptions import DomainError

from .models import Domain, Installation, University

_HOSTNAME = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$")
_SCHEMA = re.compile(r"^[a-z][a-z0-9_]{1,40}$")
_RESERVED_SCHEMAS = {"public", "information_schema", "platform"}


def clean_domain(value):
    """Return ``value`` as a bare lower-case hostname, or raise ``DomainError``.

    Accepts what people paste (``https://sis.niu.ac.ug/``) and keeps only the host.
    """
    host = (value or "").strip().lower()
    host = re.sub(r"^[a-z]+://", "", host).split("/")[0].split(":")[0]
    if not _HOSTNAME.match(host) or host == "platform":
        raise DomainError("Enter a web address such as sis.example.ac.ug.", "bad_domain")
    return host


def schema_from_name(text):
    """Suggest a schema name from a short name such as ``"NIU"`` (``niu``)."""
    schema = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")[:40]
    if not schema or not schema[0].isalpha():
        schema = f"u_{schema}".rstrip("_") if schema else "university"
    return schema


def ensure_public_tenant(*domains):
    """Create the platform's public tenant row and map ``domains`` to it if missing.

    ``django-tenants`` needs a tenant for the ``public`` schema so that the
    platform's own domains (Platform Console, admin site, health check) resolve.
    A domain already used by a university is left alone.
    """
    tenant, _ = University.objects.get_or_create(
        schema_name=get_public_schema_name(), defaults={"name": "Platform"}
    )
    for domain in domains:
        Domain.objects.get_or_create(
            domain=domain, defaults={"tenant": tenant, "is_primary": not tenant.domains.exists()}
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
    is_example=False,
    always_password=False,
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
        is_example: Mark it as a demonstration university.
        always_password: Generate a one-time password even with a Workspace domain,
            so the administrator can sign in before Google sign-in is configured.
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

    domain = clean_domain(domain) if "." in (domain or "") else (domain or "").strip().lower()
    if not domain:
        raise DomainError("A web address (or key) is required.", "bad_domain")
    if not _SCHEMA.match(schema_name or "") or schema_name in _RESERVED_SCHEMAS:
        raise DomainError(
            "The internal name must start with a letter and use only a-z, 0-9 and _.", "bad_schema"
        )
    if University.objects.filter(schema_name=schema_name).exists():
        raise DomainError(f"Schema '{schema_name}' already exists.", "schema_taken")
    if Domain.objects.filter(domain=domain).exists():
        raise DomainError(f"Domain '{domain}' is already in use.", "domain_taken")

    generated = None
    if admin_password is None and (always_password or not google_workspace_domain):
        generated = secrets.token_urlsafe(12)
        admin_password = generated

    with transaction.atomic():
        university = University(
            schema_name=schema_name,
            name=name,
            short_name=short_name,
            google_workspace_domain=google_workspace_domain.lower(),
            is_example=is_example,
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


# --- Platform operations (used by the Platform Console) ---------------------


def add_domain(university, domain, make_primary=False):
    """Route ``domain`` to ``university``; the first domain becomes primary."""
    domain = clean_domain(domain)
    if Domain.objects.filter(domain=domain).exists():
        raise DomainError(f"'{domain}' is already in use.", "domain_taken")
    with transaction.atomic():
        primary = make_primary or not university.domains.exists()
        if primary:
            university.domains.update(is_primary=False)
        return Domain.objects.create(domain=domain, tenant=university, is_primary=primary)


def remove_domain(domain):
    """Stop routing ``domain``; a university always keeps at least one domain."""
    university = domain.tenant
    if university.domains.count() <= 1:
        raise DomainError("A university needs at least one address.", "last_domain")
    with transaction.atomic():
        was_primary = domain.is_primary
        domain.delete()
        if was_primary:
            first = university.domains.order_by("id").first()
            first.is_primary = True
            first.save(update_fields=["is_primary"])


def set_active(university, active):
    """Suspend (``False``) or reactivate (``True``) a university."""
    if university.schema_name == get_public_schema_name():
        raise DomainError("The platform itself cannot be suspended.", "bad_tenant")
    university.is_active = active
    university.save(update_fields=["is_active"])
    return university


def _addresses(host):
    """Return the set of IP addresses ``host`` resolves to (empty if it does not resolve)."""
    try:
        return {info[4][0] for info in socket.getaddrinfo(host, None)}
    except (socket.gaierror, UnicodeError, OSError):
        return set()


def needs_dns(domain):
    """Return True for a real internet name (not a header key such as ``niu`` or a ``*.localhost`` name)."""
    return "." in domain and not domain.endswith(".localhost") and domain != "localhost"


def dns_instructions(domain):
    """Return the DNS record a university adds so ``domain`` reaches this installation."""
    if settings.PLATFORM_CNAME_TARGET:
        return {"type": "CNAME", "name": domain, "value": settings.PLATFORM_CNAME_TARGET}
    if settings.PLATFORM_PUBLIC_IPS:
        return {"type": "A", "name": domain, "value": settings.PLATFORM_PUBLIC_IPS[0]}
    return {"type": "A", "name": domain, "value": "<this server's public IP address>"}


def check_domain(domain):
    """Check whether ``domain`` already points at this installation.

    Returns ``{"status", "found", "expected", "record"}`` where ``status`` is:

    * ``ok`` - it resolves to one of this installation's addresses;
    * ``elsewhere`` - it resolves, but to another server;
    * ``missing`` - it does not resolve yet (the DNS record is not there);
    * ``unknown`` - it resolves, but this installation does not know its own address
      (set ``PLATFORM_CNAME_TARGET`` or ``PLATFORM_PUBLIC_IPS``).
    """
    domain = clean_domain(domain)
    found = _addresses(domain)
    expected = set(settings.PLATFORM_PUBLIC_IPS)
    if settings.PLATFORM_CNAME_TARGET:
        expected |= _addresses(settings.PLATFORM_CNAME_TARGET)
    if not found:
        status = "missing"
    elif not expected:
        status = "unknown"
    else:
        status = "ok" if found & expected else "elsewhere"
    return {
        "status": status, "found": sorted(found), "expected": sorted(expected),
        "record": dns_instructions(domain),
    }


# --- On-premise first run ---------------------------------------------------


def needs_install():
    """Return True when this is an on-premise installation that has no university yet."""
    return (
        settings.DEPLOYMENT_MODE == "onprem"
        and not University.objects.exclude(schema_name=get_public_schema_name()).exists()
    )


def new_setup_code():
    """Create and store a new one-time setup code and return it (shown once, in the server log)."""
    code = "-".join(secrets.token_hex(2).upper() for _ in range(3))
    installation = Installation.get()
    installation.setup_code_hash = make_password(code)
    installation.save(update_fields=["setup_code_hash"])
    return code


def install(*, setup_code, name, short_name, domain, admin_email, admin_password,
            admin_first_name="", admin_last_name=""):
    """Create the on-premise installation's university from the install screen.

    The setup code is checked and then destroyed, so the install screen works once.
    """
    if not needs_install():
        raise DomainError("This installation is already set up.", "already_installed")
    installation = Installation.get()
    if not installation.setup_code_hash or not check_password(
        (setup_code or "").strip().upper(), installation.setup_code_hash
    ):
        raise DomainError("The setup code is not correct. It is printed in the server log.", "bad_setup_code")
    if not admin_password or len(admin_password) < 8:
        raise DomainError("Choose an administrator password of at least 8 characters.", "bad_password")
    university, admin, _ = provision_university(
        name=name.strip(), short_name=short_name.strip(), schema_name=schema_from_name(short_name or name),
        domain=domain, admin_email=admin_email, admin_password=admin_password,
        admin_first_name=admin_first_name, admin_last_name=admin_last_name,
    )
    installation.setup_code_hash = ""
    installation.installed_at = timezone.now()
    installation.save(update_fields=["setup_code_hash", "installed_at"])
    return university, admin


# --- University administrators (created by the platform team) ---------------------------------------------------


def check_google_email(university, email):
    """Refuse an email that cannot use Google sign-in at ``university``.

    Google sign-in accepts only accounts of the university's Google Workspace
    domain, so a Google-only account must have an email in that domain.
    """
    workspace = (university.google_workspace_domain or "").lower()
    if not workspace:
        raise DomainError(
            "Google sign-in is off for this university: give the person a password instead.", "google_disabled"
        )
    if not email.lower().endswith("@" + workspace):
        raise DomainError(
            f"Google sign-in only accepts {workspace} accounts. Use an @{workspace} email or give a password.",
            "google_wrong_domain",
        )


def _admins():
    """Users holding the protected University Admin role in the current schema."""
    from accounts.models import User

    return User.objects.filter(assignments__role__code="admin").distinct().order_by("email")


def list_admins(university):
    """Return the university's administrators as plain dictionaries."""
    with schema_context(university.schema_name):
        return [
            {
                "id": u.id, "email": u.email, "name": u.full_name, "is_active": u.is_active,
                "signin": "password" if u.has_usable_password() else "google",
                "must_change_password": u.must_change_password, "last_login": u.last_login,
            }
            for u in _admins()
        ]


def add_admin(university, email, first_name="", last_name="", google=False):
    """Create another University Administrator; return ``(user, one_time_password or None)``.

    With ``google`` the account has no password and signs in with the
    university's Google Workspace; otherwise a one-time password is generated
    and must be changed at first sign-in.
    """
    from access.models import Role, RoleAssignment
    from accounts.models import User

    email = (email or "").strip().lower()
    if google:
        check_google_email(university, email)
    password = None if google else secrets.token_urlsafe(12)
    with schema_context(university.schema_name), transaction.atomic():
        if User.objects.filter(email__iexact=email).exists():
            raise DomainError(f"{email} already has an account at this university.", "email_taken")
        user = User.objects.create_user(
            email=email, password=password, first_name=first_name, last_name=last_name,
            must_change_password=bool(password),
        )
        RoleAssignment.objects.create(
            user=user, role=Role.objects.get(code="admin"), unit=None,
            position=RoleAssignment.Position.HEAD, title="University Administrator",
        )
    return user, password


def reset_admin_password(university, user_id):
    """Give an administrator a new one-time password (also re-activates the account)."""
    with schema_context(university.schema_name):
        user = _admins().filter(pk=user_id).first()
        if user is None:
            raise DomainError("No such administrator at this university.", "not_found")
        password = secrets.token_urlsafe(12)
        user.set_password(password)
        user.must_change_password = True
        user.is_active = True
        user.save(update_fields=["password", "must_change_password", "is_active"])
        return user, password
