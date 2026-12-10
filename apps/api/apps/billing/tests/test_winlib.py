from __future__ import annotations

import hashlib
import hmac
import json
import time

import pytest
from django.test import override_settings

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.billing.infrastructure.models import Invoice, PaymentIntent, Subscription
from apps.core.domain.exceptions import PermissionDeniedError
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Organization
from infrastructure.external.winlib import WinlibClient, WinlibPayment

SECRET = "whsec_test_secret"


class FakeWinlib:
    is_configured = True

    def __init__(self, status: str = "queued") -> None:
        self.status = status
        self.created: list[dict] = []

    def create_payment(self, **kwargs) -> WinlibPayment:
        self.created.append(kwargs)
        return WinlibPayment(
            id="pay_test123",
            status=self.status,
            provider=kwargs["provider"],
            amount=kwargs["amount_cents"],
            currency=kwargs["currency"],
            external_id=kwargs["external_id"],
            raw={"id": "pay_test123", "status": self.status},
        )

    def get_payment(self, payment_id: str) -> WinlibPayment:
        return WinlibPayment(
            id=payment_id,
            status=self.status,
            provider="mtn",
            amount=1900,
            currency="USD",
            external_id="NOVIXA-TEST",
            raw={"id": payment_id, "status": self.status},
        )


def _workspace(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(user.id, CreateOrganizationDTO(name=slug, slug=slug))
    return user, org


def _signed(payload: dict, *, secret: str = SECRET, timestamp: int | None = None):
    raw = json.dumps(payload, separators=(",", ":")).encode()
    stamp = str(timestamp if timestamp is not None else int(time.time()))
    signature = hmac.new(secret.encode(), stamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
    return raw, stamp, signature


@pytest.mark.django_db
@pytest.mark.unit
def test_initiate_online_payment_creates_winlib_intent() -> None:
    user, org = _workspace("winlib-pay@novixa.ai", "winlib-pay")
    service = get_billing_service()
    fake = FakeWinlib()
    service._winlib = fake

    result = service.initiate_online_payment(
        user.id, org.id, "solo", method="mtn_momo", phone="0888123456"
    )

    assert result["status"] == "queued"
    assert result["provider_payment_id"] == "pay_test123"
    assert result["plan_code"] == "solo"
    assert fake.created[0]["provider"] == "mtn"
    assert fake.created[0]["amount_cents"] == 1900
    assert fake.created[0]["currency"] == "USD"
    assert fake.created[0]["phone"] == "0888123456"
    assert fake.created[0]["idempotency_key"] == result["reference"]


@pytest.mark.django_db
@pytest.mark.unit
def test_webhook_success_activates_subscription_once() -> None:
    user, org = _workspace("winlib-hook@novixa.ai", "winlib-hook")
    service = get_billing_service()
    service._winlib = FakeWinlib()
    intent = service.initiate_online_payment(
        user.id, org.id, "business", method="orange_money", phone="0777123456"
    )

    payload = {
        "id": "pay_test123",
        "event": "collection.succeeded",
        "environment": "test",
        "provider": "orange",
        "amount": 4900,
        "currency": "USD",
        "status": "succeeded",
    }
    raw, stamp, signature = _signed(payload)

    with override_settings(WINLIB_WEBHOOK_SECRET=SECRET):
        result = service.handle_winlib_webhook(
            payload, raw_payload=raw, timestamp=stamp, signature=signature
        )
        # Duplicate delivery must not double-charge or double-issue.
        service.handle_winlib_webhook(
            payload, raw_payload=raw, timestamp=stamp, signature=signature
        )

    assert result["received"] is True
    intent_row = PaymentIntent.objects.get(pk=intent["id"])
    assert intent_row.status == "succeeded"
    assert intent_row.invoice_id is not None

    sub = Subscription.objects.get(organization_id=org.id, status="active")
    assert sub.plan.code == "business"
    assert sub.payment_method == "orange_money"
    assert Invoice.objects.filter(subscription=sub).count() == 1
    assert Organization.objects.get(pk=org.id).plan == "pro"


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(WINLIB_WEBHOOK_SECRET=SECRET)
def test_webhook_rejects_invalid_signature() -> None:
    payload = {"id": "pay_test123", "event": "collection.succeeded"}
    raw, stamp, _ = _signed(payload)

    with pytest.raises(PermissionDeniedError):
        get_billing_service().handle_winlib_webhook(
            payload, raw_payload=raw, timestamp=stamp, signature="deadbeef"
        )


def test_webhook_signature_rejects_stale_timestamp() -> None:
    payload = {"id": "pay_test123"}
    raw, stamp, signature = _signed(payload, timestamp=int(time.time()) - 3600)

    assert WinlibClient.verify_webhook_signature(raw, stamp, signature, secret=SECRET) is False
    fresh_raw, fresh_stamp, fresh_signature = _signed(payload)
    assert (
        WinlibClient.verify_webhook_signature(
            fresh_raw, fresh_stamp, fresh_signature, secret=SECRET
        )
        is True
    )


@pytest.mark.django_db
@pytest.mark.unit
def test_status_polling_refreshes_and_activates() -> None:
    user, org = _workspace("winlib-poll@novixa.ai", "winlib-poll")
    service = get_billing_service()
    fake = FakeWinlib(status="pending")
    service._winlib = fake
    intent = service.initiate_online_payment(
        user.id, org.id, "agency", method="mtn_momo", phone="0888123456"
    )

    fake.status = "succeeded"
    result = service.online_payment_status(user.id, org.id, intent["id"])

    assert result["status"] == "succeeded"
    assert result["invoice_id"] is not None
    assert Subscription.objects.filter(
        organization_id=org.id, status="active", plan__code="agency"
    ).exists()


@pytest.mark.django_db
@pytest.mark.unit
def test_mobile_money_requires_phone() -> None:
    from apps.core.domain.exceptions import ValidationError

    user, org = _workspace("winlib-phone@novixa.ai", "winlib-phone")
    service = get_billing_service()
    service._winlib = FakeWinlib()

    with pytest.raises(ValidationError):
        service.initiate_online_payment(user.id, org.id, "solo", method="mtn_momo", phone="")


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(WINLIB_WEBHOOK_SECRET=SECRET)
def test_webhook_endpoint_accepts_signed_body() -> None:
    from rest_framework.test import APIClient

    payload = {"id": "pay_endpoint", "event": "collection.failed", "status": "failed"}
    raw, stamp, signature = _signed(payload)

    response = APIClient().post(
        "/api/v1/billing/webhooks/winlib/",
        data=raw,
        content_type="application/json",
        HTTP_X_WINLIB_TIMESTAMP=stamp,
        HTTP_X_WINLIB_SIGNATURE=signature,
        HTTP_X_WINLIB_DELIVERY="dlv_test",
    )

    assert response.status_code == 200
    assert response.json()["received"] is True
