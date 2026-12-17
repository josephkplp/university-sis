"""Routes for clearance, document requests and verification."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("clearance-items", views.ClearanceItemViewSet)
router.register("document-requests", views.DocumentRequestViewSet)

urlpatterns = [
    path("me/clearance/", views.MyClearanceView.as_view()),
    path("me/document-requests/", views.MyDocumentRequestsView.as_view()),
    path("me/documents/", views.MyDocumentsView.as_view()),
    path("documents/preview/", views.DocumentPreviewView.as_view()),
    path("me/results-statement/", views.MyResultsStatementView.as_view()),
    path("clearance/", views.StudentClearanceView.as_view()),
    path("clearance/set/", views.SetClearanceView.as_view()),
    path("documents/<int:pk>/revoke/", views.RevokeDocumentView.as_view()),
    path("verify/<str:code>/", views.VerifyView.as_view()),
    path("", include(router.urls)),
]
