from __future__ import annotations

from django.urls import path

from apps.billing.interfaces.api.views import (
    AttachCardView,
    CancelSubscriptionView,
    CheckoutView,
    CouponRedeemView,
    CouponValidateView,
    DodoWebhookView,
    InvoiceDocumentView,
    InvoiceListView,
    ManualPaymentInstructionsView,
    ManualPaymentListCreateView,
    ManualPaymentSubmitView,
    OnlinePaymentCreateView,
    OnlinePaymentStatusView,
    PlanListView,
    PortalView,
    PublicCatalogView,
    ReactivateSubscriptionView,
    RefundView,
    StartTrialView,
    SubscriptionView,
    UpdatePaymentMethodView,
    UsageLimitsView,
    UsageView,
    WinlibWebhookView,
)

app_name = "billing"

urlpatterns = [
    path("catalog/", PublicCatalogView.as_view(), name="public-catalog"),
    path("plans/", PlanListView.as_view(), name="plans"),
    path("start-trial/", StartTrialView.as_view(), name="start-trial"),
    path("subscription/", SubscriptionView.as_view(), name="subscription"),
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("attach-card/", AttachCardView.as_view(), name="attach-card"),
    path("update-payment-method/", UpdatePaymentMethodView.as_view(), name="update-payment-method"),
    path("cancel-subscription/", CancelSubscriptionView.as_view(), name="cancel-subscription"),
    path(
        "reactivate-subscription/",
        ReactivateSubscriptionView.as_view(),
        name="reactivate-subscription",
    ),
    path("portal/", PortalView.as_view(), name="portal"),
    path("invoices/", InvoiceListView.as_view(), name="invoices"),
    path(
        "invoices/<uuid:invoice_id>/<str:kind>/",
        InvoiceDocumentView.as_view(),
        name="invoice-document",
    ),
    path("coupons/validate/", CouponValidateView.as_view(), name="coupon-validate"),
    path("coupons/redeem/", CouponRedeemView.as_view(), name="coupon-redeem"),
    path("refunds/", RefundView.as_view(), name="refunds"),
    path("usage/", UsageView.as_view(), name="usage"),
    path("usage/limits/", UsageLimitsView.as_view(), name="usage-limits"),
    path("webhooks/dodo/", DodoWebhookView.as_view(), name="dodo-webhook"),
    path("webhooks/winlib/", WinlibWebhookView.as_view(), name="winlib-webhook"),
    path("payments/", OnlinePaymentCreateView.as_view(), name="online-payments"),
    path(
        "payments/<uuid:intent_id>/",
        OnlinePaymentStatusView.as_view(),
        name="online-payment-status",
    ),
    path(
        "manual-payments/instructions/",
        ManualPaymentInstructionsView.as_view(),
        name="manual-instructions",
    ),
    path("manual-payments/", ManualPaymentListCreateView.as_view(), name="manual-payments"),
    path(
        "manual-payments/<uuid:request_id>/submit/",
        ManualPaymentSubmitView.as_view(),
        name="manual-payment-submit",
    ),
]
