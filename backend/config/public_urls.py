"""URL routes served on the platform's own address (public schema).

The Platform Console (``/api/platform/``), the on-premise install screen's API,
the Django admin and the health check live here.
"""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import path

from accounts.views import RefreshView
from universities import views


def health(request):
    """Return a trivial liveness response."""
    from django.conf import settings

    return JsonResponse({"status": "ok", "mode": settings.DEPLOYMENT_MODE, "version": settings.APP_VERSION})


urlpatterns = [
    path("health/", health),
    path("internal/tls-allowed/", views.TlsAllowedView.as_view()),
    path("admin/", admin.site.urls),
    path("api/site/", views.SiteView.as_view()),
    path("api/install/", views.InstallView.as_view()),
    path("api/enquiries/", views.EnquiryView.as_view()),
    path("api/platform/enquiries/", views.EnquiriesView.as_view()),
    path("api/platform/enquiries/<int:pk>/", views.EnquiriesView.as_view()),
    path("api/auth/login/", views.OperatorLoginView.as_view()),
    path("api/auth/refresh/", RefreshView.as_view()),
    path("api/me/", views.OperatorMeView.as_view()),
    path("api/platform/overview/", views.OverviewView.as_view()),
    path("api/platform/universities/", views.UniversitiesView.as_view()),
    path("api/platform/universities/<int:pk>/", views.UniversityView.as_view()),
    path("api/platform/universities/<int:pk>/domains/", views.DomainsView.as_view()),
    path("api/platform/universities/<int:pk>/admins/", views.AdminsView.as_view()),
    path("api/platform/universities/<int:pk>/admins/<int:user_id>/reset/", views.AdminResetView.as_view()),
    path("api/platform/domains/<int:pk>/", views.DomainView.as_view()),
    path("api/platform/domains/<int:pk>/check/", views.DomainView.as_view()),
]
