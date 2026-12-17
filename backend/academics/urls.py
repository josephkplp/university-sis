"""Routes for the org tree, programmes, people and admissions."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("org-levels", views.OrgLevelViewSet)
router.register("org-units", views.OrgUnitViewSet)
router.register("programmes", views.ProgrammeViewSet)
router.register("semesters", views.SemesterViewSet)
router.register("staff", views.StaffViewSet)
router.register("students", views.StudentViewSet)
router.register("applications", views.ApplicationViewSet)

urlpatterns = [
    path("channel/applications/", views.ExternalApplicationView.as_view()),
    path("channel/applications/<str:reference>/", views.ExternalApplicationView.as_view()),
    path("me/offer/", views.MyOfferView.as_view()),
    path("me/student/", views.MyStudentView.as_view()),
    path("me/student/programme-change/", views.MyProgrammeChangeView.as_view()),
    path("me/student/confirm-biodata/", views.ConfirmBiodataView.as_view()),
    path("", include(router.urls)),
]
