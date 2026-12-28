"""Meta Graph / WhatsApp Cloud API client (live mode).

Uses urllib so we don't add a heavy SDK. All operations report honest
errors; nothing is simulated. OAuth helpers support connecting a user's own
Meta business Pages, Instagram Business accounts, and WhatsApp Business
phone numbers.
"""

from __future__ import annotations

import json
import logging
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings

logger = logging.getLogger(__name__)

DEFAULT_GRAPH_VERSION = "v27.0"


def graph_version() -> str:
    """Current Graph API version, overridable via META_GRAPH_VERSION."""
    return (getattr(settings, "META_GRAPH_VERSION", "") or DEFAULT_GRAPH_VERSION).strip()


def graph_base() -> str:
    return f"https://graph.facebook.com/{graph_version()}"


def oauth_dialog_url() -> str:
    return f"https://www.facebook.com/{graph_version()}/dialog/oauth"


DEFAULT_OAUTH_SCOPES = (
    "pages_show_list",
    "pages_read_engagement",
    "pages_manage_posts",
    "instagram_basic",
    "instagram_content_publish",
    "whatsapp_business_management",
    "whatsapp_business_messaging",
    "business_management",
    "ads_read",
)


def configured_oauth_scopes() -> list[str]:
    raw = (getattr(settings, "META_OAUTH_SCOPES", "") or "").strip()
    if not raw:
        return list(DEFAULT_OAUTH_SCOPES)
    return [scope.strip() for scope in raw.split(",") if scope.strip()]


def resolve_oauth_redirect_uri() -> str:
    configured = (getattr(settings, "META_OAUTH_REDIRECT_URI", "") or "").strip()
    if configured:
        return configured
    frontend = (getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000").rstrip("/")
    return f"{frontend}/marketing/callback"


class MetaGraphClient:
    """Thin Graph API wrapper. Live when a usable access token is available."""

    def __init__(self, access_token: str | None = None) -> None:
        configured = (
            access_token or getattr(settings, "META_GRAPH_ACCESS_TOKEN", "") or ""
        ).strip()
        self.access_token = configured
        self.is_live = bool(self.access_token)

    # ---- OAuth app configuration ----

    @staticmethod
    def oauth_missing_settings() -> list[str]:
        missing: list[str] = []
        if not (getattr(settings, "META_APP_ID", "") or "").strip():
            missing.append("META_APP_ID")
        if not (getattr(settings, "META_APP_SECRET", "") or "").strip():
            missing.append("META_APP_SECRET")
        return missing

    @classmethod
    def oauth_configured(cls) -> bool:
        return not cls.oauth_missing_settings()

    @classmethod
    def build_oauth_url(cls, state: str, *, redirect_uri: str | None = None) -> str:
        app_id = (getattr(settings, "META_APP_ID", "") or "").strip()
        if not app_id:
            raise RuntimeError("Meta OAuth is not configured (META_APP_ID missing).")
        params: dict[str, str] = {
            "client_id": app_id,
            "redirect_uri": redirect_uri or resolve_oauth_redirect_uri(),
            "state": state,
            "response_type": "code",
            "scope": ",".join(configured_oauth_scopes()),
            "return_scopes": "true",
        }
        config_id = (getattr(settings, "META_CONFIG_ID", "") or "").strip()
        if config_id:
            params["config_id"] = config_id
        return f"{oauth_dialog_url()}?{urlencode(params)}"

    def exchange_code(self, code: str, *, redirect_uri: str | None = None) -> dict[str, Any]:
        """Exchange an OAuth authorization code for a user access token."""
        app_id = (getattr(settings, "META_APP_ID", "") or "").strip()
        app_secret = (getattr(settings, "META_APP_SECRET", "") or "").strip()
        if not app_id or not app_secret:
            raise RuntimeError("Meta OAuth is not configured on this deployment.")
        data = self._get(
            "/oauth/access_token",
            {
                "client_id": app_id,
                "client_secret": app_secret,
                "redirect_uri": redirect_uri or resolve_oauth_redirect_uri(),
                "code": code,
            },
        )
        token = str(data.get("access_token") or "")
        if not token:
            raise RuntimeError("Meta returned no access token.")
        return data

    def exchange_long_lived_token(self, short_lived_token: str) -> dict[str, Any]:
        """Exchange a short-lived user token for a long-lived (~60 day) token."""
        app_id = (getattr(settings, "META_APP_ID", "") or "").strip()
        app_secret = (getattr(settings, "META_APP_SECRET", "") or "").strip()
        if not app_id or not app_secret:
            raise RuntimeError("Meta OAuth is not configured on this deployment.")
        data = self._get(
            "/oauth/access_token",
            {
                "grant_type": "fb_exchange_token",
                "client_id": app_id,
                "client_secret": app_secret,
                "fb_exchange_token": short_lived_token,
            },
        )
        token = str(data.get("access_token") or "")
        if not token:
            raise RuntimeError("Meta returned no long-lived access token.")
        return data

    def discover_assets(self, user_token: str | None = None) -> dict[str, Any]:
        """Discover Pages, Instagram Business accounts, and WhatsApp phone numbers.

        Returns ``{"assets": [...], "warnings": [...]}``. Partial discovery is
        allowed: if one product is not granted, its warning is recorded and the
        remaining assets are still returned.
        """
        token = (user_token or self.access_token or "").strip()
        if not token:
            return {"assets": [], "warnings": ["missing_meta_user_token"]}
        assets: list[dict[str, Any]] = []
        warnings: list[str] = []
        seen: set[tuple[str, str]] = set()

        def add(asset: dict[str, Any]) -> None:
            key = (asset["platform"], str(asset["account_id"]))
            if key in seen or not asset.get("account_id"):
                return
            seen.add(key)
            assets.append(asset)

        # Facebook Pages (+ linked Instagram Business accounts).
        try:
            pages = (
                self._get(
                    "/me/accounts",
                    {
                        "fields": (
                            "id,name,access_token,instagram_business_account{id,username,name}"
                        ),
                        "limit": "100",
                        "access_token": token,
                    },
                ).get("data")
                or []
            )
        except Exception as exc:
            pages = []
            warnings.append(f"Facebook Pages could not be listed: {self._short_error(exc)}")

        for page in pages if isinstance(pages, list) else []:
            if not isinstance(page, dict):
                continue
            page_id = str(page.get("id") or "")
            page_name = str(page.get("name") or "Facebook Page")
            page_token = str(page.get("access_token") or token)
            if not page_id:
                continue
            add(
                {
                    "platform": "facebook",
                    "account_id": page_id,
                    "account_name": page_name,
                    "access_token": page_token,
                    "metadata": {
                        "page_id": page_id,
                        "token_kind": "page" if page.get("access_token") else "user",
                    },
                }
            )
            ig = page.get("instagram_business_account")
            if isinstance(ig, dict) and ig.get("id"):
                ig_id = str(ig["id"])
                ig_name = (
                    str(ig.get("username") or "").strip()
                    or str(ig.get("name") or "").strip()
                    or f"{page_name} Instagram"
                )
                add(
                    {
                        "platform": "instagram",
                        "account_id": ig_id,
                        "account_name": ig_name,
                        "access_token": page_token,
                        "metadata": {
                            "page_id": page_id,
                            "ig_user_id": ig_id,
                            "token_kind": "page" if page.get("access_token") else "user",
                        },
                    }
                )

        # WhatsApp Business accounts owned by the user's businesses.
        try:
            businesses = (
                self._get(
                    "/me/businesses",
                    {"fields": "id,name", "limit": "100", "access_token": token},
                ).get("data")
                or []
            )
        except Exception as exc:
            businesses = []
            warnings.append(f"Meta businesses could not be listed: {self._short_error(exc)}")

        for business in businesses if isinstance(businesses, list) else []:
            if not isinstance(business, dict) or not business.get("id"):
                continue
            business_id = str(business["id"])
            try:
                wabas = (
                    self._get(
                        f"/{business_id}/owned_whatsapp_business_accounts",
                        {"fields": "id,name", "limit": "100", "access_token": token},
                    ).get("data")
                    or []
                )
            except Exception as exc:
                warnings.append(
                    f"WhatsApp accounts for business {business_id} could not be listed: "
                    f"{self._short_error(exc)}"
                )
                continue
            for waba in wabas if isinstance(wabas, list) else []:
                if not isinstance(waba, dict) or not waba.get("id"):
                    continue
                waba_id = str(waba["id"])
                waba_name = str(waba.get("name") or f"WhatsApp {waba_id}")
                try:
                    numbers = (
                        self._get(
                            f"/{waba_id}/phone_numbers",
                            {
                                "fields": "id,display_phone_number,verified_name",
                                "limit": "100",
                                "access_token": token,
                            },
                        ).get("data")
                        or []
                    )
                except Exception as exc:
                    warnings.append(
                        f"Phone numbers for WhatsApp account {waba_id} could not be listed: "
                        f"{self._short_error(exc)}"
                    )
                    continue
                for number in numbers if isinstance(numbers, list) else []:
                    if not isinstance(number, dict) or not number.get("id"):
                        continue
                    phone_id = str(number["id"])
                    display = str(number.get("display_phone_number") or "").strip()
                    verified_name = str(number.get("verified_name") or "").strip()
                    label = verified_name or waba_name
                    if display:
                        label = f"{label} ({display})"
                    add(
                        {
                            "platform": "whatsapp",
                            "account_id": phone_id,
                            "account_name": label,
                            "access_token": token,
                            "metadata": {
                                "waba_id": waba_id,
                                "phone_number_id": phone_id,
                                "display_phone_number": display,
                                "business_id": business_id,
                                "token_kind": "user",
                            },
                        }
                    )

        return {"assets": assets, "warnings": warnings}

    def verify_asset(
        self, platform: str, account_id: str, token: str | None = None
    ) -> dict[str, Any]:
        """Confirm a token can read the specific Page/IG account/WhatsApp number."""
        tok = (token or self.access_token or "").strip()
        if not tok or not account_id:
            return {"ok": False, "error": "missing_token_or_account_id"}
        if platform == "facebook":
            fields = "id,name"
        elif platform == "instagram":
            fields = "id,username,name"
        elif platform == "whatsapp":
            fields = "id,display_phone_number,verified_name"
        else:
            return {"ok": False, "error": "unsupported_platform"}
        try:
            data = self._get(f"/{account_id}", {"fields": fields, "access_token": tok})
        except Exception as exc:
            return {"ok": False, "error": self._short_error(exc)}
        name = str(
            data.get("name")
            or data.get("username")
            or data.get("verified_name")
            or data.get("display_phone_number")
            or ""
        )
        return {"ok": True, "account_name": name, "raw": data}

    def verify_token(self, token: str | None = None) -> dict[str, Any]:
        """Validate a user/page token via /me. Returns profile fields + ok flag."""
        tok = (token or self.access_token or "").strip()
        if not tok:
            return {"ok": False, "stub": True, "error": "missing_token"}
        try:
            data = self._get("/me", {"fields": "id,name", "access_token": tok})
            return {
                "ok": True,
                "stub": False,
                "account_id": str(data.get("id") or ""),
                "account_name": str(data.get("name") or ""),
                "raw": data,
            }
        except Exception as exc:
            logger.warning("meta_graph.verify_token failed: %s", exc)
            return {"ok": False, "stub": False, "error": self._short_error(exc)}

    def publish_page_post(
        self, *, page_id: str, message: str, access_token: str | None = None
    ) -> dict[str, Any]:
        tok = (access_token or self.access_token or "").strip()
        if not tok or not page_id:
            return {"ok": False, "error": "missing_token_or_page"}
        try:
            data = self._post(f"/{page_id}/feed", {"message": message, "access_token": tok})
            external_id = str(data.get("id") or "")
            if not external_id:
                return {"ok": False, "error": "facebook_returned_no_post_id"}
            return {
                "ok": True,
                "stub": False,
                "external_id": external_id,
                "raw": data,
            }
        except Exception as exc:
            logger.warning("meta_graph.publish_page_post failed: %s", exc)
            return {"ok": False, "stub": False, "error": self._short_error(exc)}

    def publish_instagram_media(
        self,
        *,
        ig_user_id: str,
        caption: str,
        image_url: str,
        access_token: str | None = None,
    ) -> dict[str, Any]:
        """Publish an image post to an Instagram Business account (2-step)."""
        tok = (access_token or self.access_token or "").strip()
        if not tok or not ig_user_id or not image_url:
            return {"ok": False, "error": "missing_instagram_params"}
        try:
            container = self._post(
                f"/{ig_user_id}/media",
                {"image_url": image_url, "caption": caption, "access_token": tok},
            )
            creation_id = str(container.get("id") or "")
            if not creation_id:
                return {"ok": False, "error": "instagram_container_failed"}
            published = self._post(
                f"/{ig_user_id}/media_publish",
                {"creation_id": creation_id, "access_token": tok},
            )
            return {
                "ok": True,
                "stub": False,
                "external_id": str(published.get("id") or creation_id),
                "raw": published,
            }
        except Exception as exc:
            logger.warning("meta_graph.publish_instagram_media failed: %s", exc)
            return {"ok": False, "stub": False, "error": self._short_error(exc)}

    def send_whatsapp_text(
        self,
        *,
        phone_number_id: str,
        to: str,
        body: str,
        access_token: str | None = None,
    ) -> dict[str, Any]:
        tok = (access_token or self.access_token or "").strip()
        if not tok or not phone_number_id or not to:
            return {"ok": False, "error": "missing_whatsapp_params"}
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": body},
        }
        try:
            data = self._post_json(f"/{phone_number_id}/messages", payload, access_token=tok)
            messages = data.get("messages") or []
            external_id = ""
            if messages and isinstance(messages[0], dict):
                external_id = str(messages[0].get("id") or "")
            if not external_id:
                return {"ok": False, "error": "whatsapp_returned_no_message_id"}
            return {"ok": True, "stub": False, "external_id": external_id, "raw": data}
        except Exception as exc:
            logger.warning("meta_graph.send_whatsapp_text failed: %s", exc)
            return {"ok": False, "stub": False, "error": self._short_error(exc)}

    def get_ad_insights(self, ad_id: str, access_token: str | None = None) -> dict[str, Any]:
        """Fetch real lifetime insights for a Meta ad account ad ID."""
        tok = (access_token or self.access_token or "").strip()
        if not tok or not ad_id:
            return {"ok": False, "error": "missing_token_or_ad_id"}
        try:
            data = self._get(
                f"/{ad_id}/insights",
                {
                    "fields": "impressions,reach,clicks,spend,actions",
                    "access_token": tok,
                },
            )
        except Exception as exc:
            logger.warning("meta_graph.get_ad_insights failed: %s", exc)
            return {"ok": False, "error": self._short_error(exc)}
        rows = data.get("data")
        if not isinstance(rows, list) or not rows:
            return {
                "ok": True,
                "empty": True,
                "metrics": {
                    "impressions": 0,
                    "reach": 0,
                    "clicks": 0,
                    "leads": 0,
                    "spend": 0.0,
                },
                "raw": data,
            }
        row = rows[0] if isinstance(rows[0], dict) else {}

        def _int(value: Any) -> int:
            try:
                return int(float(value or 0))
            except (TypeError, ValueError):
                return 0

        leads = 0
        for action in row.get("actions") or []:
            if not isinstance(action, dict):
                continue
            action_type = str(action.get("action_type") or "").lower()
            if "lead" in action_type:
                leads += _int(action.get("value") or action.get("action_value"))
        try:
            spend = float(row.get("spend") or 0)
        except (TypeError, ValueError):
            spend = 0.0
        return {
            "ok": True,
            "empty": False,
            "metrics": {
                "impressions": _int(row.get("impressions")),
                "reach": _int(row.get("reach")),
                "clicks": _int(row.get("clicks")),
                "leads": leads,
                "spend": spend,
            },
            "raw": data,
        }

    def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        url = f"{graph_base()}{path}?{urlencode(params)}"
        req = Request(url, method="GET", headers={"Accept": "application/json"})
        return self._request(req)

    def _post(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        url = f"{graph_base()}{path}"
        body = urlencode(params).encode("utf-8")
        req = Request(
            url,
            data=body,
            method="POST",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        return self._request(req)

    def _post_json(
        self, path: str, payload: dict[str, Any], *, access_token: str
    ) -> dict[str, Any]:
        url = f"{graph_base()}{path}?{urlencode({'access_token': access_token})}"
        body = json.dumps(payload).encode("utf-8")
        req = Request(
            url,
            data=body,
            method="POST",
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        return self._request(req)

    @staticmethod
    def _short_error(exc: Exception | str) -> str:
        """Keep the Graph error message without leaking request parameters."""
        text = str(exc)
        if isinstance(exc, RuntimeError) and "Graph HTTP" in text:
            _, _, detail = text.partition(": ")
            try:
                parsed = json.loads(detail)
                error = parsed.get("error") if isinstance(parsed, dict) else None
                if isinstance(error, dict):
                    message = str(error.get("message") or "").strip()
                    code = error.get("code")
                    subcode = error.get("error_subcode")
                    if message:
                        suffix = f" (code {code}"
                        if subcode:
                            suffix += f", subcode {subcode}"
                        suffix += ")"
                        return f"{message}{suffix}"
            except (ValueError, TypeError):
                pass
        return text[:500]

    @classmethod
    def _request(cls, req: Request) -> dict[str, Any]:
        try:
            with urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw) if raw else {}
                if not isinstance(data, dict):
                    return {"data": data}
                return data
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:800]
            raise RuntimeError(f"Graph HTTP {exc.code}: {detail}") from exc
        except URLError as exc:
            raise RuntimeError(f"Graph network error: {exc.reason}") from exc
