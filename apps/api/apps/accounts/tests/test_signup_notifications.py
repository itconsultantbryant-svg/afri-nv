from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.accounts.application.notifications import (
    build_signup_message,
    notify_admin_new_user,
)


class FakeSMSClient:
    is_configured = True
    sent: list[dict] = []

    def send_sms(self, **kwargs) -> dict:
        FakeSMSClient.sent.append(kwargs)
        return {"status": "accepted", "id": "sms_signup_1"}


def test_signup_message_fits_one_sms_segment() -> None:
    message = build_signup_message(
        name="A Rather Long Full Name That Keeps Going",
        organization="A Very Long Organization Name For Testing Limits",
        subscription="Business",
        when="2026-12-16 14:05",
    )

    assert len(message) <= 160
    assert message.startswith("New Novixa signup:")
    assert "Org:" in message
    assert "Plan:" in message
    assert message.endswith("UTC")


@pytest.mark.django_db
def test_notify_admin_sends_to_normalized_number(monkeypatch: pytest.MonkeyPatch, settings) -> None:
    FakeSMSClient.sent = []
    settings.ADMIN_NOTIFICATION_PHONE = "0775592486"
    monkeypatch.setattr(
        "apps.accounts.application.notifications.WinlibClient", lambda: FakeSMSClient()
    )

    notify_admin_new_user(name="Jane Doe", organization="Acme", subscription="Solo")

    assert len(FakeSMSClient.sent) == 1
    assert FakeSMSClient.sent[0]["destination"] == "231775592486"
    assert "Jane Doe" in FakeSMSClient.sent[0]["message"]
    assert "Acme" in FakeSMSClient.sent[0]["message"]


@pytest.mark.django_db
def test_register_triggers_admin_sms(
    monkeypatch: pytest.MonkeyPatch, django_capture_on_commit_callbacks, settings
) -> None:
    FakeSMSClient.sent = []
    settings.ADMIN_NOTIFICATION_PHONE = "0775592486"
    monkeypatch.setattr(
        "apps.accounts.application.notifications.WinlibClient", lambda: FakeSMSClient()
    )

    with django_capture_on_commit_callbacks(execute=True):
        response = APIClient().post(
            "/api/v1/auth/register/",
            {
                "email": "signup-sms@novixa.ai",
                "password": "securepass123",
                "first_name": "Jane",
                "last_name": "Doe",
                "organization_name": "Acme Workspace",
            },
            format="json",
        )

    assert response.status_code == 201
    assert len(FakeSMSClient.sent) == 1
    message = FakeSMSClient.sent[0]["message"]
    assert "Jane Doe" in message
    assert "Acme Workspace" in message
