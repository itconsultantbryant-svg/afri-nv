"""Accounts API tests."""

from __future__ import annotations

import pytest
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.infrastructure.models import SocialAccount


@pytest.mark.django_db
@pytest.mark.integration
def test_register_login_me_flow() -> None:
    client = APIClient()

    register_resp = client.post(
        reverse("accounts:register"),
        {
            "email": "bob@novixa.ai",
            "password": "securepass123",
            "first_name": "Bob",
            "last_name": "Builder",
        },
        format="json",
    )
    assert register_resp.status_code == status.HTTP_201_CREATED
    assert "tokens" in register_resp.data
    access = register_resp.data["tokens"]["access"]

    login_resp = client.post(
        reverse("accounts:login"),
        {"email": "bob@novixa.ai", "password": "securepass123"},
        format="json",
    )
    assert login_resp.status_code == status.HTTP_200_OK

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me_resp = client.get(reverse("accounts:me"))
    assert me_resp.status_code == status.HTTP_200_OK
    assert me_resp.data["email"] == "bob@novixa.ai"


def _google_claims(**overrides):
    claims = {
        "iss": "https://accounts.google.com",
        "sub": "google-subject-123",
        "email": "grace@example.com",
        "email_verified": True,
        "given_name": "Grace",
        "family_name": "Owner",
        "nonce": "test-nonce",
    }
    claims.update(overrides)
    return claims


@pytest.mark.django_db
@pytest.mark.integration
def test_google_social_login_creates_then_reuses_user(monkeypatch) -> None:
    def fake_verify(token, request, audience):
        assert audience == "google-client-id"
        return _google_claims()

    monkeypatch.setattr(
        "apps.accounts.application.services.google_id_token.verify_oauth2_token",
        fake_verify,
    )
    client = APIClient()
    payload = {"id_token": "google-token", "nonce": "test-nonce"}

    with override_settings(
        GOOGLE_OAUTH_CLIENT_ID="google-client-id",
        GOOGLE_OAUTH_CLIENT_IDS=["google-client-id"],
    ):
        first = client.post(reverse("accounts:social-google"), payload, format="json")
        assert first.status_code == status.HTTP_201_CREATED
        assert first.data["is_new_user"] is True
        assert first.data["user"]["email"] == "grace@example.com"
        assert first.data["organization"]["id"]
        first_user_id = first.data["user"]["id"]

        second = client.post(reverse("accounts:social-google"), payload, format="json")
        assert second.status_code == status.HTTP_200_OK
        assert second.data["is_new_user"] is False
        assert second.data["user"]["id"] == first_user_id

    assert SocialAccount.objects.filter(
        provider="google", provider_subject="google-subject-123"
    ).exists()


@pytest.mark.django_db
@pytest.mark.integration
def test_google_social_login_links_existing_verified_email(monkeypatch) -> None:
    client = APIClient()
    register = client.post(
        reverse("accounts:register"),
        {
            "email": "owner@example.com",
            "password": "securepass123",
            "first_name": "Existing",
            "last_name": "Owner",
        },
        format="json",
    )
    assert register.status_code == status.HTTP_201_CREATED
    existing_user_id = register.data["user"]["id"]

    monkeypatch.setattr(
        "apps.accounts.application.services.google_id_token.verify_oauth2_token",
        lambda token, request, audience: _google_claims(
            sub="google-subject-owner",
            email="owner@example.com",
            given_name="Google",
            family_name="Name",
            nonce="owner-nonce",
        ),
    )
    with override_settings(
        GOOGLE_OAUTH_CLIENT_ID="google-client-id",
        GOOGLE_OAUTH_CLIENT_IDS=["google-client-id"],
    ):
        response = client.post(
            reverse("accounts:social-google"),
            {"id_token": "google-token", "nonce": "owner-nonce"},
            format="json",
        )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["user"]["id"] == existing_user_id
    assert SocialAccount.objects.filter(
        provider="google", provider_subject="google-subject-owner"
    ).exists()


@pytest.mark.django_db
@pytest.mark.integration
def test_google_social_login_requires_configuration() -> None:
    client = APIClient()
    with override_settings(GOOGLE_OAUTH_CLIENT_ID="", GOOGLE_OAUTH_CLIENT_IDS=[]):
        response = client.post(
            reverse("accounts:social-google"),
            {"id_token": "google-token"},
            format="json",
        )
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.data["error"]["code"] == "oauth_not_configured"
