"""Free-tier / trial AI request limits and upgrade prompts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from django.conf import settings
from django.utils import timezone

FREE_PLAN_CODES = frozenset({"free", ""})


@dataclass(frozen=True, slots=True)
class FreeTierDecision:
    is_free: bool
    allowed: bool
    used: int
    limit: int
    remaining: int
    upgrade_url: str
    max_tokens: int
    on_trial: bool = False
    trial_expired: bool = False


def trial_days() -> int:
    return max(1, int(getattr(settings, "TRIAL_DAYS", 30) or 30))


def free_ai_request_limit() -> int:
    return max(1, int(getattr(settings, "FREE_AI_REQUEST_LIMIT", 5) or 5))


def free_ai_max_tokens() -> int:
    return max(64, int(getattr(settings, "FREE_AI_MAX_TOKENS", 180) or 180))


def trial_ai_request_limit() -> int:
    return max(1, int(getattr(settings, "TRIAL_AI_REQUEST_LIMIT", 100) or 100))


def upgrade_url() -> str:
    base = (getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000").rstrip("/")
    return f"{base}/billing"


def _month_start(now: datetime | None = None) -> datetime:
    current = now or timezone.now()
    return current.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def organization_plan(organization_id: UUID | str | None) -> str:
    if not organization_id:
        return "free"
    from apps.organizations.infrastructure.models import Organization

    try:
        org = Organization.objects.only("plan").get(pk=organization_id)
    except Organization.DoesNotExist:
        return "free"
    return (org.plan or "free").strip().lower()


def is_free_plan(plan: str | None) -> bool:
    return (plan or "free").strip().lower() in FREE_PLAN_CODES


def active_trial(organization_id: UUID | str | None) -> bool:
    """True when the org has an active TRIALING subscription that has not ended."""
    if not organization_id:
        return False
    from django.db.models import Q

    from apps.billing.infrastructure.models import Subscription

    now = timezone.now()
    return (
        Subscription.objects.filter(
            organization_id=organization_id,
            status=Subscription.Status.TRIALING,
        )
        .filter(Q(trial_end__isnull=True) | Q(trial_end__gt=now))
        .exists()
    )


def active_paid_subscription(organization_id: UUID | str | None) -> bool:
    if not organization_id:
        return False
    from apps.billing.infrastructure.models import Subscription

    return Subscription.objects.filter(
        organization_id=organization_id,
        status=Subscription.Status.ACTIVE,
    ).exists()


def trial_ended(organization_id: UUID | str | None) -> bool:
    """True when the workspace trial has ended and no paid plan replaced it.

    After the 30-day trial, access continues on a paid plan. Until that
    subscription is active we gate AI work with a clear upgrade prompt instead
    of silently dropping the workspace onto the tiny free tier.
    """
    if not organization_id:
        return False
    from django.db.models import Q

    from apps.billing.infrastructure.models import Subscription

    if active_paid_subscription(organization_id):
        return False
    now = timezone.now()
    return (
        Subscription.objects.filter(
            organization_id=organization_id,
            status__in=[Subscription.Status.TRIALING, Subscription.Status.PAST_DUE],
        )
        .filter(Q(trial_end__isnull=False) & Q(trial_end__lte=now))
        .exists()
    )


def count_ai_requests(organization_id: UUID | str, *, since: datetime | None = None) -> int:
    from apps.dashboard.infrastructure.models import AiUsageRecord

    qs = AiUsageRecord.objects.filter(organization_id=organization_id)
    if since is not None:
        qs = qs.filter(created_at__gte=since)
    return qs.count()


def evaluate_free_tier(organization_id: UUID | str | None) -> FreeTierDecision:
    limit = free_ai_request_limit()
    url = upgrade_url()
    paid_max = int(getattr(settings, "AI_MAX_TOKENS", 1024) or 1024)
    if not organization_id:
        return FreeTierDecision(
            is_free=True,
            allowed=True,
            used=0,
            limit=limit,
            remaining=limit,
            upgrade_url=url,
            max_tokens=free_ai_max_tokens(),
            on_trial=False,
        )

    on_trial = active_trial(organization_id)
    if on_trial:
        trial_limit = trial_ai_request_limit()
        trial_used = count_ai_requests(organization_id, since=_month_start())
        return FreeTierDecision(
            is_free=False,
            allowed=trial_used < trial_limit,
            used=trial_used,
            limit=trial_limit,
            remaining=max(0, trial_limit - trial_used),
            upgrade_url=url,
            max_tokens=paid_max,
            on_trial=True,
        )

    if trial_ended(organization_id):
        return FreeTierDecision(
            is_free=True,
            allowed=False,
            used=0,
            limit=0,
            remaining=0,
            upgrade_url=url,
            max_tokens=free_ai_max_tokens(),
            on_trial=False,
            trial_expired=True,
        )

    free = not active_paid_subscription(organization_id)
    used = count_ai_requests(organization_id, since=_month_start()) if free else 0
    remaining = max(0, limit - used) if free else limit
    return FreeTierDecision(
        is_free=free,
        allowed=(not free) or used < limit,
        used=used,
        limit=limit,
        remaining=remaining,
        upgrade_url=url,
        max_tokens=free_ai_max_tokens() if free else paid_max,
        on_trial=False,
    )


def upgrade_footer(*, remaining: int | None = None, blocked: bool = False) -> str:
    url = upgrade_url()
    days = trial_days()
    if blocked:
        return f"\n\n---\n**Free plan limit reached.** Start a {days}-day trial: [{url}]({url})"
    left = (
        f" ({remaining} free AI request{'s' if remaining != 1 else ''} left this month)"
        if remaining is not None
        else ""
    )
    return f"\n\n---\n*Free plan{left}. Start a {days}-day trial:* [{url}]({url})"


def blocked_upgrade_reply(user_content: str = "", *, trial_expired: bool = False) -> str:
    preview = user_content.strip()[:120]
    asked = f'\n\n> You asked: "{preview}"' if preview else ""
    days = trial_days()
    if trial_expired:
        return (
            f"**Your {days}-day trial has ended.**{asked}\n\n"
            f"Your workspace data is safe. Continue with paid access to keep using "
            f"Novixa AI and your AI employees:\n\n"
            f"{upgrade_url()}"
        )
    return (
        f"**Free plan limit reached.** You've used your free AI requests for this month."
        f"{asked}\n\n"
        f"Continue with a **{days}-day trial**, then keep going on a paid plan:\n"
        f"{upgrade_url()}"
    )


def minimize_free_reply(text: str, *, remaining: int | None = None) -> str:
    """Keep free-tier answers short and always end with an upgrade CTA."""
    cleaned = (text or "").strip()
    if len(cleaned) > 420:
        cleaned = cleaned[:400].rstrip() + "…"
    parts = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
    if len(parts) > 2:
        cleaned = "\n\n".join(parts[:2])
        if not cleaned.endswith("…"):
            cleaned += "…"
    return f"{cleaned}{upgrade_footer(remaining=remaining)}"


def record_ai_usage(
    organization_id: UUID | str,
    *,
    tokens: int = 0,
    feature: str = "assistant",
    model: str | None = None,
) -> None:
    from apps.dashboard.infrastructure.models import AiUsageRecord
    from infrastructure.ai.client import chat_model_name

    AiUsageRecord.objects.create(
        organization_id=organization_id,
        tokens=max(0, int(tokens or 0)),
        model=model or chat_model_name(),
        feature=feature,
    )


def resolve_completion_max_tokens(organization_id: UUID | str | None = None, **_: Any) -> int:
    decision = evaluate_free_tier(organization_id)
    return decision.max_tokens
