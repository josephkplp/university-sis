"""Routes for roles and assignments."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("roles", views.RoleViewSet)
router.register("role-assignments", views.RoleAssignmentViewSet)

urlpatterns = [
    path("permissions/", views.PermissionCatalogView.as_view()),
    path("", include(router.urls)),
]
