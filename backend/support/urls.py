"""Routes for the help desk."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("tickets", views.TicketViewSet)

urlpatterns = [
    path("me/tickets/", views.MyTicketsView.as_view()),
    path("me/tickets/<int:pk>/reply/", views.MyTicketReplyView.as_view()),
    path("", include(router.urls)),
]
