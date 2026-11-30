"""Routes for automation."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("automation-rules", views.RuleViewSet)
router.register("automation-logs", views.LogViewSet)

urlpatterns = [
    path("automation-catalogue/", views.CatalogueView.as_view()),
    path("", include(router.urls)),
]
