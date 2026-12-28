from __future__ import annotations

from rest_framework import serializers


class PlanSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    code = serializers.CharField()
    name = serializers.CharField()
    amount_cents = serializers.IntegerField()
    currency = serializers.CharField()
    interval = serializers.CharField()
    trial_days = serializers.IntegerField()
    features = serializers.DictField()
    is_active = serializers.BooleanField()


class SubscriptionSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    plan_id = serializers.UUIDField()
    plan_code = serializers.CharField()
    status = serializers.CharField()
    dodo_subscription_id = serializers.CharField()
    current_period_start = serializers.DateTimeField(allow_null=True)
    current_period_end = serializers.DateTimeField(allow_null=True)
    cancel_at_period_end = serializers.BooleanField()
    trial_end = serializers.DateTimeField(allow_null=True)
    created_at = serializers.DateTimeField()
    payment_method = serializers.CharField(required=False, allow_blank=True)
    card_last4 = serializers.CharField(required=False, allow_blank=True)
    card_brand = serializers.CharField(required=False, allow_blank=True)
    auto_charge = serializers.BooleanField(required=False)
    trial_days_left = serializers.IntegerField(required=False)
    is_trial_expired = serializers.BooleanField(required=False)
    plan_name = serializers.CharField(required=False, allow_blank=True)
    plan_interval = serializers.CharField(required=False, allow_blank=True)
    amount_cents = serializers.IntegerField(required=False)
    grace_period_ends_at = serializers.DateTimeField(required=False, allow_null=True)
    renewal_attempts = serializers.IntegerField(required=False)
    last_renewal_error = serializers.CharField(required=False, allow_blank=True)


class CheckoutSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    plan_code = serializers.CharField()
    coupon = serializers.CharField(required=False, allow_blank=True)


class StartTrialSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    plan_code = serializers.CharField()


class AttachCardSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    payment_method_ref = serializers.CharField(max_length=255)
    card_last4 = serializers.CharField(required=False, allow_blank=True, max_length=4, default="")
    card_brand = serializers.CharField(required=False, allow_blank=True, max_length=32, default="")
    plan_code = serializers.CharField(required=False, allow_blank=True, default="")


class PortalSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()


class InvoiceSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    subscription_id = serializers.UUIDField(allow_null=True)
    number = serializers.CharField()
    amount_cents = serializers.IntegerField()
    tax_cents = serializers.IntegerField()
    status = serializers.CharField()
    hosted_url = serializers.CharField()
    pdf_url = serializers.CharField()
    issued_at = serializers.DateTimeField(allow_null=True)
    paid_at = serializers.DateTimeField(allow_null=True)
    receipt_number = serializers.CharField(allow_blank=True)
    receipt_url = serializers.CharField(allow_blank=True)
    payment_provider = serializers.CharField(allow_blank=True)
    payment_reference = serializers.CharField(allow_blank=True)
    emailed_to = serializers.EmailField(allow_blank=True)
    emailed_at = serializers.DateTimeField(allow_null=True)


class CouponValidateSerializer(serializers.Serializer):
    code = serializers.CharField()


class RefundSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    invoice_id = serializers.UUIDField()
    amount_cents = serializers.IntegerField(required=False)


class UsageSerializer(serializers.Serializer):
    metric = serializers.CharField()
    quantity = serializers.IntegerField()
    period_start = serializers.DateTimeField()
    period_end = serializers.DateTimeField()


class ManualPaymentCreateSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    plan_code = serializers.CharField()
    provider = serializers.ChoiceField(choices=["mtn_momo", "orange_money"])
    payer_phone = serializers.CharField(required=False, allow_blank=True, default="")
    payer_name = serializers.CharField(required=False, allow_blank=True, default="")
    transaction_id = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ManualPaymentSubmitSerializer(serializers.Serializer):
    payer_phone = serializers.CharField()
    payer_name = serializers.CharField(required=False, allow_blank=True, default="")
    transaction_id = serializers.CharField()
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ManualPaymentRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class OnlinePaymentCreateSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    plan_code = serializers.CharField()
    method = serializers.ChoiceField(choices=["mtn_momo", "orange_money", "card"])
    phone = serializers.CharField(required=False, allow_blank=True, default="", max_length=32)


class UsageLimitUpdateSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    daily_limit = serializers.IntegerField(min_value=0)


class AdminCouponCreateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=64)
    percent_off = serializers.IntegerField(required=False, min_value=1, max_value=100)
    amount_off = serializers.IntegerField(required=False, min_value=1)
    valid_until = serializers.DateTimeField(required=False, allow_null=True)
    max_redemptions = serializers.IntegerField(required=False, allow_null=True, min_value=1)


class AdminCouponUpdateSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()


class CouponRedeemSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    code = serializers.CharField(max_length=64)
    plan_code = serializers.CharField(max_length=64)


class UpdatePaymentMethodSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    payment_method_ref = serializers.CharField(max_length=255)
    card_last4 = serializers.CharField(required=False, allow_blank=True, max_length=4, default="")
    card_brand = serializers.CharField(required=False, allow_blank=True, max_length=32, default="")


class CancelSubscriptionSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()


class ReactivateSubscriptionSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
