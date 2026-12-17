from __future__ import annotations

import pytest
from django.test import override_settings

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.core.domain.exceptions import ValidationError
from apps.email.infrastructure.dependencies import get_email_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


def _workspace(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(user.id, CreateOrganizationDTO(name=slug, slug=slug))
    return user, org


@pytest.mark.django_db
@override_settings(GOOGLE_CALENDAR_CLIENT_ID="", GOOGLE_CALENDAR_CLIENT_SECRET="")
def test_gmail_connect_reports_missing_configuration() -> None:
    user, org = _workspace("gmail-stub@novixa.ai", "gmail-stub")

    result = get_email_service().connect_gmail(user.id, org.id)

    assert result["stub"] is True
    assert result["oauth_url"] == ""


@pytest.mark.django_db
@override_settings(
    GOOGLE_CALENDAR_CLIENT_ID="client-id.apps.googleusercontent.com",
    GOOGLE_CALENDAR_CLIENT_SECRET="secret",
    FRONTEND_URL="https://www.novixaai.site",
)
def test_gmail_connect_builds_google_url() -> None:
    user, org = _workspace("gmail-url@novixa.ai", "gmail-url")

    result = get_email_service().connect_gmail(user.id, org.id)

    assert result["stub"] is False
    url = result["oauth_url"]
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert "gmail.readonly" in url
    assert "gmail.send" in url
    assert "redirect_uri=https%3A%2F%2Fwww.novixaai.site%2Fcalendar%2Fcallback" in url
    assert url.endswith("%3Agmail")


@pytest.mark.django_db
def test_gmail_send_requires_connection() -> None:
    user, org = _workspace("gmail-send@novixa.ai", "gmail-send")

    with pytest.raises(ValidationError):
        get_email_service().send(
            user.id, org.id, {"to": "a@example.com", "subject": "Hi", "body": "Hello"}
        )
