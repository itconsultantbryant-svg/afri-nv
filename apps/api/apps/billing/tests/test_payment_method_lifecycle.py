"""Payment-method lifecycle: update, cancel-at-period-end, reactivate,
and automatic Winlib charge when a trial expires."""

from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.billing.infrastructure.models import PaymentIntent, Plan, Subscription
from apps.core.domain.exceptions import ValidationError
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from infrastructure.external.winlib import WinlibPayment


class FakeWinlib:
    is_configured = True

    def __init__(self, status: str = "succeeded") -> None:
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
            raw={"id": "pay_trial", "status": self.status},
        )

    def get_payment(self, payment_id: str) -> WinlibPayment:
        return WinlibPayment(
            id=payment_id,
            status=self.status,
            provider="mtn",
            amount=1900,
            currency="USD",
            external_id="NOVIXA-REN",
            raw={"id": payment_id, "status": self.status},
        )


def _workspace(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(user.id, CreateOrganizationDTO(name=slug, slug=slug))
    return user, org


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(TRIAL_REQUIRES_CARD=False)
def test_cardless_trial_then_mobile_money_update_enables_auto_charge() -> None:
    user, org = _workspace("lifecycle-trial@novixa.ai", "lifecycle-trial")
    service = get_billing_service()

    result = service.start_trial(user.id, org.id, "solo")
    assert result["card_required"] is False
    sub = service.get_subscription(user.id, org.id)
    assert sub is not None
    assert sub.status == "trialing"
    assert sub.payment_method == "none"
    assert sub.auto_charge is False

    updated = service.update_payment_method(
        user.id, org.id, payment_method_ref="mtn_momo:0888123456"
    )
    assert updated.payment_method == "mtn_momo"
    assert updated.auto_charge is True


@pytest.mark.django_db
@pytest.mark.unit
def test_update_payment_method_rejects_bare_phone() -> None:
    user, org = _workspace("lifecycle-bare@novixa.ai", "lifecycle-bare")
    service = get_billing_service()
    service.seed_plans()
    plan = Plan.objects.get(code="solo")
    now = timezone.now()
    Subscription.objects.create(
        organization_id=org.id,
        plan=plan,
        status=Subscription.Status.TRIALING,
        current_period_start=now,
        current_period_end=now + timedelta(days=30),
        trial_end=now + timedelta(days=30),
        payment_method="none",
    )
    with pytest.raises(ValidationError):
        service.update_payment_method(user.id, org.id, payment_method_ref="0888123456")


@pytest.mark.django_db
@pytest.mark.unit
def test_cancel_schedules_at_period_end_and_reactivate_undoes_it() -> None:
    user, org = _workspace("lifecycle-cancel@novixa.ai", "lifecycle-cancel")
    service = get_billing_service()
    service.seed_plans()
    plan = Plan.objects.get(code="solo")
    now = timezone.now()
    sub = Subscription.objects.create(
        organization_id=org.id,
        plan=plan,
        status=Subscription.Status.ACTIVE,
        current_period_start=now - timedelta(days=10),
        current_period_end=now + timedelta(days=20),
        payment_method="mtn_momo",
        payment_method_ref="mtn_momo:0888123456",
        auto_charge=True,
    )

    result = service.cancel_subscription(user.id, org.id)
    assert result["cancel_at_period_end"] is True
    assert result["status"] == "active"  # access continues until period end
    sub.refresh_from_db()
    assert sub.cancel_at_period_end is True
    assert sub.status == Subscription.Status.ACTIVE

    reactivated = service.reactivate_subscription(user.id, org.id)
    assert reactivated["cancel_at_period_end"] is False
    sub.refresh_from_db()
    assert sub.cancel_at_period_end is False

    # Nothing scheduled to undo now — honest error instead of a fake extension.
    with pytest.raises(ValidationError):
        service.reactivate_subscription(user.id, org.id)


@pytest.mark.django_db
@pytest.mark.unit
def test_expired_trial_auto_charges_winlib_mobile_money() -> None:
    _user, org = _workspace("lifecycle-expired@novixa.ai", "lifecycle-expired")
    service = get_billing_service()
    service._winlib = FakeWinlib(status="succeeded")
    service.seed_plans()
    plan = Plan.objects.get(code="solo")
    now = timezone.now()
    sub = Subscription.objects.create(
        organization_id=org.id,
        plan=plan,
        status=Subscription.Status.TRIALING,
        current_period_start=now - timedelta(days=31),
        current_period_end=now - timedelta(days=1),
        trial_end=now - timedelta(days=1),
        payment_method="mtn_momo",
        payment_method_ref="mtn_momo:0888123456",
        auto_charge=True,
    )

    result = service.charge_expired_trials()

    assert result["charged"] == 1
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.ACTIVE
    assert sub.trial_end is None
    intent = PaymentIntent.objects.get(purpose=PaymentIntent.Purpose.RENEWAL)
    assert intent.payer_phone == "0888123456"
    assert intent.amount_cents == 1900


@pytest.mark.django_db
@pytest.mark.unit
def test_expired_trial_with_cancel_flag_is_cancelled_not_charged() -> None:
    _user, org = _workspace("lifecycle-expcancel@novixa.ai", "lifecycle-expcancel")
    service = get_billing_service()
    fake = FakeWinlib(status="succeeded")
    service._winlib = fake
    service.seed_plans()
    plan = Plan.objects.get(code="solo")
    now = timezone.now()
    sub = Subscription.objects.create(
        organization_id=org.id,
        plan=plan,
        status=Subscription.Status.TRIALING,
        current_period_start=now - timedelta(days=31),
        current_period_end=now - timedelta(days=1),
        trial_end=now - timedelta(days=1),
        payment_method="mtn_momo",
        payment_method_ref="mtn_momo:0888123456",
        auto_charge=True,
        cancel_at_period_end=True,
    )

    result = service.charge_expired_trials()

    assert result["cancelled"] == 1
    assert result["charged"] == 0
    assert fake.created == []
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.CANCELLED
