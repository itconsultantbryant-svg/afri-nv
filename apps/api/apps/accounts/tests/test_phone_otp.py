from __future__ import annotations

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.application.phone import normalize_liberian_phone
from apps.accounts.domain.exceptions import InvalidOTPError, SMSDeliveryError
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import PhoneOTP, User
from apps.core.domain.exceptions import ValidationError
from infrastructure.external.winlib import WinlibError


class FakeSMSClient:
    is_configured = True

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def send_sms(self, **kwargs) -> dict:
        self.sent.append(kwargs)
        return {"status": "accepted", "id": "sms_test_1"}


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def sms(monkeypatch: pytest.MonkeyPatch) -> FakeSMSClient:
    fake = FakeSMSClient()
    monkeypatch.setattr("apps.accounts.application.services.WinlibClient", lambda: fake)
    monkeypatch.setattr("apps.accounts.application.services.secrets.randbelow", lambda _n: 123456)
    return fake


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0775551234", "231775551234"),
        ("+231 77 555 1234", "231775551234"),
        ("231775551234", "231775551234"),
        ("775551234", "231775551234"),
    ],
)
def test_normalize_liberian_phone(value: str, expected: str) -> None:
    assert normalize_liberian_phone(value) == expected


def test_invalid_phone_rejected() -> None:
    with pytest.raises(ValidationError):
        normalize_liberian_phone("12345")


@pytest.mark.django_db
def test_otp_creates_account_and_tokens(sms: FakeSMSClient) -> None:
    service = get_auth_service()
    result = service.request_phone_otp("0775551234", full_name="Mariam Doe")

    assert result["sent"] is True
    assert "231775551234" not in result["phone"]  # masked in responses
    assert sms.sent[0]["destination"] == "231775551234"
    assert "123456" in sms.sent[0]["message"]

    user, tokens, created = service.verify_phone_otp("0775551234", "123456")

    assert created is True
    assert user.phone == "231775551234"
    assert user.first_name == "Mariam"
    assert user.last_name == "Doe"
    assert user.email == "231775551234@phone.novixa.ai"
    assert tokens.access and tokens.refresh
    assert User.objects.filter(phone="231775551234").count() == 1
    assert PhoneOTP.objects.filter(phone="231775551234", consumed_at__isnull=False).exists()


@pytest.mark.django_db
def test_wrong_code_counts_attempts(sms: FakeSMSClient) -> None:
    service = get_auth_service()
    service.request_phone_otp("0775551234")

    with pytest.raises(InvalidOTPError):
        service.verify_phone_otp("0775551234", "000000")

    otp = PhoneOTP.objects.filter(phone="231775551234").first()
    assert otp is not None
    assert otp.attempts == 1
    assert otp.consumed_at is None


@pytest.mark.django_db
def test_expired_code_rejected(sms: FakeSMSClient) -> None:
    service = get_auth_service()
    service.request_phone_otp("0775551234")
    PhoneOTP.objects.filter(phone="231775551234").update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )

    with pytest.raises(InvalidOTPError):
        service.verify_phone_otp("0775551234", "123456")


@pytest.mark.django_db
def test_resend_cooldown(sms: FakeSMSClient) -> None:
    service = get_auth_service()
    service.request_phone_otp("0775551234")

    with pytest.raises(ValidationError):
        service.request_phone_otp("0775551234")


@pytest.mark.django_db
def test_sms_failure_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    class FailingClient:
        is_configured = True

        def send_sms(self, **_kwargs):
            raise WinlibError("gateway down")

    monkeypatch.setattr("apps.accounts.application.services.WinlibClient", lambda: FailingClient())
    service = get_auth_service()

    with pytest.raises(SMSDeliveryError):
        service.request_phone_otp("0775551234")

    assert PhoneOTP.objects.filter(phone="231775551234", consumed_at__isnull=False).exists()


@pytest.mark.django_db
def test_otp_api_flow(sms: FakeSMSClient) -> None:
    client = APIClient()

    request = client.post(
        "/api/v1/auth/phone/request-otp/",
        {"phone": "0775551234", "full_name": "Test User"},
        format="json",
    )
    assert request.status_code == 202

    verify = client.post(
        "/api/v1/auth/phone/verify-otp/",
        {"phone": "0775551234", "code": "123456"},
        format="json",
    )
    assert verify.status_code == 201
    body = verify.json()
    assert body["tokens"]["access"]
    assert body["organization"]["id"]
    assert body["is_new_user"] is True


@pytest.mark.django_db
def test_otp_login_existing_account(sms: FakeSMSClient) -> None:
    service = get_auth_service()
    service.request_phone_otp("0775551234")
    service.verify_phone_otp("0775551234", "123456")
    cache.clear()

    service.request_phone_otp("0775551234")
    _user, _tokens, created = service.verify_phone_otp("0775551234", "123456")

    assert created is False
    assert User.objects.filter(phone="231775551234").count() == 1
