"""URL routes served on a university's own domain (tenant schema)."""

from django.urls import include, path

urlpatterns = [
    path("api/", include("accounts.urls")),
    path("api/", include("core.urls")),
    path("api/", include("access.urls")),
    path("api/", include("academics.urls")),
    path("api/", include("courses.urls")),
    path("api/", include("results.urls")),
    path("api/", include("fees.urls")),
    path("api/", include("approvals.urls")),
    path("api/", include("automation.urls")),
    path("api/", include("learning.urls")),
    path("api/", include("credentials.urls")),
    path("api/", include("support.urls")),
]
