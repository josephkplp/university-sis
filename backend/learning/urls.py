"""Routes for learning resources, assignments and the student's work view."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("resources", views.ResourceViewSet)
router.register("assignments", views.AssignmentViewSet)

urlpatterns = [
    path("me/work/", views.MyWorkView.as_view()),
    path("submissions/<int:pk>/mark/", views.MarkSubmissionView.as_view()),
    path("", include(router.urls)),
]
