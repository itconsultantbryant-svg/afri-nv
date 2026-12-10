"""WinAggregator (Winlib) payments client.

Winlib collects MTN MoMo, Orange Money, and card payments in Liberia through a
single merchant API. Docs: https://winaggregator.com/#/docs
OpenAPI: https://winaggregator.com/api/v1/openapi.json

Amounts are integer minor units (1000 = 10.00) and requests must carry a unique
``Idempotency-Key`` header so retries never charge a customer twice.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any

import httpx
from django.conf import settings

DEFAULT_BASE_URL = "https://winaggregator.com/api/v1"
WEBHOOK_TOLERANCE_SECONDS = 300


class WinlibError(RuntimeError):
    """Raised when Winlib rejects a request or is unreachable."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(slots=True)
class WinlibPayment:
    id: str
    status: str
    provider: str
    amount: int
    currency: str
    external_id: str
    raw: dict[str, Any]

    @property
    def client_secret(self) -> str:
        return str(self.raw.get("client_secret") or "")

    @property
    def publishable_key(self) -> str:
        return str(self.raw.get("publishable_key") or "")


class WinlibClient:
    """Thin, synchronous client for the Winlib merchant API."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self.api_key = (
            api_key if api_key is not None else getattr(settings, "WINLIB_API_KEY", "")
        ) or ""
        self.base_url = (
            base_url or getattr(settings, "WINLIB_BASE_URL", "") or DEFAULT_BASE_URL
        ).rstrip("/")
        self.timeout = int(getattr(settings, "WINLIB_TIMEOUT", 20) or 20)

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> Any:
        if not self.is_configured:
            raise WinlibError("WINLIB_API_KEY is not configured.")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key[:200]
        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                headers=headers,
                json=json,
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise WinlibError("Winlib is unreachable. Try again shortly.") from exc
        if response.status_code >= 400:
            message = ""
            try:
                body = response.json()
                error = body.get("error") if isinstance(body, dict) else None
                message = str(
                    (error or {}).get("message") if isinstance(error, dict) else error or ""
                )
            except ValueError:
                message = response.text[:200]
            raise WinlibError(
                message or f"Winlib rejected the request ({response.status_code}).",
                status_code=response.status_code,
            )
        if not response.content:
            return {}
        try:
            return response.json()
        except ValueError:
            return {}

    def create_payment(
        self,
        *,
        provider: str,
        amount_cents: int,
        currency: str,
        external_id: str,
        phone: str = "",
        idempotency_key: str | None = None,
    ) -> WinlibPayment:
        """Create a collection. Provider is ``mtn``, ``orange`` or ``stripe``."""
        payload: dict[str, Any] = {
            "provider": provider,
            "amount": int(amount_cents),
            "currency": currency.upper(),
            "external_id": external_id,
        }
        if phone:
            payload["phone"] = phone
        data = self._request(
            "POST",
            "/payments",
            json=payload,
            idempotency_key=idempotency_key or external_id,
        )
        if not isinstance(data, dict) or not data.get("id"):
            raise WinlibError("Winlib did not return a payment id.")
        return WinlibPayment(
            id=str(data["id"]),
            status=str(data.get("status") or "queued"),
            provider=str(data.get("provider") or provider),
            amount=int(data.get("amount") or amount_cents),
            currency=str(data.get("currency") or currency),
            external_id=str(data.get("external_id") or external_id),
            raw=data,
        )

    def get_payment(self, payment_id: str) -> WinlibPayment:
        data = self._request("GET", f"/payments/{payment_id}")
        if not isinstance(data, dict):
            raise WinlibError("Unexpected Winlib payment response.")
        return WinlibPayment(
            id=str(data.get("id") or payment_id),
            status=str(data.get("status") or "unknown"),
            provider=str(data.get("provider") or ""),
            amount=int(data.get("amount") or 0),
            currency=str(data.get("currency") or ""),
            external_id=str(data.get("external_id") or ""),
            raw=data,
        )

    def balances(self) -> list[dict[str, Any]]:
        data = self._request("GET", "/balances")
        return data if isinstance(data, list) else []

    def send_sms(
        self,
        *,
        destination: str,
        message: str,
        sender_id: str = "",
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Send one SMS (max 160 chars). Returns ``{status, id}`` from Winlib."""
        payload: dict[str, Any] = {
            "destination": destination,
            "message": message[:160],
        }
        if sender_id:
            payload["sender_id"] = sender_id[:10]
        data = self._request("POST", "/sms", json=payload, idempotency_key=idempotency_key)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def verify_webhook_signature(
        raw_body: bytes,
        timestamp: str | None,
        signature: str | None,
        *,
        secret: str | None = None,
        tolerance: int = WEBHOOK_TOLERANCE_SECONDS,
    ) -> bool:
        """Check ``X-Winlib-Signature`` = hex HMAC-SHA256(secret, timestamp + "." + body)."""
        resolved = (
            secret if secret is not None else getattr(settings, "WINLIB_WEBHOOK_SECRET", "")
        ) or ""
        stamp = str(timestamp or "")
        provided = str(signature or "")
        if not resolved or not stamp.isdigit() or not provided:
            return False
        if abs(time.time() - int(stamp)) > tolerance:
            return False
        expected = hmac.new(
            resolved.encode("utf-8"),
            stamp.encode("utf-8") + b"." + raw_body,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(provided, expected)
