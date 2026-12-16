"""Admin SMS alerts for new signups.

The admin number is configured with ``ADMIN_NOTIFICATION_PHONE`` and the SMS is
sent through the same Winlib merchant account as OTP codes. Notifications are
best-effort: a gateway failure is logged and never breaks registration.
"""

from __future__ import annotations

import logging
from uuid import uuid4

from django.conf import settings
from django.utils import timezone

from apps.accounts.application.phone import normalize_liberian_phone
from infrastructure.external.winlib import WinlibClient

logger = logging.getLogger("apps.accounts")

SMS_LIMIT = 160


def _clip(value: str, limit: int) -> str:
    text = " ".join((value or "").split())
    return text if len(text) <= limit else text[:limit].rstrip()


def build_signup_message(
    *,
    name: str,
    organization: str,
    subscription: str,
    when: str,
) -> str:
    """ASCII-only message so it fits one GSM-7 SMS segment."""
    message = (
        f"New Novixa signup: {_clip(name or 'Unknown', 40)}"
        f" | Org: {_clip(organization or 'Personal', 40)}"
        f" | Plan: {_clip(subscription or 'Free', 20)}"
        f" | {when} UTC"
    )
    return message[:SMS_LIMIT]


def notify_admin_new_user(
    *,
    name: str,
    organization: str = "",
    subscription: str = "",
) -> None:
    """Send one SMS to the admin number; safe to call from any signup path."""
    raw_phone = (getattr(settings, "ADMIN_NOTIFICATION_PHONE", "") or "").strip()
    if not raw_phone:
        return
    try:
        phone = normalize_liberian_phone(raw_phone)
    except Exception:
        logger.warning("Admin notification phone is invalid: %s", raw_phone)
        return

    client = WinlibClient()
    if not client.is_configured:
        return

    message = build_signup_message(
        name=name,
        organization=organization,
        subscription=subscription,
        when=timezone.now().strftime("%Y-%m-%d %H:%M"),
    )
    try:
        result = client.send_sms(
            destination=phone,
            message=message,
            sender_id=getattr(settings, "WINLIB_SMS_SENDER_ID", "") or "",
            idempotency_key=f"signup:{uuid4().hex}",
        )
        logger.info(
            "Admin signup SMS submitted",
            extra={"status": str(result.get("status") or ""), "id": str(result.get("id") or "")},
        )
    except Exception:
        logger.exception("Admin signup SMS failed")
