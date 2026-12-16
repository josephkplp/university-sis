"""Platform-level API: what this address is, on-premise install, and the Platform Console.

* ``GET /api/site/`` (anyone) tells the web app which face to show: a
  university's sign-in, the Platform Console, or the on-premise install screen.
* ``POST /api/install/`` creates an on-premise installation's university.
* ``/api/platform/...`` is the Platform Console for the University SIS team:
  onboard universities, manage their addresses, check DNS, pause or resume them.
  It answers only on the platform's own address and only to platform operators.
"""

import datetime
import re

from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_tenants.utils import get_public_schema_name, schema_context
from rest_framework import serializers
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.authentication import issue_tokens
from accounts.models import User
from accounts.serializers import LoginSerializer

from . import services
from .examples import EXAMPLES
from .models import PLANS, Domain, Enquiry, University

PRODUCT = "University SIS"


def _on_public():
    """Return True when the request is being served from the public (platform) schema."""
    return connection.schema_name == get_public_schema_name()


# --- What is this address? ----------------------------------------------------


class SiteView(APIView):
    """``GET /api/site/`` - the face the web app should show at this address."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        """Describe the platform, the install screen, or the university served here."""
        base = {"product": PRODUCT, "mode": settings.DEPLOYMENT_MODE, "version": settings.APP_VERSION}
        if _on_public():
            if services.needs_install():
                return Response({**base, "scope": "install"})
            return Response({**base, "scope": "platform", "universities": _directory()})
        tenant = connection.tenant
        client_id = tenant.google_client_id or settings.GOOGLE_OAUTH_CLIENT_ID
        body = {
            **base, "scope": "university", "name": tenant.name, "short_name": tenant.short_name,
            "google": {"enabled": bool(tenant.google_workspace_domain and client_id), "client_id": client_id,
                       "domain": tenant.google_workspace_domain},
        }
        body["catalogue"] = _catalogue()
        example = EXAMPLES.get(tenant.schema_name)
        if tenant.is_example and example:
            body["example"] = {"password": example["password"], "accounts": example["accounts"]}
        return Response(body)


_LEVELS = [
    (r"\b(postgraduate diploma|pgd)\b", "Postgraduate Diploma"),
    (r"\b(phd|doctor)", "Doctorate"),
    (r"\b(master|mba|emba|msc|ma|mph|med)\b", "Master's"),
    (r"\b(bachelor|bsc|ba|bba|bed|bcom)\b", "Bachelor's"),
    (r"\bdiploma\b", "Diploma"),
    (r"\bcertificate\b", "Certificate"),
]


def _level(name):
    """Return the award level a programme's name implies (for the public home page)."""
    lowered = name.lower()
    for pattern, level in _LEVELS:
        if re.search(pattern, lowered):
            return level
    return "Other"


def _catalogue():
    """Public facts for the university's home page: faculties, programmes and the current term."""
    from academics.models import OrgUnit, Programme, Semester
    from core.settings_registry import get_setting

    tops = list(OrgUnit.objects.filter(parent__isnull=True).order_by("name"))
    faculties = {unit.path: {"name": unit.name, "code": unit.code, "programmes": []} for unit in tops}
    for programme in Programme.objects.select_related("unit").order_by("name"):
        top = next((t.path for t in tops if programme.unit.path.startswith(t.path)), None)
        if top is not None:
            faculties[top]["programmes"].append({
                "code": programme.code, "name": programme.name, "level": _level(programme.name),
                "terms": programme.duration_semesters,
            })
    term = Semester.objects.filter(is_current=True).first()
    system = get_setting("academics.term_system")
    return {
        "faculties": list(faculties.values()),
        "terms_per_year": {"semester": 2, "trimester": 3, "quarter": 4}.get(system, 2),
        "current_term": {"name": str(term), "start": term.start_date, "end": term.end_date,
                         "registration_open": term.registration_open} if term else None,
    }


def _directory():
    """Active, listed universities and their main address, for the product's home page."""
    rows = []
    universities = University.objects.exclude(schema_name=get_public_schema_name()).filter(is_active=True, listed=True)
    for university in universities.prefetch_related("domains"):
        primary = sorted(university.domains.all(), key=lambda d: (not d.is_primary, d.domain))
        if primary:
            rows.append({"name": university.name, "short_name": university.short_name, "address": primary[0].domain,
                         "is_example": university.is_example})
    return sorted(rows, key=lambda r: r["name"])


# --- On-premise first run -----------------------------------------------------


class InstallSerializer(serializers.Serializer):
    """What the on-premise install screen asks."""

    setup_code = serializers.CharField(max_length=40)
    name = serializers.CharField(max_length=200)
    short_name = serializers.CharField(max_length=30)
    domain = serializers.CharField(max_length=253, required=False, allow_blank=True)
    admin_email = serializers.EmailField()
    admin_password = serializers.CharField(max_length=128, write_only=True)
    admin_first_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    admin_last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)


class InstallView(APIView):
    """``POST /api/install/`` - create this installation's university (works once)."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        """Check the setup code, create the university and its administrator."""
        data = InstallSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = dict(data.validated_data)
        values["domain"] = values.get("domain") or request.get_host().split(":")[0]
        university, admin = services.install(**values)
        return Response({"university": university.name, "admin_email": admin.email}, status=201)


# --- Platform Console ---------------------------------------------------------


class IsOperator(BasePermission):
    """Platform operators: staff accounts of the public schema, on the platform's own address."""

    def has_permission(self, request, view):
        """Allow signed-in staff users while the public schema is active."""
        user = request.user
        return bool(_on_public() and user and user.is_authenticated and user.is_staff and user.is_active)


def _operator(user):
    """Return the identity payload for a platform operator."""
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "operator": True}


class OperatorLoginView(APIView):
    """``POST /api/auth/login/`` on the platform address - operators only."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        """Exchange an operator's email and password for tokens bound to the platform."""
        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=data.validated_data["email"], is_active=True, is_staff=True).first()
        if user is None or not user.check_password(data.validated_data["password"]):
            return Response({"detail": "Invalid email or password."}, status=401)
        return Response({**issue_tokens(user), "user": _operator(user)})


class OperatorMeView(APIView):
    """``GET /api/me/`` on the platform address."""

    permission_classes = [IsOperator]

    def get(self, request):
        """Return the signed-in operator."""
        return Response(_operator(request.user))


def _university(university, detail=False):
    """Serialise a university for the console, with its setup progress and size."""
    from onboarding.models import SetupState
    from onboarding.steps import STEPS

    with schema_context(university.schema_name):
        from academics.models import Student

        state = SetupState.objects.first()
        users = User.objects.count()
        students = Student.objects.count()
    row = {
        "id": university.id, "name": university.name, "short_name": university.short_name,
        "schema_name": university.schema_name, "is_active": university.is_active,
        "is_example": university.is_example, "created_on": university.created_on,
        "plan": university.plan, "paid_until": university.paid_until,
        "listed": university.listed,
        "google_workspace_domain": university.google_workspace_domain,
        "domains": [
            {"id": d.id, "domain": d.domain, "is_primary": d.is_primary}
            for d in university.domains.order_by("-is_primary", "domain")
        ],
        "setup": {
            "complete": bool(state and state.completed_at), "done": len(state.done) if state else 0,
            "total": len(STEPS),
        },
        "people": {"users": users, "students": students},
    }
    if detail:
        row["dns"] = [services.dns_instructions(d["domain"]) for d in row["domains"] if services.needs_dns(d["domain"])]
    return row


def _universities():
    """Every university (the public tenant excluded)."""
    return University.objects.exclude(schema_name=get_public_schema_name()).order_by("name")


class OverviewView(APIView):
    """``GET /api/platform/overview/`` - how the installation is doing."""

    permission_classes = [IsOperator]

    def get(self, request):
        """Return counts, mode, version, and whether the platform database is up to date."""
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        universities = _universities()
        return Response({
            "product": PRODUCT, "mode": settings.DEPLOYMENT_MODE, "version": settings.APP_VERSION,
            "universities": universities.count(), "active": universities.filter(is_active=True).count(),
            "suspended": universities.filter(is_active=False).count(),
            "renewals_due": universities.filter(
                is_example=False, paid_until__lt=timezone.localdate() + datetime.timedelta(days=30)
            ).count(),
            "new_enquiries": Enquiry.objects.filter(status=Enquiry.Status.NEW).count(),
            "database": "up to date" if not pending else f"{len(pending)} migrations waiting",
            "cname_target": settings.PLATFORM_CNAME_TARGET, "public_ips": settings.PLATFORM_PUBLIC_IPS,
            "platform_domains": list(
                Domain.objects.filter(tenant__schema_name=get_public_schema_name()).values_list("domain", flat=True)
            ),
        })


class OnboardSerializer(serializers.Serializer):
    """What the console asks to onboard a university."""

    name = serializers.CharField(max_length=200)
    short_name = serializers.CharField(max_length=30)
    domain = serializers.CharField(max_length=253)
    admin_email = serializers.EmailField()
    admin_first_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    admin_last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    google_workspace_domain = serializers.CharField(max_length=253, required=False, allow_blank=True)
    plan = serializers.ChoiceField(choices=[p for p, _ in PLANS], default="standard")
    paid_until = serializers.DateField(required=False, allow_null=True)
    enquiry = serializers.IntegerField(required=False, allow_null=True)


class UniversitiesView(APIView):
    """``GET/POST /api/platform/universities/`` - list, or onboard a new university."""

    permission_classes = [IsOperator]

    def get(self, request):
        """List every university."""
        return Response([_university(u) for u in _universities()])

    def post(self, request):
        """Create the university, its first administrator, and say what DNS record to add."""
        data = OnboardSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        schema = base = services.schema_from_name(values["short_name"])
        n = 2
        while University.objects.filter(schema_name=schema).exists():
            schema, n = f"{base}{n}", n + 1
        google = values.get("google_workspace_domain") or ""
        university, admin, password = services.provision_university(
            name=values["name"].strip(), short_name=values["short_name"].strip(), schema_name=schema,
            domain=values["domain"], admin_email=values["admin_email"],
            admin_first_name=values.get("admin_first_name", ""), admin_last_name=values.get("admin_last_name", ""),
            google_workspace_domain=services.clean_domain(google) if google else "",
            admin_password=None, always_password=True,
        )
        university.plan = values["plan"]
        university.paid_until = values.get("paid_until")
        university.save(update_fields=["plan", "paid_until"])
        if values.get("enquiry"):
            Enquiry.objects.filter(pk=values["enquiry"]).update(status=Enquiry.Status.WON, university=university)
        return Response({
            "university": _university(university, detail=True),
            "admin": {"email": admin.email, "one_time_password": password},
        }, status=201)


class UniversityView(APIView):
    """``GET/PATCH /api/platform/universities/<id>/`` - one university; pause or resume it."""

    permission_classes = [IsOperator]

    def get(self, request, pk):
        """Return the university with its DNS records."""
        return Response(_university(get_object_or_404(_universities(), pk=pk), detail=True))

    def patch(self, request, pk):
        """Change the name, short name, plan, paid-until date, Google domain or active status."""
        university = get_object_or_404(_universities(), pk=pk)
        if "is_active" in request.data:
            services.set_active(university, bool(request.data["is_active"]))
        changed = []
        for key in ("name", "short_name"):
            if key in request.data and str(request.data[key]).strip():
                setattr(university, key, str(request.data[key]).strip()[:200 if key == "name" else 30])
                changed.append(key)
        if "listed" in request.data:
            university.listed = bool(request.data["listed"])
            changed.append("listed")
        if request.data.get("plan") in {p for p, _ in PLANS}:
            university.plan = request.data["plan"]
            changed.append("plan")
        if "paid_until" in request.data:
            university.paid_until = serializers.DateField(allow_null=True).to_internal_value(
                request.data["paid_until"]) if request.data["paid_until"] else None
            changed.append("paid_until")
        if "google_workspace_domain" in request.data:
            google = request.data["google_workspace_domain"] or ""
            university.google_workspace_domain = services.clean_domain(google) if google else ""
            changed.append("google_workspace_domain")
        if changed:
            university.save(update_fields=changed)
        return Response(_university(university, detail=True))


class DomainsView(APIView):
    """``POST /api/platform/universities/<id>/domains/`` - add an address."""

    permission_classes = [IsOperator]

    def post(self, request, pk):
        """Route a new domain to the university."""
        university = get_object_or_404(_universities(), pk=pk)
        services.add_domain(university, request.data.get("domain", ""), bool(request.data.get("make_primary")))
        return Response(_university(university, detail=True), status=201)


class DomainView(APIView):
    """``DELETE /api/platform/domains/<id>/`` - remove an address; ``GET .../check/`` - check its DNS."""

    permission_classes = [IsOperator]
    check = False

    def get(self, request, pk):
        """Check whether the domain already points at this installation."""
        domain = get_object_or_404(Domain.objects.exclude(tenant__schema_name=get_public_schema_name()), pk=pk)
        return Response({"domain": domain.domain, **services.check_domain(domain.domain)})

    def delete(self, request, pk):
        """Remove the domain (a university keeps at least one)."""
        domain = get_object_or_404(Domain.objects.exclude(tenant__schema_name=get_public_schema_name()), pk=pk)
        university = domain.tenant
        services.remove_domain(domain)
        return Response(_university(university, detail=True))


# --- Internal ---------------------------------------------------------------


class TlsAllowedView(APIView):
    """``GET /internal/tls-allowed/?domain=...`` - say whether the web server may get a certificate.

    Caddy asks this before requesting a certificate on demand, so certificates are
    only issued for addresses that belong to a university or to the platform.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        """Answer 200 for a known domain, 404 otherwise."""
        known = Domain.objects.filter(domain=(request.query_params.get("domain") or "").lower()).exists()
        return Response({"allowed": known}, status=200 if known else 404)


class AdminSerializer(serializers.Serializer):
    """A new University Administrator, added by the platform team."""

    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    signin = serializers.ChoiceField(choices=["password", "google"], default="password")


class AdminsView(APIView):
    """``GET/POST /api/platform/universities/<id>/admins/`` - a university's administrators."""

    permission_classes = [IsOperator]

    def get(self, request, pk):
        """List the university's administrators."""
        university = get_object_or_404(_universities(), pk=pk)
        return Response(services.list_admins(university))

    def post(self, request, pk):
        """Create an administrator with a one-time password, or Google Workspace sign-in."""
        university = get_object_or_404(_universities(), pk=pk)
        data = AdminSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        user, password = services.add_admin(
            university, values["email"], values.get("first_name", ""), values.get("last_name", ""),
            google=values["signin"] == "google",
        )
        return Response({"email": user.email, "one_time_password": password}, status=201)


class AdminResetView(APIView):
    """``POST /api/platform/universities/<id>/admins/<user>/reset/`` - a new one-time password."""

    permission_classes = [IsOperator]

    def post(self, request, pk, user_id):
        """Reset the administrator's password and return the one-time password once."""
        university = get_object_or_404(_universities(), pk=pk)
        user, password = services.reset_admin_password(university, user_id)
        return Response({"email": user.email, "one_time_password": password})


# --- Enquiries from the product's home page -------------------------------------------------------------------


class EnquirySerializer(serializers.ModelSerializer):
    """A request for a demonstration or quote."""

    class Meta:
        """The visitor fills in the contact and needs; the team sets the status."""

        model = Enquiry
        fields = ("id", "name", "email", "phone", "institution", "website", "students", "plan", "deployment",
                  "message", "status", "university", "created_at")
        read_only_fields = ("status", "university", "created_at")


class EnquiryView(APIView):
    """``POST /api/enquiries/`` (anyone, on the platform's address) - ask for a demo or a quote."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "enquiry"

    def post(self, request):
        """Store the enquiry for the platform team."""
        data = EnquirySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        data.save()
        return Response({"detail": "Thank you. Our team will contact you within two working days."}, status=201)


class EnquiriesView(APIView):
    """``GET /api/platform/enquiries/`` and ``PATCH .../<id>/`` - follow up enquiries."""

    permission_classes = [IsOperator]

    def get(self, request, pk=None):
        """List enquiries, newest first."""
        return Response(EnquirySerializer(Enquiry.objects.all(), many=True).data)

    def patch(self, request, pk=None):
        """Change an enquiry's status."""
        enquiry = get_object_or_404(Enquiry, pk=pk)
        status = request.data.get("status")
        if status not in Enquiry.Status.values:
            return Response({"detail": "Unknown status.", "code": "bad_status"}, status=400)
        enquiry.status = status
        enquiry.save(update_fields=["status"])
        return Response(EnquirySerializer(enquiry).data)
