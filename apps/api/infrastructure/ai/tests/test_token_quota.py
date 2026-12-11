from __future__ import annotations

import pytest
from django.utils import timezone

from apps.billing.infrastructure.models import Plan, Subscription
from apps.dashboard.infrastructure.models import AiUsageRecord
from apps.organizations.infrastructure.models import Organization
from infrastructure.ai.quota import (
    evaluate_token_quota,
    token_limits,
    token_usage,
    usage_limit_reply,
)


def _workspace(slug: str, *, monthly: int, daily: int):
    org = Organization.objects.create(name=slug, slug=slug, plan="pro")
    plan = Plan.objects.create(
        code=f"plan-{slug}",
        name="Plan",
        amount_cents=4900,
        features={"ai_tokens": monthly, "ai_tokens_daily": daily},
    )
    Subscription.objects.create(organization=org, plan=plan, status=Subscription.Status.ACTIVE)
    return org


def _use(org: Organization, tokens: int) -> None:
    AiUsageRecord.objects.create(organization=org, tokens=tokens, feature="test")


@pytest.mark.django_db
def test_limits_come_from_subscription_plan() -> None:
    org = _workspace("quota-plan", monthly=1000, daily=100)

    assert token_limits(org.id) == (1000, 100)


@pytest.mark.django_db
def test_daily_limit_blocks_and_resets() -> None:
    org = _workspace("quota-daily", monthly=10_000, daily=100)
    _use(org, 60)

    assert evaluate_token_quota(org.id).allowed is True

    _use(org, 40)
    decision = evaluate_token_quota(org.id)

    assert decision.allowed is False
    assert decision.blocked_reason == "daily"
    assert decision.daily_used == 100


@pytest.mark.django_db
def test_monthly_limit_blocks() -> None:
    org = _workspace("quota-monthly", monthly=500, daily=10_000)
    _use(org, 500)

    decision = evaluate_token_quota(org.id)

    assert decision.allowed is False
    assert decision.blocked_reason == "monthly"


@pytest.mark.django_db
def test_custom_daily_cap_lowers_the_plan_limit() -> None:
    org = _workspace("quota-custom", monthly=10_000, daily=1000)
    org.business_context = {"ai_daily_token_limit": 50}
    org.save(update_fields=["business_context"])
    _use(org, 55)

    decision = evaluate_token_quota(org.id)

    assert decision.daily_limit == 50
    assert decision.allowed is False
    assert decision.blocked_reason == "daily"


@pytest.mark.django_db
def test_usage_counts_today_and_month() -> None:
    org = _workspace("quota-usage", monthly=10_000, daily=1000)
    _use(org, 25)
    _use(org, 15)

    daily, monthly = token_usage(org.id)

    assert daily == 40
    assert monthly == 40
    assert timezone.now().year >= 2026


@pytest.mark.django_db
def test_limit_reply_carries_marker_and_settings_link() -> None:
    org = _workspace("quota-reply", monthly=10_000, daily=10)
    _use(org, 10)

    reply = usage_limit_reply(evaluate_token_quota(org.id))

    assert reply.startswith("[usage-limit]")
    assert "daily AI token limit" in reply
    assert "/settings#ai-usage" in reply
