"""Meta/WhatsApp OAuth, manual connect, live publish, and setup metadata tests."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import pytest
from django.conf import settings
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.core.domain.exceptions import ValidationError
from apps.marketing.application.setup_service import SetupRequestService
from apps.marketing.infrastructure.dependencies import get_marketing_service
from apps.marketing.infrastructure.models import SetupRequest, SocialConnection
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from infrastructure.external.meta_graph import MetaGraphClient
from infrastructure.security.crypto import decrypt_value, encrypt_value


def _actor_and_org(email: str = "meta@novixa.ai", slug: str = "meta-org"):
    auth = get_auth_service()
    user, _tokens = auth.register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Meta Org", slug=slug)
    )
    return user, org


@pytest.mark.django_db
@pytest.mark.unit
def test_meta_status_and_start_unconfigured(settings) -> None:
    settings.META_APP_ID = ""
    settings.META_APP_SECRET = ""
    user, org = _actor_and_org("meta-unconf@novixa.ai", "meta-unconf")
    service = get_marketing_service()

    status = service.meta_oauth_status(user.id, org.id)
    assert status["configured"] is False
    assert status["missing"] == ["META_APP_ID", "META_APP_SECRET"]
    assert "not configured" in status["message"]

    started = service.meta_oauth_start(user.id, org.id)
    assert started["configured"] is False
    assert started["oauth_url"] == ""


@pytest.mark.django_db
@pytest.mark.unit
def test_meta_oauth_start_and_callback_connect_assets(settings, monkeypatch) -> None:
    settings.META_APP_ID = "app-123"
    settings.META_APP_SECRET = "secret-456"
    settings.FRONTEND_URL = "https://www.novixaai.site"
    settings.META_OAUTH_REDIRECT_URI = ""
    user, org = _actor_and_org("meta-oauth@novixa.ai", "meta-oauth")
    service = get_marketing_service()

    status = service.meta_oauth_status(user.id, org.id)
    assert status["configured"] is True
    assert status["redirect_uri"] == "https://www.novixaai.site/marketing/callback"

    started = service.meta_oauth_start(user.id, org.id)
    assert started["configured"] is True
    parsed = urlparse(started["oauth_url"])
    assert parsed.netloc == "www.facebook.com"
    assert parsed.path == "/v27.0/dialog/oauth"
    query = parse_qs(parsed.query)
    assert query["client_id"] == ["app-123"]
    assert query["redirect_uri"] == ["https://www.novixaai.site/marketing/callback"]
    assert query["response_type"] == ["code"]
    state = query["state"][0]
    assert "pages_manage_posts" in query["scope"][0]

    def fake_exchange(self, code, *, redirect_uri=None):
        assert code == "auth-code"
        assert redirect_uri == "https://www.novixaai.site/marketing/callback"
        return {"access_token": "short-user-token", "expires_in": 3600}

    monkeypatch.setattr(MetaGraphClient, "exchange_code", fake_exchange)
    monkeypatch.setattr(
        MetaGraphClient,
        "exchange_long_lived_token",
        lambda self, token: {"access_token": "long-user-token", "expires_in": 5184000},
    )
    monkeypatch.setattr(
        MetaGraphClient,
        "discover_assets",
        lambda self, token: {
            "assets": [
                {
                    "platform": "facebook",
                    "account_id": "page-1",
                    "account_name": "Novixa Page",
                    "access_token": "page-token-1",
                    "metadata": {"page_id": "page-1"},
                },
                {
                    "platform": "instagram",
                    "account_id": "ig-1",
                    "account_name": "novixa_ig",
                    "access_token": "page-token-1",
                    "metadata": {"page_id": "page-1", "ig_user_id": "ig-1"},
                },
                {
                    "platform": "whatsapp",
                    "account_id": "phone-1",
                    "account_name": "Novixa WhatsApp",
                    "access_token": "long-user-token",
                    "metadata": {"waba_id": "waba-1", "phone_number_id": "phone-1"},
                },
            ],
            "warnings": [],
        },
    )

    result = service.meta_oauth_callback(user.id, {"code": "auth-code", "state": state})
    assert result["connected_count"] == 3
    assert "Connected 3 Meta assets." in result["message"]
    assert result["long_lived_token"] is True
    assert {c["platform"] for c in result["connections"]} == {
        "facebook",
        "instagram",
        "whatsapp",
    }
    for connection in result["connections"]:
        assert "access_token" not in connection

    fb = SocialConnection.objects.get(organization_id=org.id, platform="facebook")
    assert fb.access_token != "page-token-1"
    assert decrypt_value(fb.access_token) == "page-token-1"
    assert fb.metadata["source"] == "meta_oauth"
    assert fb.metadata["live_graph"] is True
    assert fb.metadata["long_lived_token"] is True

    wa = SocialConnection.objects.get(organization_id=org.id, platform="whatsapp")
    assert decrypt_value(wa.access_token) == "long-user-token"
    assert wa.metadata["phone_number_id"] == "phone-1"


@pytest.mark.django_db
@pytest.mark.unit
def test_meta_callback_rejects_tampered_state_and_wrong_user(settings) -> None:
    settings.META_APP_ID = "app-123"
    settings.META_APP_SECRET = "secret-456"
    user, org = _actor_and_org("meta-state@novixa.ai", "meta-state")
    other, _other_org = _actor_and_org("meta-other@novixa.ai", "meta-other")
    service = get_marketing_service()

    with pytest.raises(ValidationError):
        service.meta_oauth_callback(user.id, {"code": "x", "state": "not-a-valid-state"})

    started = service.meta_oauth_start(user.id, org.id)
    state = parse_qs(urlparse(started["oauth_url"]).query)["state"][0]
    with pytest.raises(ValidationError):
        service.meta_oauth_callback(other.id, {"code": "x", "state": state})


@pytest.mark.django_db
@pytest.mark.unit
def test_manual_connect_rejects_placeholder_and_unverified(monkeypatch) -> None:
    user, org = _actor_and_org("meta-manual@novixa.ai", "meta-manual")
    service = get_marketing_service()

    with pytest.raises(ValidationError):
        service.connect_social(
            user.id,
            org.id,
            {
                "platform": "facebook",
                "account_id": "page-1",
                "access_token": "tok_123456",
            },
        )
    with pytest.raises(ValidationError):
        service.connect_social(
            user.id,
            org.id,
            {
                "platform": "linkedin",
                "account_id": "li-1",
                "access_token": "real-token",
            },
        )

    monkeypatch.setattr(
        MetaGraphClient,
        "verify_asset",
        lambda self, platform, account_id, token=None: {"ok": False, "error": "Invalid OAuth"},
    )
    with pytest.raises(ValidationError):
        service.connect_social(
            user.id,
            org.id,
            {
                "platform": "facebook",
                "account_id": "page-1",
                "access_token": "real-token",
            },
        )
    assert not SocialConnection.objects.filter(organization_id=org.id).exists()

    monkeypatch.setattr(
        MetaGraphClient,
        "verify_asset",
        lambda self, platform, account_id, token=None: {
            "ok": True,
            "account_name": "Verified Page",
        },
    )
    connected = service.connect_social(
        user.id,
        org.id,
        {
            "platform": "facebook",
            "account_id": "page-1",
            "access_token": "real-token",
        },
    )
    assert connected["verified"] is True
    conn = SocialConnection.objects.get(organization_id=org.id, platform="facebook")
    assert conn.access_token != "real-token"
    assert decrypt_value(conn.access_token) == "real-token"
    assert conn.metadata["source"] == "manual_token"


@pytest.mark.django_db
@pytest.mark.unit
def test_publish_never_simulates_success_without_connection() -> None:
    user, org = _actor_and_org("meta-publish-none@novixa.ai", "meta-publish-none")
    service = get_marketing_service()

    post = service.publish_social_post(
        user.id,
        org.id,
        {"content": "Hello", "platforms": ["facebook", "whatsapp"], "include_whatsapp": True},
    )
    assert post["status"] == "failed"
    assert post["published_at"] is None
    for platform in ("facebook", "whatsapp"):
        result = post["results"][platform]
        assert result["ok"] is False
        assert result["error"] == "not_connected"
        assert "simulated" not in result


@pytest.mark.django_db
@pytest.mark.unit
def test_publish_live_success_and_honest_failure(monkeypatch) -> None:
    user, org = _actor_and_org("meta-publish@novixa.ai", "meta-publish")
    service = get_marketing_service()
    SocialConnection.objects.create(
        organization_id=org.id,
        platform="facebook",
        account_name="Novixa Page",
        account_id="page-1",
        access_token=encrypt_value("real-page-token"),
        status=SocialConnection.Status.CONNECTED,
    )
    SocialConnection.objects.create(
        organization_id=org.id,
        platform="whatsapp",
        account_name="Novixa WhatsApp",
        account_id="phone-1",
        access_token=encrypt_value("real-wa-token"),
        status=SocialConnection.Status.CONNECTED,
    )

    captured: dict[str, dict] = {}

    def fake_fb(self, *, page_id, message, access_token=None):
        captured["fb"] = {"page_id": page_id, "token": access_token}
        return {"ok": True, "external_id": "page_post_123"}

    def fake_wa(self, *, phone_number_id, to, body, access_token=None):
        captured["wa"] = {"phone_id": phone_number_id, "to": to, "token": access_token}
        return {"ok": True, "external_id": "wamid.abc"}

    monkeypatch.setattr(MetaGraphClient, "publish_page_post", fake_fb)
    monkeypatch.setattr(MetaGraphClient, "send_whatsapp_text", fake_wa)

    post = service.publish_social_post(
        user.id,
        org.id,
        {
            "content": "Live update",
            "platforms": ["facebook"],
            "include_whatsapp": True,
            "whatsapp_to": "+231770000000",
        },
    )
    assert post["status"] == "published"
    assert post["published_at"] is not None
    fb_account = post["results"]["facebook"]["accounts"][0]
    assert fb_account["ok"] is True
    assert fb_account["external_id"] == "page_post_123"
    assert fb_account["live_graph"] is True
    assert post["results"]["whatsapp"]["accounts"][0]["external_id"] == "wamid.abc"
    assert captured["fb"] == {"page_id": "page-1", "token": "real-page-token"}
    assert captured["wa"]["phone_id"] == "phone-1"
    assert captured["wa"]["to"] == "+231770000000"

    # A failed provider response must be surfaced, never turned into success.
    monkeypatch.setattr(
        MetaGraphClient,
        "publish_page_post",
        lambda self, **kwargs: {"ok": False, "error": "Invalid OAuth access token."},
    )
    failed = service.publish_social_post(
        user.id, org.id, {"content": "Second", "platforms": ["facebook"]}
    )
    assert failed["status"] == "failed"
    account = failed["results"]["facebook"]["accounts"][0]
    assert account["ok"] is False
    assert "Invalid OAuth" in account["error"]


@pytest.mark.django_db
@pytest.mark.unit
def test_publish_instagram_requires_public_image_and_whatsapp_recipient(monkeypatch) -> None:
    user, org = _actor_and_org("meta-publish-req@novixa.ai", "meta-publish-req")
    service = get_marketing_service()
    SocialConnection.objects.create(
        organization_id=org.id,
        platform="instagram",
        account_name="novixa_ig",
        account_id="ig-1",
        access_token=encrypt_value("real-ig-token"),
        status=SocialConnection.Status.CONNECTED,
    )
    SocialConnection.objects.create(
        organization_id=org.id,
        platform="whatsapp",
        account_name="Novixa WhatsApp",
        account_id="phone-1",
        access_token=encrypt_value("real-wa-token"),
        status=SocialConnection.Status.CONNECTED,
    )
    settings.META_WHATSAPP_DEFAULT_TO = ""

    post = service.publish_social_post(
        user.id,
        org.id,
        {"content": "Caption", "platforms": ["instagram", "whatsapp"]},
    )
    assert post["status"] == "failed"
    ig = post["results"]["instagram"]["accounts"][0]
    assert ig["error"] == "instagram_requires_public_image_url"
    wa = post["results"]["whatsapp"]["accounts"][0]
    assert wa["error"] == "whatsapp_recipient_required"

    published: dict[str, str] = {}

    def fake_ig(self, *, ig_user_id, caption, image_url, access_token=None):
        published["image_url"] = image_url
        return {"ok": True, "external_id": "ig_media_1"}

    monkeypatch.setattr(MetaGraphClient, "publish_instagram_media", fake_ig)
    ok_post = service.publish_social_post(
        user.id,
        org.id,
        {
            "content": "Caption",
            "platforms": ["instagram"],
            "media_urls": ["https://cdn.novixa.ai/post.png"],
        },
    )
    assert ok_post["status"] == "published"
    assert published["image_url"] == "https://cdn.novixa.ai/post.png"


@pytest.mark.django_db
@pytest.mark.unit
def test_setup_request_records_pilot_metadata() -> None:
    client = APIClient()
    response = client.post(
        "/api/v1/marketing/setup-requests/",
        {
            "name": "Test Founder",
            "email": "founder@example.com",
            "organization_name": "Test Co",
            "plan_code": "business",
            "team_size": "small",
            "pilot_interest": True,
            "message": "Please help us onboard.",
        },
        format="json",
    )
    assert response.status_code == 201, response.data
    setup = SetupRequest.objects.get(email="founder@example.com")
    assert setup.metadata["pilot_interest"] is True
    assert setup.metadata["pilot_program"] == "3-month pilot / onboarding"
    assert "1 business day" in setup.metadata["sla"]

    default_request = SetupRequestService().create(
        {
            "name": "No Pilot",
            "email": "nopilot@example.com",
        }
    )
    assert default_request.metadata["pilot_interest"] is False
    assert "pilot_program" not in default_request.metadata


@pytest.mark.django_db
@pytest.mark.integration
def test_facebook_ad_metrics_refresh_is_honest_and_uses_live_graph(monkeypatch) -> None:
    from apps.accounts.infrastructure.models import User
    from apps.marketing.infrastructure.models import FacebookAdCampaign
    from apps.organizations.infrastructure.models import Organization

    user_dto, org_dto = _actor_and_org("meta-ads@novixa.ai", "meta-ads")
    user = User.objects.get(pk=user_dto.id)
    org = Organization.objects.get(pk=org_dto.id)
    service = get_marketing_service()

    # No Meta ad id -> honest unavailable, no fabricated increments.
    ad = FacebookAdCampaign.objects.create(
        organization=org,
        name="No ad id",
        caption="Test",
        metrics={"reach": 0, "leads": 0, "impressions": 0, "clicks": 0, "progress": 0},
        created_by=user,
    )
    unavailable = service.refresh_facebook_ad_metrics(user.id, ad.id)
    assert unavailable["available"] is False
    assert "reason" in unavailable
    ad.refresh_from_db()
    assert ad.metrics["reach"] == 0
    assert ad.metrics["clicks"] == 0
    assert ad.metrics["performance"] == "unavailable"
    assert ad.metrics["unavailable_reason"]

    connection = SocialConnection.objects.create(
        organization=org,
        platform=SocialConnection.Platform.FACEBOOK,
        account_name="Live Page",
        account_id="page-1",
        access_token=encrypt_value("live-token"),
        status=SocialConnection.Status.CONNECTED,
    )
    linked = FacebookAdCampaign.objects.create(
        organization=org,
        connection=connection,
        name="Linked ad",
        caption="Test",
        metrics={
            "reach": 0,
            "leads": 0,
            "impressions": 0,
            "clicks": 0,
            "progress": 0,
            "external_ad_id": "ad-123",
        },
        created_by=user,
    )

    captured = {}

    def fake_insights(self, ad_id, access_token=None):
        captured["ad_id"] = ad_id
        captured["token"] = access_token
        return {
            "ok": True,
            "empty": False,
            "metrics": {
                "impressions": 1000,
                "reach": 750,
                "clicks": 45,
                "leads": 6,
                "spend": 25.0,
            },
        }

    monkeypatch.setattr(MetaGraphClient, "get_ad_insights", fake_insights)
    live = service.refresh_facebook_ad_metrics(user.id, linked.id)
    assert captured == {"ad_id": "ad-123", "token": "live-token"}
    assert live["available"] is True
    linked.refresh_from_db()
    assert linked.metrics["impressions"] == 1000
    assert linked.metrics["reach"] == 750
    assert linked.metrics["clicks"] == 45
    assert linked.metrics["leads"] == 6
    assert linked.metrics["spend"] == 25.0
    assert linked.metrics["performance"] == "live"
    assert "unavailable_reason" not in linked.metrics


@pytest.mark.django_db
@pytest.mark.integration
def test_facebook_ad_update_links_external_id_and_blocks_cross_tenant() -> None:
    from apps.accounts.infrastructure.models import User
    from apps.marketing.infrastructure.models import FacebookAdCampaign
    from apps.organizations.infrastructure.models import Organization

    user_dto, org_dto = _actor_and_org("meta-link@novixa.ai", "meta-link")
    other_dto, other_org_dto = _actor_and_org("meta-link-other@novixa.ai", "meta-link-other")
    user = User.objects.get(pk=user_dto.id)
    org = Organization.objects.get(pk=org_dto.id)
    other_org = Organization.objects.get(pk=other_org_dto.id)
    ad = FacebookAdCampaign.objects.create(
        organization=org,
        name="Linkable ad",
        caption="Caption",
        metrics={"performance": "live", "clicks": 40},
        created_by=user,
    )

    client = APIClient()
    client.force_authenticate(user=user)
    response = client.patch(
        f"/api/v1/marketing/facebook/ads/{ad.id}/?organization_id={org.id}",
        {"external_ad_id": "ad-999", "name": "Linked ad"},
        format="json",
    )
    assert response.status_code == 200, response.data
    assert response.data["name"] == "Linked ad"
    assert response.data["metrics"]["external_ad_id"] == "ad-999"
    assert response.data["metrics"]["performance"] == "pending"

    # Another tenant cannot mutate this ad even when requesting its own org scope.
    other_user = User.objects.get(pk=other_dto.id)
    client.force_authenticate(user=other_user)
    denied = client.patch(
        f"/api/v1/marketing/facebook/ads/{ad.id}/?organization_id={other_org.id}",
        {"external_ad_id": "hijack"},
        format="json",
    )
    assert denied.status_code in {403, 404}
    ad.refresh_from_db()
    assert ad.metrics["external_ad_id"] == "ad-999"
