"""Routes for settings and notifications."""

from django.urls import path

from . import views

urlpatterns = [
    path("settings/", views.SettingsView.as_view()),
    path("modules/", views.ModulesView.as_view()),
    path("me/notifications/", views.NotificationsView.as_view()),
    path("me/notifications/<int:pk>/read/", views.NotificationReadView.as_view()),
]
