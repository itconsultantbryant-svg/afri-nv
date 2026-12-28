"""Marketing application services."""

from __future__ import annotations

from urllib.parse import urlsplit
from uuid import UUID

from django.conf import settings
from django.core import signing
from django.utils import timezone

from apps.core.domain.exceptions import (
    NotFoundError,
    ServiceUnavailableError,
    ValidationError,
)
from apps.marketing.application.dto import AssetDTO, CampaignDTO
from apps.marketing.domain.exceptions import (
    AssetNotFoundError,
    CampaignNotFoundError,
    SocialConnectionNotFoundError,
)
from apps.marketing.infrastructure.models import (
    Campaign,
    FacebookAdCampaign,
    MarketingAsset,
    SocialConnection,
    SocialPost,
)
from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from infrastructure.ai.llm import complete
from infrastructure.ai.organization_context import with_organization_context
from infrastructure.external.meta_graph import (
    MetaGraphClient,
    configured_oauth_scopes,
    resolve_oauth_redirect_uri,
)
from infrastructure.security.crypto import decrypt_value, encrypt_value

_META_OAUTH_SALT = "marketing.meta.oauth"
_META_OAUTH_MAX_AGE_SECONDS = 1800
_META_PLATFORMS = ("facebook", "instagram", "whatsapp")

_TEMPLATES = {
    "facebook": "Write a Facebook post about {prompt}. Tone: {tone}. Product: {product}.",
    "instagram": "Write an Instagram caption about {prompt}. Tone: {tone}. Product: {product}. Include hashtags.",
    "linkedin": "Write a LinkedIn post about {prompt}. Tone: {tone}. Product: {product}.",
    "twitter": "Write a concise X/Twitter post about {prompt}. Tone: {tone}. Product: {product}.",
    "blog": "Write a blog outline and intro about {prompt}. Tone: {tone}. Product: {product}.",
    "seo": "Write SEO title tags and meta description for {prompt}. Product: {product}.",
    "email": "Write a marketing email about {prompt}. Tone: {tone}. Product: {product}.",
    "landing_page": "Write landing page hero + CTA copy for {prompt}. Tone: {tone}. Product: {product}.",
    "product_description": "Write a product description for {product}. Focus: {prompt}. Tone: {tone}.",
    "ad": "Write ad copy (headline + body + CTA) for {prompt}. Tone: {tone}. Product: {product}.",
}


class MarketingService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    def list_assets(self, actor_id: UUID, organization_id: UUID) -> list[AssetDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._asset_dto(a)
            for a in MarketingAsset.objects.filter(organization_id=organization_id)
        ]

    def create_asset(self, actor_id: UUID, organization_id: UUID, data: dict) -> AssetDTO:
        self._require_member(actor_id, organization_id)
        asset = MarketingAsset.objects.create(
            organization_id=organization_id,
            type=data["type"],
            title=data["title"],
            content=data.get("content", ""),
            status=data.get("status", MarketingAsset.Status.DRAFT),
            metadata=data.get("metadata") or {},
            created_by_id=actor_id,
        )
        return self._asset_dto(asset)

    def get_asset(self, actor_id: UUID, asset_id: UUID) -> AssetDTO:
        asset = self._get_asset(asset_id)
        self._require_member(actor_id, asset.organization_id)
        return self._asset_dto(asset)

    def update_asset(self, actor_id: UUID, asset_id: UUID, data: dict) -> AssetDTO:
        asset = self._get_asset(asset_id)
        self._require_member(actor_id, asset.organization_id)
        for key in ("type", "title", "content", "status", "metadata"):
            if key in data:
                setattr(asset, key, data[key])
        asset.save()
        return self._asset_dto(asset)

    def delete_asset(self, actor_id: UUID, asset_id: UUID) -> None:
        asset = self._get_asset(asset_id)
        self._require_member(actor_id, asset.organization_id)
        asset.delete()

    def generate(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        asset_type: str,
        prompt: str,
        tone: str = "professional",
        product_name: str = "",
    ) -> AssetDTO:
        self._require_member(actor_id, organization_id)
        template = _TEMPLATES.get(
            asset_type,
            "Write marketing content ({type}) for: {prompt}. Tone: {tone}. Product: {product}.",
        )
        content = complete(
            template.format(
                prompt=prompt,
                tone=tone or "professional",
                product=product_name or "the product",
                type=asset_type,
            ),
            system=with_organization_context(
                "You are a senior marketing copywriter for Novixa.", organization_id
            ),
            organization_id=str(organization_id),
        )
        title = f"{asset_type.replace('_', ' ').title()}: {prompt[:80]}"
        asset = MarketingAsset.objects.create(
            organization_id=organization_id,
            type=asset_type,
            title=title,
            content=content,
            status=MarketingAsset.Status.DRAFT,
            metadata={"prompt": prompt, "tone": tone, "product_name": product_name},
            created_by_id=actor_id,
        )
        return self._asset_dto(asset)

    def improve_asset(self, actor_id: UUID, asset_id: UUID) -> AssetDTO:
        asset = self._get_asset(asset_id)
        self._require_member(actor_id, asset.organization_id)
        improved = complete(
            f"Improve and rewrite this {asset.type} marketing content:\n\n{asset.content}",
            system=with_organization_context(
                "You are a senior marketing editor. Keep the intent, improve clarity and conversion.",
                asset.organization_id,
            ),
            organization_id=str(asset.organization_id),
        )
        asset.content = improved
        meta = dict(asset.metadata or {})
        meta["improved"] = True
        asset.metadata = meta
        asset.save(update_fields=["content", "metadata", "updated_at"])
        return self._asset_dto(asset)

    def list_campaigns(self, actor_id: UUID, organization_id: UUID) -> list[CampaignDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._campaign_dto(c) for c in Campaign.objects.filter(organization_id=organization_id)
        ]

    def create_campaign(self, actor_id: UUID, organization_id: UUID, data: dict) -> CampaignDTO:
        self._require_member(actor_id, organization_id)
        campaign = Campaign.objects.create(
            organization_id=organization_id,
            name=data["name"],
            channel=data.get("channel", ""),
            status=data.get("status", Campaign.Status.DRAFT),
            scheduled_at=data.get("scheduled_at"),
            asset_id=data.get("asset_id"),
            metrics=data.get("metrics") or {},
        )
        return self._campaign_dto(campaign)

    def get_campaign(self, actor_id: UUID, campaign_id: UUID) -> CampaignDTO:
        campaign = self._get_campaign(campaign_id)
        self._require_member(actor_id, campaign.organization_id)
        return self._campaign_dto(campaign)

    def update_campaign(self, actor_id: UUID, campaign_id: UUID, data: dict) -> CampaignDTO:
        campaign = self._get_campaign(campaign_id)
        self._require_member(actor_id, campaign.organization_id)
        for key in ("name", "channel", "status", "scheduled_at", "asset_id", "metrics"):
            if key in data:
                setattr(campaign, key, data[key])
        campaign.save()
        return self._campaign_dto(campaign)

    def delete_campaign(self, actor_id: UUID, campaign_id: UUID) -> None:
        campaign = self._get_campaign(campaign_id)
        self._require_member(actor_id, campaign.organization_id)
        campaign.delete()

    # ---- Social connections / Facebook ads / multi-post (realtime) ----

    def list_social_connections(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self._require_member(actor_id, organization_id)
        return [
            self._connection_dict(c)
            for c in SocialConnection.objects.filter(organization_id=organization_id)
        ]

    # ---- Meta OAuth (connect a user's own Facebook/Instagram/WhatsApp assets) ----

    def meta_oauth_status(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        missing = MetaGraphClient.oauth_missing_settings()
        configured = not missing
        return {
            "configured": configured,
            "missing": missing,
            "redirect_uri": resolve_oauth_redirect_uri(),
            "scopes": configured_oauth_scopes(),
            "message": (
                ""
                if configured
                else "Meta sign-in is not configured on this deployment yet. "
                "Add META_APP_ID and META_APP_SECRET on the API, then try again."
            ),
        }

    def meta_oauth_start(self, actor_id: UUID, organization_id: UUID) -> dict:
        status = self.meta_oauth_status(actor_id, organization_id)
        if not status["configured"]:
            return {
                "configured": False,
                "oauth_url": "",
                "redirect_uri": status["redirect_uri"],
                "message": status["message"],
            }
        state = signing.dumps(
            {"org": str(organization_id), "user": str(actor_id)},
            salt=_META_OAUTH_SALT,
        )
        return {
            "configured": True,
            "oauth_url": MetaGraphClient.build_oauth_url(
                state, redirect_uri=status["redirect_uri"]
            ),
            "redirect_uri": status["redirect_uri"],
            "message": "",
        }

    def meta_oauth_callback(self, actor_id: UUID, data: dict) -> dict:
        state = (data.get("state") or "").strip()
        code = (data.get("code") or "").strip()
        try:
            payload = signing.loads(
                state, salt=_META_OAUTH_SALT, max_age=_META_OAUTH_MAX_AGE_SECONDS
            )
        except signing.BadSignature as exc:
            raise ValidationError(
                "Meta authorization state is invalid or expired. Start the connection again."
            ) from exc
        try:
            organization_id = UUID(str(payload.get("org")))
            state_user_id = UUID(str(payload.get("user")))
        except (TypeError, ValueError, AttributeError) as exc:
            raise ValidationError("Meta authorization state is malformed.") from exc
        if state_user_id != actor_id:
            raise ValidationError(
                "Meta authorization was started by a different user. Sign in as that user and retry."
            )
        self._require_member(actor_id, organization_id)
        missing = MetaGraphClient.oauth_missing_settings()
        if missing:
            raise ServiceUnavailableError(
                "Meta sign-in is not configured on this deployment yet. "
                "Add META_APP_ID and META_APP_SECRET on the API."
            )
        if not code:
            raise ValidationError("Meta returned no authorization code. Try connecting again.")
        graph = MetaGraphClient()
        redirect_uri = resolve_oauth_redirect_uri()
        try:
            short = graph.exchange_code(code, redirect_uri=redirect_uri)
        except Exception as exc:
            raise ServiceUnavailableError(
                f"Meta authorization could not be completed: {MetaGraphClient._short_error(exc)}"
            ) from exc
        short_token = str(short.get("access_token") or "")
        long_lived = True
        try:
            exchanged = graph.exchange_long_lived_token(short_token)
            user_token = str(exchanged.get("access_token") or short_token)
            token_expires_in = exchanged.get("expires_in")
        except Exception:
            long_lived = False
            user_token = short_token
            token_expires_in = short.get("expires_in")
        discovered = graph.discover_assets(user_token)
        assets = discovered.get("assets") or []
        warnings = list(discovered.get("warnings") or [])
        now_iso = timezone.now().isoformat()
        connections: list[dict] = []
        for asset in assets:
            platform = str(asset.get("platform") or "")
            account_id = str(asset.get("account_id") or "")
            raw_token = str(asset.get("access_token") or "")
            if platform not in _META_PLATFORMS or not account_id or not raw_token:
                continue
            metadata = dict(asset.get("metadata") or {})
            metadata.update(
                {
                    "live_graph": True,
                    "verified": True,
                    "verified_at": now_iso,
                    "source": "meta_oauth",
                    "provider": platform,
                    "token_encrypted": True,
                    "long_lived_token": long_lived,
                    "token_expires_in": token_expires_in,
                    "scopes": configured_oauth_scopes(),
                }
            )
            conn, created = SocialConnection.objects.update_or_create(
                organization_id=organization_id,
                platform=platform,
                account_id=account_id,
                defaults={
                    "account_name": str(asset.get("account_name") or platform.title()),
                    "access_token": encrypt_value(raw_token),
                    "refresh_token": "",
                    "status": SocialConnection.Status.CONNECTED,
                    "metadata": metadata,
                    "connected_by_id": actor_id,
                },
            )
            entry = self._connection_dict(conn)
            entry["created"] = created
            connections.append(entry)
        if connections:
            message = (
                f"Connected {len(connections)} Meta asset{'s' if len(connections) != 1 else ''}."
            )
        else:
            message = (
                "Meta authorization succeeded, but no Facebook Pages, Instagram Business "
                "accounts, or WhatsApp Business phone numbers were found for this login."
            )
        return {
            "connected_count": len(connections),
            "connections": connections,
            "warnings": warnings,
            "long_lived_token": long_lived,
            "message": message,
        }

    def connect_social(self, actor_id: UUID, organization_id: UUID, data: dict) -> dict:
        """Advanced manual connect: validate a real token against the Graph asset."""
        self._require_member(actor_id, organization_id)
        platform = str(data.get("platform") or "").strip().lower()
        if platform not in _META_PLATFORMS:
            raise ValidationError(
                "Live publishing supports Facebook Pages, Instagram Business, and WhatsApp."
            )
        account_id = (data.get("account_id") or "").strip()
        token = (data.get("access_token") or "").strip()
        if not account_id:
            raise ValidationError(
                "Enter the Page ID, Instagram account ID, or WhatsApp phone number ID."
            )
        if not token:
            token = (getattr(settings, "META_GRAPH_ACCESS_TOKEN", "") or "").strip()
        if not token:
            raise ValidationError(
                "Enter a Meta access token, or use Connect Meta / WhatsApp to authorize."
            )
        if token.startswith(("stub", "tok_")):
            raise ValidationError("Placeholder tokens are rejected. Enter a real Meta Graph token.")
        graph = MetaGraphClient(token)
        verified = graph.verify_asset(platform, account_id, token)
        if not verified.get("ok"):
            raise ValidationError(
                f"Meta could not verify this {platform} account: "
                f"{verified.get('error') or 'verification failed'}"
            )
        account_name = (
            (data.get("account_name") or "").strip()
            or str(verified.get("account_name") or "").strip()
            or platform.title()
        )
        metadata = dict(data.get("metadata") or {})
        metadata.update(
            {
                "live_graph": True,
                "verified": True,
                "verified_at": timezone.now().isoformat(),
                "source": "manual_token",
                "provider": platform,
                "token_encrypted": True,
            }
        )
        if platform == "whatsapp":
            metadata.setdefault("phone_number_id", account_id)
        conn, created = SocialConnection.objects.update_or_create(
            organization_id=organization_id,
            platform=platform,
            account_id=account_id,
            defaults={
                "account_name": account_name,
                "access_token": encrypt_value(token),
                "refresh_token": "",
                "status": SocialConnection.Status.CONNECTED,
                "metadata": metadata,
                "connected_by_id": actor_id,
            },
        )
        result = self._connection_dict(conn)
        result["verified"] = True
        result["live_graph"] = True
        result["created"] = created
        result["message"] = f"{platform.title()} connected and verified with Meta Graph."
        return result

    def disconnect_social(self, actor_id: UUID, connection_id: UUID) -> None:
        try:
            conn = SocialConnection.objects.get(pk=connection_id)
        except SocialConnection.DoesNotExist as exc:
            raise SocialConnectionNotFoundError() from exc
        self._require_member(actor_id, conn.organization_id)
        conn.status = SocialConnection.Status.DISCONNECTED
        conn.access_token = ""
        conn.save(update_fields=["status", "access_token", "updated_at"])

    def list_facebook_ads(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self._require_member(actor_id, organization_id)
        return [
            self._fb_ad_dict(c)
            for c in FacebookAdCampaign.objects.filter(organization_id=organization_id)
        ]

    def create_facebook_ad(self, actor_id: UUID, organization_id: UUID, data: dict) -> dict:
        self._require_member(actor_id, organization_id)
        prompt = data.get("caption_prompt") or data.get("name") or "Promote our offer"
        caption = data.get("caption") or complete(
            f"Write a high-converting Facebook ad caption for: {prompt}. "
            f"Include a clear CTA. Target: {data.get('target_audience') or {}}",
            system=with_organization_context(
                "You write Facebook ads. Be punchy, compliant, and conversion-focused.",
                organization_id,
            ),
            organization_id=str(organization_id),
        )
        ad = FacebookAdCampaign.objects.create(
            organization_id=organization_id,
            connection_id=data.get("connection_id"),
            name=data.get("name") or "Facebook Ad",
            caption_prompt=prompt,
            caption=caption,
            status=data.get("status") or FacebookAdCampaign.Status.DRAFT,
            scheduled_at=data.get("scheduled_at"),
            automation_enabled=bool(data.get("automation_enabled")),
            target_audience=data.get("target_audience") or {},
            budget_cents=int(data.get("budget_cents") or 0),
            currency=(data.get("currency") or "usd").lower(),
            metrics={
                "reach": 0,
                "leads": 0,
                "impressions": 0,
                "clicks": 0,
                "progress": 0,
                "performance": "pending",
                "external_ad_id": str(data.get("external_ad_id") or "").strip() or None,
            },
            created_by_id=actor_id,
        )
        return self._fb_ad_dict(ad)

    def refresh_facebook_ad_metrics(self, actor_id: UUID, ad_id: UUID) -> dict:
        """Refresh live ad insights from Meta Graph; never fabricate metrics."""
        ad = FacebookAdCampaign.objects.filter(pk=ad_id).select_related("connection").first()
        if ad is None:
            raise NotFoundError("Facebook ad not found.")
        self._require_member(actor_id, ad.organization_id)
        metrics = dict(ad.metrics or {})
        external_ad_id = str(metrics.get("external_ad_id") or "").strip()

        def _unavailable(reason: str) -> dict:
            metrics["performance"] = "unavailable"
            metrics["unavailable_reason"] = reason
            metrics["updated_at"] = timezone.now().isoformat()
            ad.metrics = metrics
            ad.save(update_fields=["metrics", "updated_at"])
            return {**self._fb_ad_dict(ad), "available": False, "reason": reason}

        connection = ad.connection
        if connection is None:
            connection = (
                SocialConnection.objects.filter(
                    organization_id=ad.organization_id,
                    platform="facebook",
                    status=SocialConnection.Status.CONNECTED,
                )
                .order_by("-created_at")
                .first()
            )
        token = ""
        if (
            connection is not None
            and connection.status == SocialConnection.Status.CONNECTED
            and connection.access_token
        ):
            try:
                token = decrypt_value(connection.access_token)
            except Exception:
                token = ""

        if not external_ad_id:
            return _unavailable(
                "This ad is not linked to a Meta Ads Manager ad id "
                "(set metrics.external_ad_id). Live insights are unavailable."
            )
        if not connection or not token:
            return _unavailable(
                "No connected Facebook Page with a valid access token. "
                "Reconnect Meta with ads_read permission to refresh live insights."
            )
        graph = MetaGraphClient(token)
        result = graph.get_ad_insights(external_ad_id, access_token=token)
        if not result.get("ok"):
            return _unavailable(
                f"Meta Graph insights request failed: {result.get('error') or 'unknown error'}"
            )
        live = result.get("metrics") or {}
        metrics["reach"] = int(live.get("reach") or 0)
        metrics["impressions"] = int(live.get("impressions") or 0)
        metrics["clicks"] = int(live.get("clicks") or 0)
        metrics["leads"] = int(live.get("leads") or 0)
        try:
            spend = float(live.get("spend") or 0)
        except (TypeError, ValueError):
            spend = 0.0
        metrics["spend"] = spend
        budget_dollars = (ad.budget_cents or 0) / 100
        metrics["progress"] = (
            min(100, round((spend / budget_dollars) * 100)) if budget_dollars > 0 else 0
        )
        metrics["performance"] = "live"
        metrics.pop("unavailable_reason", None)
        metrics["external_ad_id"] = external_ad_id
        metrics["updated_at"] = timezone.now().isoformat()
        ad.metrics = metrics
        if ad.status == FacebookAdCampaign.Status.SCHEDULED and (
            ad.scheduled_at is None or ad.scheduled_at <= timezone.now()
        ):
            ad.status = FacebookAdCampaign.Status.ACTIVE
        ad.save(update_fields=["metrics", "status", "updated_at"])
        return {**self._fb_ad_dict(ad), "available": True, "reason": None}

    def update_facebook_ad(self, actor_id: UUID, ad_id: UUID, data: dict) -> dict:
        """Update ad metadata or link a Meta Ads Manager ad id for live insights."""
        ad = FacebookAdCampaign.objects.filter(pk=ad_id).select_related("connection").first()
        if ad is None:
            raise NotFoundError("Facebook ad not found.")
        self._require_member(actor_id, ad.organization_id)
        if "name" in data:
            name = str(data.get("name") or "").strip()
            if not name:
                raise ValidationError("Ad name cannot be empty.")
            ad.name = name[:255]
        if "caption_prompt" in data:
            ad.caption_prompt = str(data.get("caption_prompt") or "")
        if "caption" in data:
            ad.caption = str(data.get("caption") or "")
        if "status" in data:
            status_value = str(data.get("status") or "").lower()
            valid = {choice.value for choice in FacebookAdCampaign.Status}
            if status_value not in valid:
                raise ValidationError("Unsupported ad status.")
            ad.status = status_value
        if "scheduled_at" in data:
            raw = data.get("scheduled_at")
            if raw in (None, ""):
                ad.scheduled_at = None
            elif isinstance(raw, str):
                from django.utils.dateparse import parse_datetime

                ad.scheduled_at = parse_datetime(raw)
            else:
                ad.scheduled_at = raw
        if "automation_enabled" in data:
            ad.automation_enabled = bool(data.get("automation_enabled"))
        if "target_audience" in data and isinstance(data.get("target_audience"), dict):
            ad.target_audience = data["target_audience"]
        if "budget_cents" in data:
            try:
                ad.budget_cents = max(0, int(data.get("budget_cents") or 0))
            except (TypeError, ValueError) as exc:
                raise ValidationError("budget_cents must be an integer.") from exc
        if "currency" in data:
            ad.currency = (str(data.get("currency") or "usd").strip().lower() or "usd")[:8]
        if "connection_id" in data:
            connection_id = data.get("connection_id") or None
            if connection_id:
                connection = SocialConnection.objects.filter(
                    pk=connection_id, organization_id=ad.organization_id
                ).first()
                if connection is None:
                    raise ValidationError("Social connection not found for this organization.")
                ad.connection = connection
            else:
                ad.connection = None
        if "external_ad_id" in data:
            metrics = dict(ad.metrics or {})
            external_id = str(data.get("external_ad_id") or "").strip()
            if external_id:
                metrics["external_ad_id"] = external_id
            else:
                metrics.pop("external_ad_id", None)
            # Previous metrics belong to a different (or no) ad; hide until refreshed.
            metrics["performance"] = "pending"
            metrics.pop("unavailable_reason", None)
            ad.metrics = metrics
        ad.save()
        return self._fb_ad_dict(ad)

    def list_social_posts(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self._require_member(actor_id, organization_id)
        return [
            self._post_dict(p)
            for p in SocialPost.objects.filter(organization_id=organization_id)[:100]
        ]

    def publish_social_post(self, actor_id: UUID, organization_id: UUID, data: dict) -> dict:
        """Publish content to connected Meta/WhatsApp assets with honest results."""
        self._require_member(actor_id, organization_id)
        platforms = list(
            dict.fromkeys(
                str(platform).strip().lower()
                for platform in (data.get("platforms") or [])
                if str(platform).strip()
            )
        )
        include_whatsapp = bool(data.get("include_whatsapp"))
        if include_whatsapp and "whatsapp" not in platforms:
            platforms.append("whatsapp")
        if not platforms:
            raise ValidationError("Select at least one channel to publish to.")
        media_urls = [
            str(url).strip() for url in (data.get("media_urls") or []) if str(url).strip()
        ]
        post = SocialPost.objects.create(
            organization_id=organization_id,
            content=data["content"],
            media_urls=media_urls,
            platforms=platforms,
            include_whatsapp=include_whatsapp,
            status=SocialPost.Status.PUBLISHING,
            created_by_id=actor_id,
        )
        connections = list(
            SocialConnection.objects.filter(
                organization_id=organization_id,
                status=SocialConnection.Status.CONNECTED,
            )
        )
        by_platform: dict[str, list[SocialConnection]] = {}
        for conn in connections:
            by_platform.setdefault(conn.platform, []).append(conn)

        results: dict[str, dict] = {}
        any_ok = False
        for platform in platforms:
            if platform not in _META_PLATFORMS:
                results[platform] = {
                    "ok": False,
                    "live_graph": False,
                    "error": "unsupported_platform",
                    "detail": (
                        "Live publishing supports Facebook Pages, Instagram Business, and WhatsApp."
                    ),
                }
                continue
            platform_connections = by_platform.get(platform) or []
            if not platform_connections:
                results[platform] = {
                    "ok": False,
                    "live_graph": False,
                    "error": "not_connected",
                    "detail": (f"Connect a {platform.title()} account before publishing to it."),
                }
                continue
            account_results = [
                self._publish_to_connection(platform, conn, post, media_urls, data)
                for conn in platform_connections
            ]
            platform_ok = any(item.get("ok") for item in account_results)
            if platform_ok:
                any_ok = True
            entry: dict = {
                "ok": platform_ok,
                "live_graph": True,
                "accounts": account_results,
            }
            if not platform_ok:
                entry["error"] = account_results[0].get("error") or "publish_failed"
            results[platform] = entry

        post.results = results
        post.status = SocialPost.Status.PUBLISHED if any_ok else SocialPost.Status.FAILED
        post.published_at = timezone.now() if any_ok else None
        post.save(update_fields=["results", "status", "published_at", "updated_at"])
        return self._post_dict(post)

    @staticmethod
    def _publish_to_connection(
        platform: str,
        conn: SocialConnection,
        post: SocialPost,
        media_urls: list[str],
        data: dict,
    ) -> dict:
        account = conn.account_name or conn.account_id
        base = {"account": account, "account_id": conn.account_id}
        token = decrypt_value(conn.access_token)
        if not token or token.startswith(("stub", "tok_")):
            return {
                **base,
                "ok": False,
                "error": "invalid_credentials",
                "detail": ("Reconnect this account to replace missing or placeholder credentials."),
            }
        graph = MetaGraphClient(token)
        if platform == "facebook":
            result = graph.publish_page_post(
                page_id=conn.account_id, message=post.content, access_token=token
            )
        elif platform == "instagram":
            if not media_urls:
                return {
                    **base,
                    "ok": False,
                    "error": "instagram_requires_public_image_url",
                    "detail": "Instagram posts require a public image URL.",
                }
            parsed = urlsplit(media_urls[0])
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                return {
                    **base,
                    "ok": False,
                    "error": "instagram_requires_public_image_url",
                    "detail": "The image URL must be a public http(s) URL.",
                }
            result = graph.publish_instagram_media(
                ig_user_id=conn.account_id,
                caption=post.content,
                image_url=media_urls[0],
                access_token=token,
            )
        elif platform == "whatsapp":
            to = (
                (data.get("whatsapp_to") or "").strip()
                or str((conn.metadata or {}).get("default_to") or "").strip()
                or (getattr(settings, "META_WHATSAPP_DEFAULT_TO", "") or "").strip()
            )
            if not to:
                return {
                    **base,
                    "ok": False,
                    "error": "whatsapp_recipient_required",
                    "detail": "Enter the recipient phone number in international format.",
                }
            result = graph.send_whatsapp_text(
                phone_number_id=conn.account_id,
                to=to,
                body=post.content,
                access_token=token,
            )
        else:
            return {
                **base,
                "ok": False,
                "error": "unsupported_platform",
                "detail": "This channel does not support live publishing.",
            }
        if result.get("ok"):
            return {
                **base,
                "ok": True,
                "live_graph": True,
                "external_id": result.get("external_id") or "",
                "published_at": timezone.now().isoformat(),
            }
        return {
            **base,
            "ok": False,
            "live_graph": True,
            "error": result.get("error") or "publish_failed",
        }

    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        if self._memberships.get(user_id, organization_id) is None:
            raise NotOrganizationMemberError()

    def _get_asset(self, asset_id: UUID) -> MarketingAsset:
        try:
            return MarketingAsset.objects.get(pk=asset_id)
        except MarketingAsset.DoesNotExist as exc:
            raise AssetNotFoundError() from exc

    def _get_campaign(self, campaign_id: UUID) -> Campaign:
        try:
            return Campaign.objects.get(pk=campaign_id)
        except Campaign.DoesNotExist as exc:
            raise CampaignNotFoundError() from exc

    @staticmethod
    def _asset_dto(a: MarketingAsset) -> AssetDTO:
        return AssetDTO(
            id=a.id,
            organization_id=a.organization_id,
            type=a.type,
            title=a.title,
            content=a.content,
            status=a.status,
            metadata=a.metadata or {},
            created_by_id=a.created_by_id,
            created_at=a.created_at,
            updated_at=a.updated_at,
        )

    @staticmethod
    def _campaign_dto(c: Campaign) -> CampaignDTO:
        return CampaignDTO(
            id=c.id,
            organization_id=c.organization_id,
            name=c.name,
            channel=c.channel,
            status=c.status,
            scheduled_at=c.scheduled_at,
            asset_id=c.asset_id,
            metrics=c.metrics or {},
            created_at=c.created_at,
            updated_at=c.updated_at,
        )

    @staticmethod
    def _connection_dict(c: SocialConnection) -> dict:
        return {
            "id": str(c.id),
            "organization_id": str(c.organization_id),
            "platform": c.platform,
            "account_name": c.account_name,
            "account_id": c.account_id,
            "status": c.status,
            "metadata": c.metadata or {},
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }

    @staticmethod
    def _fb_ad_dict(ad: FacebookAdCampaign) -> dict:
        return {
            "id": str(ad.id),
            "organization_id": str(ad.organization_id),
            "connection_id": str(ad.connection_id) if ad.connection_id else None,
            "name": ad.name,
            "caption_prompt": ad.caption_prompt,
            "caption": ad.caption,
            "status": ad.status,
            "scheduled_at": ad.scheduled_at,
            "automation_enabled": ad.automation_enabled,
            "target_audience": ad.target_audience or {},
            "budget_cents": ad.budget_cents,
            "currency": ad.currency,
            "metrics": ad.metrics or {},
            "created_at": ad.created_at,
            "updated_at": ad.updated_at,
        }

    @staticmethod
    def _post_dict(p: SocialPost) -> dict:
        return {
            "id": str(p.id),
            "organization_id": str(p.organization_id),
            "content": p.content,
            "media_urls": p.media_urls or [],
            "platforms": p.platforms or [],
            "include_whatsapp": p.include_whatsapp,
            "status": p.status,
            "scheduled_at": p.scheduled_at,
            "published_at": p.published_at,
            "results": p.results or {},
            "created_at": p.created_at,
            "updated_at": p.updated_at,
        }
