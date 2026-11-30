"""Tenant selection for hosting setups that have a single public hostname.

In production each university would have its own domain
(``mak.example.com``). On free hosting there is one API hostname, so the
browser app sends the university's key in an ``X-University`` header instead.
Tokens are bound to a tenant (see ``accounts.authentication``), so choosing a
university this way never lets one university read another's data.
"""

from django.conf import settings
from django_tenants.middleware.main import TenantMainMiddleware


class TenantHeaderMiddleware(TenantMainMiddleware):
    """Route by ``X-University`` when enabled, otherwise by hostname."""

    def hostname_from_request(self, request):
        """Return the domain to look up: the header value if allowed, else the host."""
        override = request.headers.get("X-University", "").strip().lower()
        if override and getattr(settings, "ALLOW_TENANT_HEADER", False):
            return override
        return super().hostname_from_request(request)
