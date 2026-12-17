"""Routes for courses, offerings, timetable and registrations."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("courses", views.CourseViewSet)
router.register("curriculum", views.CurriculumViewSet)
router.register("offerings", views.OfferingViewSet)
router.register("timetable-slots", views.TimetableSlotViewSet)
router.register("registrations", views.RegistrationViewSet)

urlpatterns = [
    path("me/registrations/", views.MyRegistrationsView.as_view()),
    path("coordination/assign/", views.AssignCoursesView.as_view()),
    path("me/progress/", views.MyProgressView.as_view()),
    path("coordination/progress/", views.CoordinationProgressView.as_view()),
    path("coordination/curriculum/", views.UploadModulesView.as_view()),
    path("coordination/propose/", views.ProposeCoursesView.as_view()),
    path("coordination/options/", views.CoordinationOptionsView.as_view()),
    path("", include(router.urls)),
]
