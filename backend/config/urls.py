"""URL routes served on a university's own address (tenant schema)."""

from django.urls import include, path

from config.public_urls import health
from universities.views import SiteView

urlpatterns = [
    path("health/", health),
    path("api/site/", SiteView.as_view()),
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
    path("api/", include("onboarding.urls")),
]
