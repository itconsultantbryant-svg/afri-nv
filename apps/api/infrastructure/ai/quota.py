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


def settings_usage_url() -> str:
    base = (getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000").rstrip("/")
    return f"{base}/settings#ai-usage"


# Monthly/daily AI token allowances by plan code (subscription code or the
# coarse organization bucket). Positive Plan.features values override these.
PLAN_TOKEN_LIMITS: dict[str, tuple[int, int]] = {
    "free": (20_000, 5_000),
    "solo": (200_000, 20_000),
    "starter": (200_000, 20_000),
    "business": (1_000_000, 100_000),
    "pro": (1_000_000, 100_000),
    "agency": (3_000_000, 300_000),
    "enterprise": (3_000_000, 300_000),
}


@dataclass(frozen=True, slots=True)
class TokenQuotaDecision:
    allowed: bool
    daily_used: int
    daily_limit: int
    monthly_used: int
    monthly_limit: int
    blocked_reason: str
    plan_code: str
    upgrade_url: str
    settings_url: str


def _org_plan_context(organization_id: UUID | str) -> tuple[str, dict, dict]:
    """Return (plan_code, plan_features, business_context) for an org."""
    from apps.billing.infrastructure.models import Subscription
    from apps.organizations.infrastructure.models import Organization

    org = Organization.objects.only("plan", "business_context").get(pk=organization_id)
    sub = (
        Subscription.objects.filter(organization_id=organization_id)
        .exclude(status=Subscription.Status.CANCELLED)
        .select_related("plan")
        .order_by("-created_at")
        .first()
    )
    if sub is not None:
        return sub.plan.code, (sub.plan.features or {}), (org.business_context or {})
    return (org.plan or "free"), {}, (org.business_context or {})


def token_limits(organization_id: UUID | str) -> tuple[int, int]:
    """Return (monthly_limit, daily_limit). 0 means unlimited."""
    plan_code, features, _context = _org_plan_context(organization_id)
    default_monthly, default_daily = PLAN_TOKEN_LIMITS.get(plan_code, PLAN_TOKEN_LIMITS["free"])
    try:
        monthly = int(features.get("ai_tokens") or 0)
    except (TypeError, ValueError):
        monthly = 0
    try:
        daily = int(features.get("ai_tokens_daily") or 0)
    except (TypeError, ValueError):
        daily = 0
    # -1/0 mean "not configured" → use the plan's standard allowance.
    monthly = monthly if monthly > 0 else default_monthly
    daily = daily if daily > 0 else default_daily
    env_monthly = int(getattr(settings, "AI_MONTHLY_TOKEN_LIMIT", 0) or 0)
    env_daily = int(getattr(settings, "AI_DAILY_TOKEN_LIMIT", 0) or 0)
    if env_monthly > 0:
        monthly = min(monthly, env_monthly)
    if env_daily > 0:
        daily = min(daily, env_daily)
    return monthly, daily


def token_usage(organization_id: UUID | str, *, now: datetime | None = None) -> tuple[int, int]:
    """Return (tokens_today, tokens_this_month)."""
    from django.db.models import Sum

    from apps.dashboard.infrastructure.models import AiUsageRecord

    current = now or timezone.now()
    day_start = current.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = day_start.replace(day=1)
    qs = AiUsageRecord.objects.filter(organization_id=organization_id)
    daily = qs.filter(created_at__gte=day_start).aggregate(total=Sum("tokens"))["total"] or 0
    monthly = qs.filter(created_at__gte=month_start).aggregate(total=Sum("tokens"))["total"] or 0
    return int(daily), int(monthly)


def custom_daily_limit(organization_id: UUID | str) -> int:
    from apps.organizations.infrastructure.models import Organization

    ctx = (
        Organization.objects.filter(pk=organization_id)
        .values_list("business_context", flat=True)
        .first()
        or {}
    )
    try:
        return max(0, int((ctx or {}).get("ai_daily_token_limit") or 0))
    except (TypeError, ValueError):
        return 0


def evaluate_token_quota(organization_id: UUID | str | None) -> TokenQuotaDecision:
    """Check the subscription's monthly allowance and the daily cap."""
    url = upgrade_url()
    usage_settings = settings_usage_url()
    if not organization_id:
        return TokenQuotaDecision(
            allowed=True,
            daily_used=0,
            daily_limit=0,
            monthly_used=0,
            monthly_limit=0,
            blocked_reason="",
            plan_code="free",
            upgrade_url=url,
            settings_url=usage_settings,
        )

    plan_code, _features, _context = _org_plan_context(organization_id)
    monthly_limit, daily_limit = token_limits(organization_id)
    custom = custom_daily_limit(organization_id)
    if custom and (daily_limit <= 0 or custom < daily_limit):
        daily_limit = custom
    daily_used, monthly_used = token_usage(organization_id)

    blocked = ""
    if daily_limit > 0 and daily_used >= daily_limit:
        blocked = "daily"
    elif monthly_limit > 0 and monthly_used >= monthly_limit:
        blocked = "monthly"
    return TokenQuotaDecision(
        allowed=not blocked,
        daily_used=daily_used,
        daily_limit=daily_limit,
        monthly_used=monthly_used,
        monthly_limit=monthly_limit,
        blocked_reason=blocked,
        plan_code=plan_code,
        upgrade_url=url,
        settings_url=usage_settings,
    )


def usage_limit_reply(decision: TokenQuotaDecision) -> str:
    """Assistant-visible message; the web client opens the limit dialog on the marker."""
    reason = decision.blocked_reason or "daily"
    limit = decision.daily_limit if reason == "daily" else decision.monthly_limit
    reset = (
        "Your daily allowance resets at midnight UTC."
        if reason == "daily"
        else "Your monthly allowance resets on the 1st."
    )
    return (
        f"[usage-limit] You've reached your **{reason} AI token limit** "
        f"({limit:,} tokens). {reset} You can raise your daily cap or upgrade your plan in "
        f"Settings → AI usage: {decision.settings_url}"
    )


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
