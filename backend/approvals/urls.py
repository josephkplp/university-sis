"""Routes for approvals."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("approval-flows", views.FlowViewSet)
router.register("approval-requests", views.RequestViewSet, basename="approvalrequest")

urlpatterns = [
    path("approval-actions/", views.ActionListView.as_view()),
    path("", include(router.urls)),
]
