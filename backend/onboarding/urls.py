"""Routes for the setup wizard."""

from django.urls import path

from . import views

urlpatterns = [
    path("setup/", views.SetupView.as_view()),
    path("setup/steps/<slug:key>/", views.SetupStepView.as_view()),
    path("setup/finish/", views.SetupFinishView.as_view()),
    path("setup/reopen/", views.SetupFinishView.as_view(reopen=True)),
    path("setup/dns/", views.SetupDnsView.as_view()),
]
