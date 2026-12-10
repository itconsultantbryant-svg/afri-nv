from __future__ import annotations

from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.billing.infrastructure.models import Plan, Subscription
from apps.organizations.infrastructure.models import Organization
from infrastructure.ai.catalog import model_catalog, model_info
from infrastructure.ai.client import resolve_chat_config
from infrastructure.ai.quota import evaluate_free_tier, trial_days


def _org_with_plan(slug: str) -> tuple[Organization, Plan]:
    org = Organization.objects.create(name=slug, slug=slug, plan="growth")
    plan = Plan.objects.create(code=f"plan-{slug}", name="Growth", amount_cents=14900)
    return org, plan


@pytest.mark.django_db
def test_expired_trial_blocks_ai_until_paid() -> None:
    org, plan = _org_with_plan("expired-ai")
    Subscription.objects.create(
        organization=org,
        plan=plan,
        status=Subscription.Status.TRIALING,
        trial_end=timezone.now() - timedelta(days=1),
    )

    decision = evaluate_free_tier(org.id)

    assert decision.allowed is False
    assert decision.trial_expired is True
    assert decision.on_trial is False


@pytest.mark.django_db
def test_active_trial_is_allowed() -> None:
    org, plan = _org_with_plan("active-trial")
    Subscription.objects.create(
        organization=org,
        plan=plan,
        status=Subscription.Status.TRIALING,
        trial_end=timezone.now() + timedelta(days=12),
    )

    decision = evaluate_free_tier(org.id)

    assert decision.allowed is True
    assert decision.on_trial is True
    assert decision.trial_expired is False


@pytest.mark.django_db
def test_paid_subscription_stays_allowed() -> None:
    org, plan = _org_with_plan("paid-plan")
    Subscription.objects.create(
        organization=org,
        plan=plan,
        status=Subscription.Status.ACTIVE,
        trial_end=timezone.now() - timedelta(days=40),
    )

    decision = evaluate_free_tier(org.id)

    assert decision.allowed is True
    assert decision.is_free is False
    assert decision.trial_expired is False


def test_trial_defaults_to_thirty_days() -> None:
    assert trial_days() == 30


@override_settings(
    AI_PROVIDER="muse_spark",
    MUSE_SPARK_API_KEY="test-key",
    MUSE_SPARK_BASE_URL="https://openrouter.ai/api/v1",
    MUSE_SPARK_MODEL="meta/muse-spark-open",
)
def test_muse_spark_provider_resolution() -> None:
    config = resolve_chat_config()

    assert config.provider == "muse_spark"
    assert config.api_key == "test-key"
    assert config.base_url == "https://openrouter.ai/api/v1"
    assert config.model == "meta/muse-spark-open"
    assert config.configured is True


@override_settings(
    MUSE_SPARK_SELF_HOSTED=True,
    MUSE_SPARK_API_KEY="",
    MUSE_SPARK_BASE_URL="",
    AI_PROVIDER="muse_spark",
)
def test_self_hosted_muse_spark_uses_local_endpoint() -> None:
    config = resolve_chat_config()

    assert config.provider == "muse_spark_self_hosted"
    assert config.base_url == "http://localhost:30000/v1"
    assert config.api_key == "novixa-local"


def test_model_catalog_describes_muse_spark_open() -> None:
    catalog = model_catalog()
    spec = catalog[0]

    assert spec["name"] == "Muse Spark Open"
    assert spec["parameters_total"] == "816B"
    assert spec["parameters_active"] == "42B"
    assert spec["context_window"] == 1_048_576
    assert "image" in spec["input_modalities"]

    info = model_info(configured=True, provider="muse_spark", model_id="muse-spark-1.3")
    assert info["configured"] is True
    assert info["context_window"] == 1_048_576
    assert info["serving_mode"] == "hosted"
