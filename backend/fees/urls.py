"""Routes for fees, invoices and payments."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("fee-categories", views.FeeCategoryViewSet)
router.register("fee-structures", views.FeeStructureViewSet)
router.register("invoices", views.InvoiceViewSet)
router.register("payment-channels", views.ChannelViewSet)

urlpatterns = [
    path("me/invoices/", views.MyInvoicesView.as_view()),
    path("me/invoices/<int:pk>/prn/", views.GeneratePrnView.as_view()),
    path("me/invoices/<int:pk>/plan/", views.ChoosePlanView.as_view()),
    path("me/prn/<str:prn>/sandbox-pay/", views.SandboxPayView.as_view()),
    path("me/payment-info/", views.MyPaymentInfoView.as_view()),
    path("payments/by-prn/", views.PrnPaymentView.as_view()),
    path("payments/prn/<str:prn>/", views.PrnLookupView.as_view()),
    path("channel/prn/<str:prn>/", views.ChannelPrnView.as_view()),
    path("channel/payments/", views.ChannelPaymentView.as_view()),
    path("", include(router.urls)),
]
