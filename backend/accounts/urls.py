"""Routes for authentication and user administration."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("users", views.UserViewSet, basename="user")

urlpatterns = [
    path("auth/login/", views.LoginView.as_view()),
    path("auth/google/", views.GoogleLoginView.as_view()),
    path("auth/refresh/", views.RefreshView.as_view()),
    path("auth/change-password/", views.ChangePasswordView.as_view()),
    path("me/", views.MeView.as_view()),
    path("", include(router.urls)),
]
