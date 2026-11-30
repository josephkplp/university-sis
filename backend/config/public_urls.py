"""URL routes served on the platform's public domain (public schema)."""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import path


def health(request):
    """Return a trivial liveness response for the platform domain."""
    return JsonResponse({"status": "ok", "scope": "platform"})


urlpatterns = [
    path("health/", health),
    path("admin/", admin.site.urls),
]
