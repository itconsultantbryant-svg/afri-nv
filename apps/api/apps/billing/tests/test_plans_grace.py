"""Annual plans, grace periods, and renewal job tests."""

from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.billing.infrastructure.models import (
    PaymentIntent,
    Plan,
    Subscription,
)
from apps.dashboard.infrastructure.models import Notification
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from infrastructure.external.winlib import WinlibPayment


class FakeWinlib:
    is_configured = True

    def __init__(self, status: str = "queued") -> None:
        self.status = status
        self.created: list[dict] = []

    def create_payment(self, **kwargs) -> WinlibPayment:
        self.created.append(kwargs)
        return WinlibPayment(
            id=f"pay_{uuid4().hex[:8]}",
            status=self.status,
            provider=kwargs["provider"],
            amount=kwargs["amount_cents"],
            currency=kwargs["currency"],
            external_id=kwargs["external_id"],
            raw={"id": "pay_renewal", "status": self.status},
        )

    def get_payment(self, payment_id: str) -> WinlibPayment:
        return WinlibPayment(
            id=payment_id,
            status=self.status,
            provider="mtn",
            amount=19000,
            currency="USD",
            external_id="NOVIXA-REN",
            raw={"id": payment_id, "status": self.status},
        )


def _workspace(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(user.id, CreateOrganizationDTO(name=slug, slug=slug))
    return user, org


def _active_sub(user, org, plan_code: str, **kwargs) -> Subscription:
    service = get_billing_service()
    service.seed_plans()
    plan = Plan.objects.get(code=plan_code)
    now = timezone.now()
    return Subscription.objects.create(
        organization_id=org.id,
        plan=plan,
        status=Subscription.Status.ACTIVE,
        current_period_start=now - timedelta(days=30),
        current_period_end=now - timedelta(seconds=1),
        last_charged_at=now - timedelta(days=30),
        payment_method=kwargs.pop("payment_method", "none"),
        auto_charge=kwargs.pop("auto_charge", False),
        **kwargs,
    )


@pytest.mark.django_db
@pytest.mark.unit
def test_annual_plans_are_seeded_and_public() -> None:
    service = get_billing_service()
    service.seed_plans()
    plans = {p.code: p for p in service.list_plans()}
    assert plans["solo"].interval == "month"
    assert plans["solo"].amount_cents == 1900
    assert plans["solo_annual"].interval == "year"
    assert plans["solo_annual"].amount_cents == 19000
    assert plans["business_annual"].amount_cents == 49000
    assert plans["agency_annual"].amount_cents == 99000

    catalog = service.public_catalog()
    catalog_codes = {p["code"] for p in catalog["plans"]}
    assert {"solo", "solo_annual", "business", "business_annual", "agency", "agency_annual"} <= catalog_codes
    assert "starter" not in catalog_codes
    annual = next(p for p in catalog["plans"] if p["code"] == "business_annual")
    assert annual["interval"] == "year"
    assert annual["amount_cents"] == 49000


@pytest.mark.django_db
@pytest.mark.unit
def test_full_coupon_annual_plan_covers_full_year() -> None:
    user, org = _workspace("annual-coupon@novixa.ai", "annual-coupon")
    service = get_billing_service()
    service.create_coupon({"code": "annual100", "percent_off": 100})

    result = service.redeem_coupon(user.id, org.id, "annual100", "business_annual")

    assert result["fully_covered"] is True
    assert result["plan_code"] == "business_annual"
    assert result["amount_due_cents"] == 0
    sub = Subscription.objects.get(organization_id=org.id, status=Subscription.Status.ACTIVE)
    assert sub.plan.code == "business_annual"
    assert sub.plan.interval == "year"
    remaining = sub.current_period_end - timezone.now()
    assert timedelta(days=364) < remaining <= timedelta(days=366)


@pytest.mark.django_db
@pytest.mark.unit
def test_approved_mobile_payment_for_annual_plan_sets_year_period() -> None:
    user, org = _workspace("annual-mobile@novixa.ai", "annual-mobile")
    service = get_billing_service()
    payment = service.create_manual_payment(
        user.id,
        organization_id=org.id,
        plan_code="agency_annual",
        provider="orange_money",
        payer_phone="0771234567",
        transaction_id="ANNUAL-TXN-1",
    )
    service.approve_manual_payment(user.id, payment["id"])
    sub = service.get_subscription(user.id, org.id)
    assert sub is not None
    assert sub.plan_code == "agency_annual"
    assert sub.plan_interval == "year"
    remaining = sub.current_period_end - timezone.now()
    assert timedelta(days=364) < remaining <= timedelta(days=366)


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(BILLING_GRACE_PERIOD_DAYS=7)
def test_manual_renewal_moves_past_due_then_grace_expires_to_cancelled() -> None:
    user, org = _workspace("grace-manual@novixa.ai", "grace-manual")
    service = get_billing_service()
    sub = _active_sub(user, org, "solo", auto_charge=False)

    result = service.renew_due_subscriptions()
    assert result["past_due"] == 1
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.PAST_DUE
    assert sub.grace_period_ends_at is not None
    grace = sub.grace_period_ends_at - timezone.now()
    assert timedelta(days=6) < grace <= timedelta(days=7)
    assert sub.last_renewal_error
    assert Notification.objects.filter(
        organization_id=org.id, title__contains="renewal needs attention"
    ).exists()

    # During grace the subscription still counts as an entitlement.
    from apps.organizations.interfaces.api.views import _bootstrap_payload

    payload = _bootstrap_payload(user.id, org.id)
    assert payload["entitlement_active"] is True
    assert payload["subscription_status"] == "past_due"

    # Once the grace window elapses the subscription is cancelled and access ends.
    Subscription.objects.filter(pk=sub.pk).update(
        grace_period_ends_at=timezone.now() - timedelta(minutes=1)
    )
    result = service.renew_due_subscriptions()
    assert result["cancelled"] == 1
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.CANCELLED
    assert Notification.objects.filter(
        organization_id=org.id, title__contains="cancelled after grace period"
    ).exists()
    payload = _bootstrap_payload(user.id, org.id)
    assert payload["entitlement_active"] is False


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(BILLING_GRACE_PERIOD_DAYS=7)
def test_winlib_renewal_creates_real_intent_and_pending_grace_then_activates() -> None:
    user, org = _workspace("grace-winlib@novixa.ai", "grace-winlib")
    service = get_billing_service()
    fake = FakeWinlib(status="queued")
    service._winlib = fake
    sub = _active_sub(
        user, org, "business_annual", auto_charge=True, payment_method="mtn_momo",
        payment_method_ref="pay_prev",
    )
    PaymentIntent.objects.create(
        organization_id=org.id,
        plan=sub.plan,
        method=PaymentIntent.Method.MTN_MOMO,
        amount_cents=49000,
        currency="USD",
        reference="NOVIXA-PREV",
        payer_phone="0881031901",
        status=PaymentIntent.Status.SUCCEEDED,
        paid_at=timezone.now() - timedelta(days=30),
    )

    result = service.renew_due_subscriptions()
    assert result["payment_pending"] == 1
    intent = PaymentIntent.objects.get(purpose=PaymentIntent.Purpose.RENEWAL)
    assert intent.amount_cents == 49000
    assert intent.payer_phone == "0881031901"
    assert intent.status == PaymentIntent.Status.QUEUED
    assert fake.created[0]["amount_cents"] == 49000
    assert fake.created[0]["provider"] == "mtn"
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.PAST_DUE
    assert sub.grace_period_ends_at is not None
    assert sub.renewal_attempts == 1

    # Provider confirms payment; the next run activates and extends for a year.
    fake.status = "succeeded"
    result = service.renew_due_subscriptions()
    assert result["renewed"] == 1
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.ACTIVE
    assert sub.grace_period_ends_at is None
    assert sub.auto_charge is True
    remaining = sub.current_period_end - timezone.now()
    assert timedelta(days=364) < remaining <= timedelta(days=366)


@pytest.mark.django_db
@pytest.mark.unit
def test_renewal_without_winlib_or_payment_method_fails_honestly(monkeypatch) -> None:
    user, org = _workspace("grace-offline@novixa.ai", "grace-offline")
    service = get_billing_service()
    fake = FakeWinlib()
    fake.is_configured = False
    service._winlib = fake
    sub = _active_sub(user, org, "solo", auto_charge=True, payment_method="card")

    result = service.renew_due_subscriptions()

    assert result["past_due"] == 1
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.PAST_DUE
    assert not PaymentIntent.objects.filter(
        organization_id=org.id, purpose=PaymentIntent.Purpose.RENEWAL
    ).exists()


@pytest.mark.django_db
@pytest.mark.unit
def test_cancel_at_period_end_subscription_is_cancelled_without_grace() -> None:
    user, org = _workspace("grace-cancel@novixa.ai", "grace-cancel")
    service = get_billing_service()
    sub = _active_sub(user, org, "solo", auto_charge=False, cancel_at_period_end=True)

    result = service.renew_due_subscriptions()
    assert result["cancelled"] == 1
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.CANCELLED
