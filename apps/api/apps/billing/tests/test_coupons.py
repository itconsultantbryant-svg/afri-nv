from __future__ import annotations

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.billing.domain.exceptions import CouponInvalidError
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.billing.infrastructure.models import Coupon, Invoice, Subscription
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


def _workspace(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(user.id, CreateOrganizationDTO(name=slug, slug=slug))
    return user, org


@pytest.mark.django_db
@pytest.mark.unit
def test_full_coupon_clears_subscription() -> None:
    user, org = _workspace("coupon-full@novixa.ai", "coupon-full")
    service = get_billing_service()
    service.create_coupon({"code": "launch100", "percent_off": 100})

    result = service.redeem_coupon(user.id, org.id, "launch100", "business")

    assert result["fully_covered"] is True
    assert result["amount_due_cents"] == 0
    sub = Subscription.objects.get(organization_id=org.id, status=Subscription.Status.ACTIVE)
    assert sub.plan.code == "business"
    assert sub.payment_method == "coupon"
    invoice = Invoice.objects.get(pk=result["invoice_id"])
    assert invoice.amount_cents == 0
    assert invoice.payment_provider == "coupon"
    assert Coupon.objects.get(code="LAUNCH100").times_redeemed == 1


@pytest.mark.django_db
@pytest.mark.unit
def test_partial_coupon_returns_amount_due() -> None:
    user, org = _workspace("coupon-partial@novixa.ai", "coupon-partial")
    service = get_billing_service()
    service.create_coupon({"code": "half", "percent_off": 50})

    result = service.redeem_coupon(user.id, org.id, "half", "solo")

    assert result["fully_covered"] is False
    assert result["discount_cents"] == 950
    assert result["amount_due_cents"] == 950
    assert not Subscription.objects.filter(organization_id=org.id).exists()


@pytest.mark.django_db
@pytest.mark.unit
def test_inactive_or_expired_coupon_rejected() -> None:
    user, org = _workspace("coupon-invalid@novixa.ai", "coupon-invalid")
    service = get_billing_service()
    coupon = service.create_coupon({"code": "off", "amount_off": 100})
    service.set_coupon_active(coupon["id"], False)

    with pytest.raises(CouponInvalidError):
        service.redeem_coupon(user.id, org.id, "off", "solo")

    service.set_coupon_active(coupon["id"], True)
    Coupon.objects.filter(code="OFF").update(times_redeemed=5, max_redemptions=5)
    with pytest.raises(CouponInvalidError):
        service.redeem_coupon(user.id, org.id, "off", "solo")


@pytest.mark.django_db
@pytest.mark.unit
def test_duplicate_coupon_code_rejected() -> None:
    from apps.core.domain.exceptions import ValidationError

    service = get_billing_service()
    service.create_coupon({"code": "dupe", "percent_off": 10})

    with pytest.raises(ValidationError):
        service.create_coupon({"code": "DUPE", "percent_off": 20})
