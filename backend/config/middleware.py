"""Choosing the university (tenant) for each request.

The order of the rules:

1. ``X-University`` header, only when ``ALLOW_TENANT_HEADER`` is on. Used by the
   free demo hosting and local development, where one API address serves every
   university. The reserved key ``platform`` opens the Platform Console.
2. The web address (hostname). This is the normal case: each university uses
   its own domain, e.g. ``sis.niu.ac.ug``, and the platform team uses theirs.
3. On-premise only: an address that matches no domain opens the installation's
   single university, or the first-run install screen while none exists yet.
   A university's ICT team can therefore use any name or IP for the server.

Tokens are bound to a tenant (see ``accounts.authentication``), so choosing a
university one way or another never lets one university read another's data.
"""

from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.urls import set_urlconf
from django_tenants.middleware.main import TenantMainMiddleware
from django_tenants.utils import get_public_schema_name

PLATFORM_KEY = "platform"
# Served by the platform whatever the address: container health checks and the
# web server's certificate question come from inside the server, by IP or service name.
PLATFORM_PATHS = ("/health/", "/internal/")


class TenantHeaderMiddleware(TenantMainMiddleware):
    """Route by header (when allowed), then by hostname, then by deployment mode."""

    def hostname_from_request(self, request):
        """Return the domain to look up: the header value if allowed, else the host."""
        override = request.headers.get("X-University", "").strip().lower()
        if override and getattr(settings, "ALLOW_TENANT_HEADER", False):
            return override
        return super().hostname_from_request(request)

    def get_tenant(self, domain_model, hostname):
        """Find the tenant for ``hostname``, applying the platform key and the on-premise fallback."""
        tenant_model = domain_model._meta.get_field("tenant").related_model
        if hostname == PLATFORM_KEY and getattr(settings, "ALLOW_TENANT_HEADER", False):
            return tenant_model.objects.get(schema_name=get_public_schema_name())
        try:
            return super().get_tenant(domain_model, hostname)
        except domain_model.DoesNotExist:
            if settings.DEPLOYMENT_MODE != "onprem":
                raise
            universities = tenant_model.objects.exclude(schema_name=get_public_schema_name())
            if universities.count() == 1:
                return universities.get()
            if not universities.exists():
                public = tenant_model.objects.filter(schema_name=get_public_schema_name()).first()
                if public:
                    return public
            raise

    def no_tenant_found(self, request, hostname):
        """Answer an address that belongs to no university with a clear JSON 404."""
        return JsonResponse(
            {"detail": "No university uses this address yet.", "code": "unknown_address"}, status=404
        )

    def process_request(self, request):
        """Select the schema, then stop requests to a suspended university."""
        if request.path.startswith(PLATFORM_PATHS):
            connection.set_schema_to_public()
            request.urlconf = settings.PUBLIC_SCHEMA_URLCONF
            set_urlconf(request.urlconf)
            return None
        response = super().process_request(request)
        if response is not None:
            return response
        tenant = getattr(request, "tenant", None)
        if tenant is not None and tenant.schema_name != get_public_schema_name() and not tenant.is_active:
            connection.set_schema_to_public()
            return JsonResponse(
                {
                    "detail": "This university's account is paused. Please contact the university's ICT office.",
                    "code": "university_suspended",
                },
                status=403,
            )
        return None


class ModuleGateMiddleware:
    """Answer ``module_disabled`` for API paths that belong to a module the university has switched off.

    Placed after the tenant is chosen. The platform's own addresses and the
    public verification page are never gated.
    """

    def __init__(self, get_response):
        """Keep the next handler."""
        self.get_response = get_response

    def __call__(self, request):
        """Block a disabled module's API, otherwise pass the request on."""
        path = request.path
        if path.startswith("/api/") and getattr(connection, "schema_name", "") != get_public_schema_name():
            from core.modules import enabled_modules, module_for_path

            module = module_for_path(path[len("/api/"):])
            if module and module not in enabled_modules():
                return JsonResponse(
                    {"detail": "This part of the system is not switched on for your university.", "code": "module_disabled"},
                    status=404,
                )
        return self.get_response(request)
