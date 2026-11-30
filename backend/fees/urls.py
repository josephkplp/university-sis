"""Routes for fees, invoices and payments."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("fee-categories", views.FeeCategoryViewSet)
router.register("fee-structures", views.FeeStructureViewSet)
router.register("invoices", views.InvoiceViewSet)

urlpatterns = [
    path("me/invoices/", views.MyInvoicesView.as_view()),
    path("", include(router.urls)),
]
