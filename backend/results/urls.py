"""Routes for grading, marks entry and transcripts."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("grade-bands", views.GradeBandViewSet)
router.register("degree-classes", views.DegreeClassViewSet)
router.register("results", views.ResultViewSet)

urlpatterns = [
    path("registrations/<int:pk>/marks/", views.EnterMarksView.as_view()),
    path("students/<int:pk>/transcript/", views.StudentTranscriptView.as_view()),
    path("me/results/", views.MyResultsView.as_view()),
    path("me/transcript/", views.MyTranscriptView.as_view()),
    path("", include(router.urls)),
]
