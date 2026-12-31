"""Billing application services."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from apps.billing.application.dto import InvoiceDTO, PlanDTO, SubscriptionDTO, UsageDTO
from apps.billing.domain.exceptions import (
    CouponInvalidError,
    PaymentProviderUnavailableError,
    PaymentRequestInvalidError,
    PaymentRequestNotFoundError,
    PlanNotFoundError,
)
from apps.billing.infrastructure.models import (
    Coupon,
    Invoice,
    PaymentEvent,
    PaymentIntent,
    PaymentRequest,
    Plan,
    Subscription,
    UsageRecord,
)
from apps.billing.interfaces.serializers.serializers import InvoiceSerializer
from apps.core.domain.exceptions import ValidationError
from apps.organizations.domain.entities import MembershipRole
from apps.organizations.domain.exceptions import InsufficientRoleError, NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.organizations.infrastructure.models import Membership, Organization
from infrastructure.external.dodo import DodoPaymentsClient
from infrastructure.external.winlib import WinlibClient, WinlibError

logger = logging.getLogger(__name__)

# Seeding writes to Neon on every catalog/plan read unless it is guarded. The
# flags below keep reads on the hot path side-effect free on warm instances.
_PLANS_SEEDED_CACHE_KEY = "billing:plans_seeded:v5"
_PUBLIC_CATALOG_CACHE_KEY = "billing:public_catalog:v5"
_PUBLIC_CATALOG_TTL = 300


def _cache_get(key: str):
    try:
        return cache.get(key)
    except Exception:
        logger.warning("Billing cache get failed; continuing without cache", exc_info=True)
        return None


def _cache_set(key: str, value, timeout: int) -> None:
    try:
        cache.set(key, value, timeout)
    except Exception:
        logger.warning("Billing cache set failed; continuing without cache", exc_info=True)


def _cache_delete(key: str) -> None:
    try:
        cache.delete(key)
    except Exception:
        logger.warning("Billing cache delete failed; continuing without cache", exc_info=True)


# Canonical plan catalog. Public tiers are Solo / Business / Agency. Legacy
# Starter, Pro, and Business ($299) plans stay in the database for existing
# subscriptions, but are hidden from public pricing and new checkouts.
DEFAULT_PLANS = [
    {
        "code": "solo",
        "name": "Solo",
        "amount_cents": 1900,
        "interval": "month",
        "trial_days": 14,
        "features": {
            "public": True,
            "interval": "month",
            "seats": 1,
            "ai_tokens": 200000,
            "ai_tokens_daily": 20000,
            "unlimited_trial": True,
            "tagline": "For one operator who wants AI doing the busywork.",
            "highlights": [
                "1 workspace seat",
                "AI Assistant + knowledge base",
                "Workflow Studio and automations",
                "Email support",
            ],
        },
    },
    {
        "code": "solo_annual",
        "name": "Solo Annual",
        "amount_cents": 19000,
        "interval": "year",
        "trial_days": 14,
        "features": {
            "public": True,
            "annual": True,
            "interval": "year",
            "base_plan": "solo",
            "seats": 1,
            "ai_tokens": 200000,
            "ai_tokens_daily": 20000,
            "unlimited_trial": True,
            "tagline": "Solo billed yearly — two months free.",
            "highlights": [
                "1 workspace seat",
                "AI Assistant + knowledge base",
                "Workflow Studio and automations",
                "Email support",
                "2 months free vs monthly",
            ],
        },
    },
    {
        "code": "business",
        "name": "Business",
        "amount_cents": 4900,
        "interval": "month",
        "trial_days": 14,
        "features": {
            "public": True,
            "highlighted": True,
            "interval": "month",
            "seats": 10,
            "ai_tokens": 1000000,
            "ai_tokens_daily": 100000,
            "unlimited_trial": True,
            "tagline": "For small teams running sales, support, and delivery together.",
            "highlights": [
                "Up to 10 seats",
                "CRM, Support inbox, and Marketing Studio",
                "Shared knowledge and automations",
                "Priority email support",
            ],
        },
    },
    {
        "code": "business_annual",
        "name": "Business Annual",
        "amount_cents": 49000,
        "interval": "year",
        "trial_days": 14,
        "features": {
            "public": True,
            "highlighted": True,
            "annual": True,
            "interval": "year",
            "base_plan": "business",
            "seats": 10,
            "ai_tokens": 1000000,
            "ai_tokens_daily": 100000,
            "unlimited_trial": True,
            "tagline": "Business billed yearly — two months free.",
            "highlights": [
                "Up to 10 seats",
                "CRM, Support inbox, and Marketing Studio",
                "Shared knowledge and automations",
                "Priority email support",
                "2 months free vs monthly",
            ],
        },
    },
    {
        "code": "agency",
        "name": "Agency",
        "amount_cents": 9900,
        "interval": "month",
        "trial_days": 14,
        "features": {
            "public": True,
            "interval": "month",
            "seats": 25,
            "ai_tokens": 3000000,
            "ai_tokens_daily": 300000,
            "unlimited_trial": True,
            "tagline": "For agencies and multi-client teams that need room to grow.",
            "highlights": [
                "Up to 25 seats",
                "Unlimited workspaces and organizations",
                "AI agents for client operations",
                "Assisted onboarding and priority support",
            ],
        },
    },
    {
        "code": "agency_annual",
        "name": "Agency Annual",
        "amount_cents": 99000,
        "interval": "year",
        "trial_days": 14,
        "features": {
            "public": True,
            "annual": True,
            "interval": "year",
            "base_plan": "agency",
            "seats": 25,
            "ai_tokens": 3000000,
            "ai_tokens_daily": 300000,
            "unlimited_trial": True,
            "tagline": "Agency billed yearly — two months free.",
            "highlights": [
                "Up to 25 seats",
                "Unlimited workspaces and organizations",
                "AI agents for client operations",
                "Assisted onboarding and priority support",
                "2 months free vs monthly",
            ],
        },
    },
    {
        "code": "starter",
        "name": "Starter (legacy)",
        "amount_cents": 2900,
        "interval": "month",
        "trial_days": 14,
        "features": {
            "public": False,
            "legacy": True,
            "seats": 5,
            "ai_tokens": -1,
            "unlimited_trial": True,
        },
    },
    {
        "code": "pro",
        "name": "Pro (legacy)",
        "amount_cents": 9900,
        "interval": "month",
        "trial_days": 14,
        "features": {
            "public": False,
            "legacy": True,
            "seats": 25,
            "ai_tokens": -1,
            "unlimited_trial": True,
        },
    },
    {
        "code": "business_legacy",
        "name": "Business (legacy)",
        "amount_cents": 29900,
        "interval": "month",
        "trial_days": 14,
        "features": {
            "public": False,
            "legacy": True,
            "seats": 100,
            "ai_tokens": -1,
            "unlimited_trial": True,
        },
    },
]


class BillingService:
    def __init__(
        self,
        membership_repository: AbstractMembershipRepository,
        dodo_client: DodoPaymentsClient | None = None,
        winlib_client: WinlibClient | None = None,
    ) -> None:
        self._memberships = membership_repository
        self._dodo = dodo_client or DodoPaymentsClient()
        self._winlib = winlib_client or WinlibClient()

    def seed_plans(self) -> None:
        # Fast path: plans already seeded and matches the canonical catalog.
        # This keeps catalog/plan reads from writing to Neon on every request.
        # Verify with one cheap read instead of trusting a cache flag alone:
        # a warm per-instance cache must never mask an empty/rolled-back DB.
        expected = {item["code"]: item["amount_cents"] for item in DEFAULT_PLANS}
        expected_intervals = {
            item["code"]: item.get("interval", Plan.Interval.MONTH) for item in DEFAULT_PLANS
        }
        trial_days = max(int(getattr(settings, "TRIAL_DAYS", 30) or 0), 1)
        if len(expected) == len(DEFAULT_PLANS):
            existing = dict(
                Plan.objects.filter(code__in=expected).values_list("code", "amount_cents")
            )
            existing_trials = dict(
                Plan.objects.filter(code__in=expected).values_list("code", "trial_days")
            )
            existing_intervals = dict(
                Plan.objects.filter(code__in=expected).values_list("code", "interval")
            )
            legacy_exists = Plan.objects.filter(code="business", amount_cents=29900).exists()
            existing_ai = {
                code: (features or {}).get("ai_tokens")
                for code, features in Plan.objects.filter(code__in=expected).values_list(
                    "code", "features"
                )
            }
            expected_ai = {
                item["code"]: item["features"].get("ai_tokens")
                for item in DEFAULT_PLANS
                if item["features"].get("public")
            }
            if (
                not legacy_exists
                and all(existing.get(code) == amount for code, amount in expected.items())
                and all(
                    existing_intervals.get(code) == interval
                    for code, interval in expected_intervals.items()
                )
                and all(existing_trials.get(code) == trial_days for code in expected)
                and all(existing_ai.get(code) == value for code, value in expected_ai.items())
            ):
                _cache_set(_PLANS_SEEDED_CACHE_KEY, 1, _PUBLIC_CATALOG_TTL)
                return

        # The original Business plan was $299/mo. Rename it before creating the
        # new $49 Business tier so existing subscriptions keep their entitlements.
        legacy_business = Plan.objects.filter(code="business", amount_cents=29900).first()
        if legacy_business is not None:
            if not Plan.objects.filter(code="business_legacy").exists():
                legacy_business.code = "business_legacy"
                legacy_business.name = "Business (legacy)"
                legacy_business.is_active = False
                legacy_business.save(update_fields=["code", "name", "is_active", "updated_at"])
            else:
                # A previous seed already created the archive row; hide the
                # duplicate instead of risking a unique-code conflict.
                legacy_business.is_active = False
                legacy_business.save(update_fields=["is_active", "updated_at"])

        trial_days = max(int(getattr(settings, "TRIAL_DAYS", 30) or 0), 1)
        for item in DEFAULT_PLANS:
            features = dict(item["features"])
            features.setdefault("public", False)
            Plan.objects.update_or_create(
                code=item["code"],
                defaults={
                    "name": item["name"],
                    "amount_cents": item["amount_cents"],
                    "currency": "usd",
                    "interval": item.get("interval", Plan.Interval.MONTH),
                    "trial_days": trial_days
                    if features.get("public")
                    else int(item.get("trial_days", trial_days)),
                    "features": features,
                    "is_active": True,
                },
            )
        self._ensure_trial_charge_schedule()
        _cache_set(_PLANS_SEEDED_CACHE_KEY, 1, _PUBLIC_CATALOG_TTL)
        _cache_delete(_PUBLIC_CATALOG_CACHE_KEY)

    def public_catalog(self) -> dict:
        """Plan + payment availability for the unauthenticated marketing site."""
        cached = _cache_get(_PUBLIC_CATALOG_CACHE_KEY)
        if cached is not None:
            return cached
        self.seed_plans()
        public_plans = [
            self._public_plan_dict(p)
            for p in Plan.objects.filter(is_active=True).order_by("amount_cents")
            if (p.features or {}).get("public")
        ]
        payload = {
            "currency": "usd",
            "plans": public_plans,
            "trial": {
                "days": int(getattr(settings, "TRIAL_DAYS", 30) or 0),
                "requires_card": bool(getattr(settings, "TRIAL_REQUIRES_CARD", True)),
            },
            "payment_methods": {
                "card": {
                    "enabled": bool(getattr(settings, "DODO_API_KEY", "")) or self._dodo.is_stub,
                    "label": "Card",
                },
                "mtn_momo": {
                    "enabled": bool(getattr(settings, "MTN_MOMO_NUMBER", ""))
                    or self._winlib.is_configured,
                    "label": "MTN Mobile Money",
                },
                "orange_money": {
                    "enabled": bool(getattr(settings, "ORANGE_MONEY_NUMBER", ""))
                    or self._winlib.is_configured,
                    "label": "Orange Money",
                },
            },
        }
        _cache_set(_PUBLIC_CATALOG_CACHE_KEY, payload, _PUBLIC_CATALOG_TTL)
        return payload

    def get_public_plan(self, plan_code: str) -> PlanDTO | None:
        """Resolve an active, publicly sold plan (used by registration)."""
        self.seed_plans()
        plan = Plan.objects.filter(code=(plan_code or "").strip().lower(), is_active=True).first()
        if plan is None or not (plan.features or {}).get("public"):
            return None
        return self._plan_dto(plan)

    @staticmethod
    def _public_plan_dict(plan: Plan) -> dict:
        features = plan.features or {}
        return {
            "id": str(plan.id),
            "code": plan.code,
            "name": plan.name,
            "amount_cents": plan.amount_cents,
            "currency": plan.currency,
            "interval": plan.interval,
            "trial_days": plan.trial_days,
            "tagline": features.get("tagline", ""),
            "features": features,
            "is_active": plan.is_active,
        }

    def start_trial(self, actor_id: UUID, organization_id: UUID, plan_code: str) -> dict:
        """Start a cardless trial when TRIAL_REQUIRES_CARD is disabled.

        Duplicate submits are idempotent: an existing trial on the same plan is
        returned unchanged instead of creating a second subscription.
        """
        self._require_owner_or_admin(actor_id, organization_id)
        requires_card = bool(getattr(settings, "TRIAL_REQUIRES_CARD", True))
        if requires_card:
            raise ValidationError(
                "This workspace requires a card before the trial can start. Use checkout instead."
            )
        plan = self.get_public_plan(plan_code)
        if plan is None:
            raise PlanNotFoundError()
        trial_days = int(getattr(settings, "TRIAL_DAYS", 30) or plan.trial_days or 30)
        if trial_days <= 0:
            raise ValidationError("Trials are not available right now.")

        existing = (
            Subscription.objects.filter(organization_id=organization_id)
            .exclude(status=Subscription.Status.CANCELLED)
            .select_related("plan")
            .order_by("-created_at")
            .first()
        )
        if existing is not None:
            if (
                existing.status == Subscription.Status.TRIALING
                and existing.plan_id == plan.id
                and existing.trial_end is not None
            ):
                return self._trial_payload(existing, trial_days)
            raise ValidationError("This workspace already has a subscription.")

        now = timezone.now()
        sub = Subscription.objects.create(
            organization_id=organization_id,
            plan_id=plan.id,
            status=Subscription.Status.TRIALING,
            current_period_start=now,
            current_period_end=now + timedelta(days=trial_days),
            trial_end=now + timedelta(days=trial_days),
            payment_method="none",
            auto_charge=False,
        )
        Organization.objects.filter(pk=organization_id).update(
            plan=self._organization_plan(plan.code)
        )
        return self._trial_payload(sub, trial_days)

    @staticmethod
    def _trial_payload(sub: Subscription, trial_days: int) -> dict:
        return {
            "subscription": BillingService._subscription_dto(sub),
            "plan_code": sub.plan.code,
            "trial_days": trial_days,
            "trial_end": sub.trial_end.isoformat() if sub.trial_end else None,
            "card_required": False,
            "requires_card": False,
        }

    @staticmethod
    def _ensure_trial_charge_schedule() -> None:
        """Register hourly auto-debit of expired trials (Celery Beat)."""
        try:
            from django_celery_beat.models import IntervalSchedule, PeriodicTask
        except Exception:
            return
        schedule, _ = IntervalSchedule.objects.get_or_create(
            every=1,
            period=IntervalSchedule.HOURS,
        )
        PeriodicTask.objects.update_or_create(
            name="charge-expired-trials",
            defaults={
                "interval": schedule,
                "task": "infrastructure.charge_expired_trials",
                "enabled": True,
            },
        )

    def _start_cardless_trial(
        self, actor_id: UUID, organization_id: UUID, plan: Plan, trial_days: int
    ) -> dict:
        """Start a cardless trial when no payment provider is configured.

        Returns the checkout-shaped payload (no checkout URL) so existing
        checkout consumers handle it as "trial started, no payment taken".
        """
        now = timezone.now()
        Subscription.objects.filter(organization_id=organization_id).exclude(
            status=Subscription.Status.CANCELLED
        ).update(status=Subscription.Status.CANCELLED)
        sub = Subscription.objects.create(
            organization_id=organization_id,
            plan_id=plan.id,
            status=Subscription.Status.TRIALING,
            current_period_start=now,
            current_period_end=now + timedelta(days=trial_days),
            trial_end=now + timedelta(days=trial_days),
            payment_method="none",
            auto_charge=False,
        )
        Organization.objects.filter(pk=organization_id).update(
            plan=self._organization_plan(plan.code)
        )
        return {
            "checkout_url": None,
            "session_id": None,
            "subscription_id": str(sub.id),
            "plan_code": plan.code,
            "trial_days": trial_days,
            "trial_end": sub.trial_end.isoformat() if sub.trial_end else None,
            "card_required": False,
            "auto_charge": False,
            "stub": False,
            "trial_started": True,
        }

    def list_plans(self) -> list[PlanDTO]:
        self.seed_plans()
        return [self._plan_dto(p) for p in Plan.objects.filter(is_active=True)]

    def get_subscription(self, actor_id: UUID, organization_id: UUID) -> SubscriptionDTO | None:
        self._require_member(actor_id, organization_id)
        sub = (
            Subscription.objects.filter(organization_id=organization_id)
            .exclude(status=Subscription.Status.CANCELLED)
            .select_related("plan")
            .order_by("-created_at")
            .first()
        )
        return self._subscription_dto(sub) if sub else None

    def checkout(
        self, actor_id: UUID, organization_id: UUID, plan_code: str, coupon: str | None = None
    ) -> dict:
        self._require_owner_or_admin(actor_id, organization_id)
        self.seed_plans()
        try:
            plan = Plan.objects.get(code=plan_code, is_active=True)
        except Plan.DoesNotExist as exc:
            raise PlanNotFoundError() from exc
        if not (plan.features or {}).get("public"):
            raise PlanNotFoundError()
        if coupon:
            self.validate_coupon(coupon)
        from apps.accounts.infrastructure.models import User

        actor = User.objects.filter(pk=actor_id).first()
        try:
            session = self._dodo.create_checkout(
                organization_id=str(organization_id),
                plan_code=plan.code,
                amount_cents=plan.amount_cents,
                currency=plan.currency,
                coupon=coupon,
                customer_email=actor.email if actor else "",
                customer_name=actor.get_full_name() if actor else "",
            )
        except Exception as exc:
            logger.exception(
                "Card checkout provider failed",
                extra={
                    "organization_id": str(organization_id),
                    "plan_code": plan.code,
                    "provider": "dodo",
                },
            )
            # If Dodo is not configured (no API key) and trials are cardless,
            # fall back to starting a cardless trial instead of 503.
            if (
                not getattr(settings, "DODO_API_KEY", "")
                and not getattr(settings, "BILLING_STUB_ENABLED", False)
                and not bool(getattr(settings, "TRIAL_REQUIRES_CARD", True))
            ):
                # Fall through to start_trial-like cardless path
                return self._start_cardless_trial(
                    actor_id,
                    organization_id,
                    plan,
                    trial_days=int(plan.trial_days or getattr(settings, "TRIAL_DAYS", 30) or 30),
                )
            raise PaymentProviderUnavailableError() from exc
        now = timezone.now()
        trial_days = int(plan.trial_days or getattr(settings, "TRIAL_DAYS", 30) or 30)
        # Cancel prior open subscriptions for this org.
        Subscription.objects.filter(organization_id=organization_id).exclude(
            status=Subscription.Status.CANCELLED
        ).update(status=Subscription.Status.CANCELLED)
        checkout_confirmed = self._dodo.is_stub
        sub = Subscription.objects.create(
            organization_id=organization_id,
            plan=plan,
            status=(
                Subscription.Status.TRIALING
                if checkout_confirmed and trial_days
                else (
                    Subscription.Status.ACTIVE
                    if checkout_confirmed
                    else Subscription.Status.PAST_DUE
                )
            ),
            dodo_subscription_id=session.id,
            current_period_start=now,
            current_period_end=self._period_end_for_plan(plan, now),
            trial_end=now + timedelta(days=trial_days) if trial_days else None,
            payment_method="card" if checkout_confirmed else "",
            payment_method_ref=session.id if checkout_confirmed else "",
            auto_charge=checkout_confirmed,
        )
        if checkout_confirmed:
            Organization.objects.filter(pk=organization_id).update(
                plan=self._organization_plan(plan.code)
            )
        return {
            "checkout_url": session.checkout_url,
            "session_id": session.id,
            "subscription_id": str(sub.id),
            "plan_code": plan.code,
            "trial_days": trial_days,
            "trial_end": sub.trial_end.isoformat() if sub.trial_end else None,
            "card_required": True,
            "auto_charge": True,
            "stub": self._dodo.is_stub,
        }

    # ── Online payments (Winlib: MTN MoMo, Orange Money, cards) ─────────────

    _WINLIB_PROVIDERS = {
        PaymentIntent.Method.MTN_MOMO: "mtn",
        PaymentIntent.Method.ORANGE_MONEY: "orange",
        PaymentIntent.Method.CARD: "stripe",
    }

    def payment_options(self) -> dict:
        """Which online payment methods are available right now."""
        online = self._winlib.is_configured
        return {
            "online": online,
            "providers": [
                {
                    "id": PaymentIntent.Method.MTN_MOMO.value,
                    "label": "MTN MoMo",
                    "online": online,
                },
                {
                    "id": PaymentIntent.Method.ORANGE_MONEY.value,
                    "label": "Orange Money",
                    "online": online,
                },
            ],
            "card": {
                "online": online,
                "label": "Card",
                "note": "Card payments are in USD and confirmed on a secure Stripe form.",
            },
            "currency": "USD",
        }

    def initiate_online_payment(
        self,
        actor_id: UUID,
        organization_id: UUID,
        plan_code: str,
        *,
        method: str,
        phone: str = "",
    ) -> dict:
        """Create a Winlib collection and return the pending payment intent."""
        self._require_owner_or_admin(actor_id, organization_id)
        if not self._winlib.is_configured:
            raise PaymentProviderUnavailableError()
        try:
            payment_method = PaymentIntent.Method(method)
        except ValueError as exc:
            raise ValidationError("Choose MTN MoMo, Orange Money, or card.") from exc
        if (
            payment_method
            in {
                PaymentIntent.Method.MTN_MOMO,
                PaymentIntent.Method.ORANGE_MONEY,
            }
            and not phone.strip()
        ):
            raise ValidationError("Enter the mobile money phone number.")
        plan = self.get_public_plan(plan_code)
        if plan is None:
            raise PlanNotFoundError()

        intent = PaymentIntent.objects.create(
            organization_id=organization_id,
            plan_id=plan.id,
            method=payment_method,
            amount_cents=plan.amount_cents,
            currency="USD",
            reference=f"NOVIXA-{uuid4().hex[:20].upper()}",
            payer_phone=phone.strip(),
        )
        try:
            payment = self._winlib.create_payment(
                provider=self._WINLIB_PROVIDERS[payment_method],
                amount_cents=intent.amount_cents,
                currency=intent.currency,
                external_id=intent.reference,
                phone=intent.payer_phone,
                idempotency_key=intent.reference,
            )
        except WinlibError as exc:
            intent.status = PaymentIntent.Status.FAILED
            intent.provider_payload = {"error": str(exc)[:500]}
            intent.save(update_fields=["status", "provider_payload", "updated_at"])
            logger.warning(
                "Winlib payment creation failed",
                extra={"organization_id": str(organization_id), "error": str(exc)[:200]},
            )
            raise PaymentProviderUnavailableError() from exc

        intent.provider_payment_id = payment.id
        intent.status = self._intent_status(payment.status)
        intent.provider_payload = payment.raw
        if payment.client_secret or payment.publishable_key:
            intent.checkout_data = {
                "client_secret": payment.client_secret,
                "publishable_key": payment.publishable_key,
            }
        intent.save(
            update_fields=[
                "provider_payment_id",
                "status",
                "provider_payload",
                "checkout_data",
                "updated_at",
            ]
        )
        return self._payment_intent_dict(intent, include_plan=True)

    def online_payment_status(self, actor_id: UUID, organization_id: UUID, intent_id: UUID) -> dict:
        """Return an intent, refreshing it from Winlib while it is not final."""
        self._require_member(actor_id, organization_id)
        intent = (
            PaymentIntent.objects.filter(id=intent_id, organization_id=organization_id)
            .select_related("plan")
            .first()
        )
        if intent is None:
            raise PaymentRequestNotFoundError()

        final = {PaymentIntent.Status.SUCCEEDED, PaymentIntent.Status.FAILED}
        if intent.status not in final and intent.provider_payment_id:
            try:
                payment = self._winlib.get_payment(intent.provider_payment_id)
            except WinlibError:
                payment = None
            if payment is not None:
                intent.status = self._intent_status(payment.status)
                intent.provider_payload = payment.raw
                if payment.client_secret or payment.publishable_key:
                    intent.checkout_data = {
                        "client_secret": payment.client_secret,
                        "publishable_key": payment.publishable_key,
                    }
                intent.save(
                    update_fields=[
                        "status",
                        "provider_payload",
                        "checkout_data",
                        "updated_at",
                    ]
                )
        if intent.status == PaymentIntent.Status.SUCCEEDED:
            intent = self._activate_payment_intent(intent.id)
        return self._payment_intent_dict(intent, include_plan=True)

    def handle_winlib_webhook(
        self,
        payload: dict,
        *,
        raw_payload: bytes,
        timestamp: str | None,
        signature: str | None,
        delivery_id: str | None = None,
    ) -> dict:
        if not WinlibClient.verify_webhook_signature(raw_payload, timestamp, signature):
            from apps.core.domain.exceptions import PermissionDeniedError

            raise PermissionDeniedError("Invalid webhook signature.")
        event_name = str(payload.get("event") or "unknown")
        event = PaymentEvent.objects.create(
            provider="winlib",
            event_type=event_name,
            payload={**payload, "_delivery_id": delivery_id or ""},
        )
        payment_id = str(payload.get("id") or "")
        external_id = str(payload.get("external_id") or "")
        intent = None
        if payment_id:
            intent = PaymentIntent.objects.filter(provider_payment_id=payment_id).first()
        if intent is None and external_id:
            intent = PaymentIntent.objects.filter(reference=external_id).first()
        if intent is not None:
            status = str(payload.get("status") or "")
            if event_name.endswith(".succeeded") or status == "succeeded":
                intent.status = PaymentIntent.Status.SUCCEEDED
                intent.provider_payment_id = payment_id or intent.provider_payment_id
                intent.provider_payload = payload
                intent.save(
                    update_fields=[
                        "status",
                        "provider_payment_id",
                        "provider_payload",
                        "updated_at",
                    ]
                )
                self._activate_payment_intent(intent.id)
            elif event_name.endswith(".failed") or status == "failed":
                intent.status = PaymentIntent.Status.FAILED
                intent.provider_payload = payload
                intent.save(update_fields=["status", "provider_payload", "updated_at"])
            elif status:
                intent.status = self._intent_status(status)
                intent.provider_payload = payload
                intent.save(update_fields=["status", "provider_payload", "updated_at"])
        event.processed_at = timezone.now()
        event.save(update_fields=["processed_at", "updated_at"])
        return {"received": True, "event_id": str(event.id)}

    # ── Renewal / grace helpers ───────────────────────────────

    @staticmethod
    def _period_end_for_plan(plan: Plan, start) -> datetime:
        if plan.interval == Plan.Interval.YEAR:
            return start + timedelta(days=365)
        return start + timedelta(days=30)

    @staticmethod
    def _grace_days() -> int:
        try:
            return max(int(getattr(settings, "BILLING_GRACE_PERIOD_DAYS", 7)), 0)
        except (TypeError, ValueError):
            return 7

    def _notify_org_admins(
        self,
        sub: Subscription,
        *,
        title: str,
        body: str,
        notification_type: str = "info",
        dedupe_key: str = "",
    ) -> int:
        from apps.dashboard.infrastructure.models import Notification
        from apps.security.infrastructure.models import AuditLog

        if (
            dedupe_key
            and AuditLog.objects.filter(
                action="billing.renewal_notice", resource_id=dedupe_key[:64]
            ).exists()
        ):
            return 0
        recipient_ids = list(
            Membership.objects.filter(
                organization_id=sub.organization_id,
                role__in=[MembershipRole.OWNER.value, MembershipRole.ADMIN.value],
                user__is_active=True,
            )
            .values_list("user_id", flat=True)
            .distinct()
        )
        if not recipient_ids:
            return 0
        Notification.objects.bulk_create(
            [
                Notification(
                    user_id=user_id,
                    organization_id=sub.organization_id,
                    title=title[:255],
                    body=body,
                    type=notification_type,
                    link="/billing",
                )
                for user_id in recipient_ids
            ]
        )
        if dedupe_key:
            AuditLog.objects.create(
                action="billing.renewal_notice",
                organization_id=sub.organization_id,
                resource_type="subscription",
                resource_id=dedupe_key[:64],
                metadata={"subscription_id": str(sub.id), "title": title[:255]},
            )
        return len(recipient_ids)

    def _mark_past_due(
        self,
        sub: Subscription,
        *,
        now,
        reason: str,
        notify: bool = True,
        increment_attempt: bool = False,
    ) -> bool:
        """Move a subscription to past_due inside the configured grace period."""
        previous_status = sub.status
        if sub.grace_period_ends_at is None or (
            sub.grace_period_ends_at < now and previous_status != Subscription.Status.PAST_DUE
        ):
            sub.grace_period_ends_at = now + timedelta(days=self._grace_days())
        sub.status = Subscription.Status.PAST_DUE
        sub.last_renewal_error = reason[:1000]
        update_fields = [
            "status",
            "grace_period_ends_at",
            "last_renewal_error",
            "updated_at",
        ]
        if increment_attempt:
            sub.renewal_attempts = (sub.renewal_attempts or 0) + 1
            sub.last_renewal_attempt_at = now
            update_fields.extend(["renewal_attempts", "last_renewal_attempt_at"])
        sub.save(update_fields=update_fields)
        if notify and previous_status != Subscription.Status.PAST_DUE:
            period_key = (
                sub.current_period_end.strftime("%Y%m%d") if sub.current_period_end else "na"
            )
            grace_date = (
                sub.grace_period_ends_at.strftime("%b %d, %Y")
                if sub.grace_period_ends_at
                else "soon"
            )
            self._notify_org_admins(
                sub,
                title=f"{sub.plan.name} renewal needs attention",
                body=(
                    f"{reason} You keep access until {grace_date}. "
                    "Update your payment or choose a plan in Billing."
                ),
                notification_type="warning",
                dedupe_key=f"pastdue:{sub.id.hex[:16]}:{period_key}",
            )
            return True
        return False

    def _renewal_reference(self, sub: Subscription) -> str:
        period_key = (
            sub.current_period_end.strftime("%Y%m%dT%H%M") if sub.current_period_end else "none"
        )
        return f"NOVIXA-REN-{sub.id.hex[:10].upper()}-{period_key}"

    def renew_due_subscriptions(self) -> dict:
        """Process due renewals honestly without simulating provider charges.

        - Pending Winlib renewal intents are refreshed; successes extend the
          paid period and issue documents.
        - Auto-charge subscriptions attempt a real Winlib collection and move
          to past_due with a grace window until payment is confirmed.
        - Manual/non-auto subscriptions move to past_due with a notification.
        - past_due subscriptions whose grace window has elapsed are cancelled.
        """
        now = timezone.now()
        summary = {
            "checked": 0,
            "renewed": 0,
            "payment_pending": 0,
            "past_due": 0,
            "cancelled": 0,
            "notifications": 0,
        }
        pending_statuses = {
            PaymentIntent.Status.QUEUED,
            PaymentIntent.Status.SUBMITTING,
            PaymentIntent.Status.PENDING,
            PaymentIntent.Status.REQUIRES_ACTION,
            PaymentIntent.Status.UNKNOWN,
        }
        provider_map = {
            PaymentIntent.Method.MTN_MOMO: "mtn",
            PaymentIntent.Method.ORANGE_MONEY: "orange",
            PaymentIntent.Method.CARD: "stripe",
        }

        # 1) Refresh renewal payment intents that are still open.
        open_intents = PaymentIntent.objects.filter(
            purpose=PaymentIntent.Purpose.RENEWAL,
            status__in=pending_statuses | {PaymentIntent.Status.SUCCEEDED},
        ).select_related("plan", "subscription", "subscription__plan")
        for intent in open_intents:
            if intent.status == PaymentIntent.Status.SUCCEEDED:
                # Webhooks normally activate immediately; if a success was
                # recorded without activation (crash/retry), finish it here.
                if intent.invoice_id is None:
                    self._activate_payment_intent(intent.id)
                    summary["renewed"] += 1
                continue
            summary["checked"] += 1
            if intent.provider_payment_id and self._winlib.is_configured:
                try:
                    payment = self._winlib.get_payment(intent.provider_payment_id)
                except WinlibError as exc:
                    logger.warning(
                        "Winlib renewal status refresh failed",
                        extra={"intent_id": str(intent.id), "error": str(exc)[:200]},
                    )
                    payment = None
                if payment is not None:
                    intent.status = self._intent_status(payment.status)
                    intent.provider_payload = payment.raw
                    if payment.client_secret or payment.publishable_key:
                        intent.checkout_data = {
                            "client_secret": payment.client_secret,
                            "publishable_key": payment.publishable_key,
                        }
                    intent.save(
                        update_fields=[
                            "status",
                            "provider_payload",
                            "checkout_data",
                            "updated_at",
                        ]
                    )
            if intent.status == PaymentIntent.Status.SUCCEEDED:
                self._activate_payment_intent(intent.id)
                summary["renewed"] += 1
            elif intent.status == PaymentIntent.Status.FAILED:
                sub = intent.subscription
                if sub is not None and sub.status != Subscription.Status.CANCELLED:
                    self._mark_past_due(
                        sub,
                        now=now,
                        reason=(
                            f"Renewal payment for {intent.plan.name} failed. "
                            "Update your payment method or complete checkout."
                        ),
                        notify=True,
                        increment_attempt=False,
                    )

        # 2) Active subscriptions whose paid period has ended.
        due = (
            Subscription.objects.filter(
                status=Subscription.Status.ACTIVE,
                current_period_end__isnull=False,
                current_period_end__lte=now,
            )
            .select_related("plan")
            .order_by("current_period_end")
        )
        for sub in due:
            summary["checked"] += 1
            if sub.cancel_at_period_end:
                sub.status = Subscription.Status.CANCELLED
                sub.grace_period_ends_at = None
                sub.last_renewal_error = ""
                sub.save(
                    update_fields=[
                        "status",
                        "grace_period_ends_at",
                        "last_renewal_error",
                        "updated_at",
                    ]
                )
                self._notify_org_admins(
                    sub,
                    title=f"{sub.plan.name} subscription cancelled",
                    body=(
                        "Your subscription was cancelled at the end of the billing period "
                        "as requested. Choose a plan to reactivate."
                    ),
                    notification_type="info",
                    dedupe_key=f"cancelled:{sub.id.hex[:16]}:{now.strftime('%Y%m%d')}",
                )
                summary["cancelled"] += 1
                continue

            if not sub.auto_charge:
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "Your plan period ended and automatic renewal is off. "
                        "Complete checkout to renew."
                    ),
                    notify=True,
                    increment_attempt=True,
                )
                summary["past_due"] += 1
                continue

            method_enum = None
            try:
                method_enum = PaymentIntent.Method(sub.payment_method)
            except ValueError:
                method_enum = None
            if method_enum is None or not self._winlib.is_configured:
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "Automatic renewal needs a saved payment method and an available "
                        "Winlib connection. Complete checkout to renew."
                    ),
                    notify=True,
                    increment_attempt=True,
                )
                summary["past_due"] += 1
                continue

            previous = (
                PaymentIntent.objects.filter(
                    organization_id=sub.organization_id,
                    method=method_enum,
                    status=PaymentIntent.Status.SUCCEEDED,
                )
                .order_by("-paid_at", "-created_at")
                .first()
            )
            phone = previous.payer_phone if previous else ""
            if not phone.strip() and ":" in (sub.payment_method_ref or ""):
                # Stored as "mtn_momo:<phone>" via update-payment-method.
                phone = sub.payment_method_ref.split(":", 1)[1].strip()
            if (
                method_enum in {PaymentIntent.Method.MTN_MOMO, PaymentIntent.Method.ORANGE_MONEY}
                and not phone.strip()
            ):
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "No mobile money number is on file for renewal. Complete checkout to renew."
                    ),
                    notify=True,
                    increment_attempt=True,
                )
                summary["past_due"] += 1
                continue

            reference = self._renewal_reference(sub)
            intent = PaymentIntent.objects.filter(reference=reference).first()
            if intent is None:
                intent = PaymentIntent.objects.create(
                    organization_id=sub.organization_id,
                    plan=sub.plan,
                    subscription=sub,
                    purpose=PaymentIntent.Purpose.RENEWAL,
                    method=method_enum,
                    amount_cents=sub.plan.amount_cents,
                    currency="USD",
                    reference=reference,
                    payer_phone=phone,
                )
                try:
                    payment = self._winlib.create_payment(
                        provider=provider_map[method_enum],
                        amount_cents=intent.amount_cents,
                        currency=intent.currency,
                        external_id=intent.reference,
                        phone=phone,
                        idempotency_key=intent.reference,
                    )
                except WinlibError as exc:
                    intent.status = PaymentIntent.Status.FAILED
                    intent.provider_payload = {"error": str(exc)[:500]}
                    intent.save(update_fields=["status", "provider_payload", "updated_at"])
                    logger.warning(
                        "Winlib renewal payment could not be created",
                        extra={"subscription_id": str(sub.id), "error": str(exc)[:200]},
                    )
                    self._mark_past_due(
                        sub,
                        now=now,
                        reason=(
                            "Could not start your Winlib renewal payment. "
                            "Complete checkout to renew."
                        ),
                        notify=True,
                        increment_attempt=True,
                    )
                    summary["past_due"] += 1
                    continue
                intent.provider_payment_id = payment.id
                intent.status = self._intent_status(payment.status)
                intent.provider_payload = payment.raw
                if payment.client_secret or payment.publishable_key:
                    intent.checkout_data = {
                        "client_secret": payment.client_secret,
                        "publishable_key": payment.publishable_key,
                    }
                intent.save(
                    update_fields=[
                        "provider_payment_id",
                        "status",
                        "provider_payload",
                        "checkout_data",
                        "updated_at",
                    ]
                )
                if intent.status == PaymentIntent.Status.SUCCEEDED:
                    self._activate_payment_intent(intent.id)
                    summary["renewed"] += 1
                    continue
                if intent.status == PaymentIntent.Status.FAILED:
                    self._mark_past_due(
                        sub,
                        now=now,
                        reason=(
                            "Your Winlib renewal payment failed. "
                            "Update your payment method or complete checkout."
                        ),
                        notify=True,
                        increment_attempt=True,
                    )
                    summary["past_due"] += 1
                    continue
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "Renewal payment is awaiting confirmation. Approve the "
                        "mobile-money/card prompt or complete checkout."
                    ),
                    notify=True,
                    increment_attempt=True,
                )
                summary["payment_pending"] += 1
                continue

            if intent.status in pending_statuses:
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "Renewal payment is still awaiting confirmation. Approve the "
                        "mobile-money/card prompt or complete checkout."
                    ),
                    notify=False,
                    increment_attempt=False,
                )
                summary["payment_pending"] += 1
            elif intent.status == PaymentIntent.Status.FAILED:
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "Your Winlib renewal payment failed. "
                        "Update your payment method or complete checkout."
                    ),
                    notify=False,
                    increment_attempt=False,
                )
                summary["past_due"] += 1
            elif intent.status == PaymentIntent.Status.SUCCEEDED:
                self._activate_payment_intent(intent.id)
                summary["renewed"] += 1

        # 3) Grace windows that have ended are cancelled.
        expired = Subscription.objects.filter(
            status=Subscription.Status.PAST_DUE,
            grace_period_ends_at__isnull=False,
            grace_period_ends_at__lte=now,
        ).select_related("plan")
        for sub in expired:
            ended = sub.grace_period_ends_at
            sub.status = Subscription.Status.CANCELLED
            sub.save(update_fields=["status", "updated_at"])
            self._notify_org_admins(
                sub,
                title=f"{sub.plan.name} subscription cancelled after grace period",
                body=(
                    "The renewal grace period ended without payment, so the workspace "
                    "subscription was cancelled. Choose a plan to reactivate."
                ),
                notification_type="error",
                dedupe_key=(
                    f"graceend:{sub.id.hex[:16]}:{ended.strftime('%Y%m%d') if ended else 'na'}"
                ),
            )
            summary["cancelled"] += 1

        summary["checked_at"] = now.isoformat()
        return summary

    def _intent_status(self, value: str) -> str:
        try:
            return PaymentIntent.Status(str(value or "").strip().lower()).value
        except ValueError:
            return PaymentIntent.Status.UNKNOWN.value

    def _activate_payment_intent(self, intent_id: UUID) -> PaymentIntent:
        """Mark the subscription paid and issue the invoice exactly once."""
        with transaction.atomic():
            intent = (
                PaymentIntent.objects.select_for_update()
                .select_related("plan", "organization")
                .get(pk=intent_id)
            )
            if intent.invoice_id:
                return intent
            now = timezone.now()
            plan = intent.plan
            period_end = self._period_end_for_plan(plan, now)
            is_renewal = intent.purpose == PaymentIntent.Purpose.RENEWAL
            open_subs = (
                Subscription.objects.filter(organization_id=intent.organization_id)
                .exclude(status=Subscription.Status.CANCELLED)
                .order_by("-created_at")
            )
            sub = open_subs.first()
            previous_status = sub.status if sub else None
            if sub is None:
                sub = Subscription.objects.create(
                    organization_id=intent.organization_id,
                    plan=plan,
                    status=Subscription.Status.ACTIVE,
                    current_period_start=now,
                    current_period_end=period_end,
                    payment_method=intent.method,
                    payment_method_ref=intent.provider_payment_id or intent.reference,
                    auto_charge=False,
                )
            else:
                open_subs.exclude(pk=sub.pk).update(status=Subscription.Status.CANCELLED)
                sub.plan = plan
                sub.status = Subscription.Status.ACTIVE
                sub.current_period_start = now
                sub.current_period_end = period_end
                sub.cancel_at_period_end = False
                sub.trial_end = None
                sub.payment_method = intent.method
                sub.payment_method_ref = intent.provider_payment_id or intent.reference
                # Renewals preserve auto-charge preference; one-off checkouts
                # remain manual until the customer enables auto-charge.
                sub.auto_charge = sub.auto_charge if is_renewal else False
                sub.last_charged_at = now
                sub.grace_period_ends_at = None
                sub.renewal_attempts = 0
                sub.last_renewal_error = ""
                sub.save(
                    update_fields=[
                        "plan",
                        "status",
                        "current_period_start",
                        "current_period_end",
                        "cancel_at_period_end",
                        "trial_end",
                        "payment_method",
                        "payment_method_ref",
                        "auto_charge",
                        "last_charged_at",
                        "grace_period_ends_at",
                        "renewal_attempts",
                        "last_renewal_error",
                        "updated_at",
                    ]
                )
            Organization.objects.filter(pk=intent.organization_id).update(
                plan=self._organization_plan(plan.code)
            )
            invoice = self._issue_paid_documents(
                sub,
                payment_provider="winlib",
                payment_reference=intent.provider_payment_id or intent.reference,
            )
            intent.subscription = sub
            intent.invoice = invoice
            intent.status = PaymentIntent.Status.SUCCEEDED
            intent.paid_at = now
            intent.save(
                update_fields=[
                    "subscription",
                    "invoice",
                    "status",
                    "paid_at",
                    "updated_at",
                ]
            )
            if previous_status != Subscription.Status.ACTIVE:
                from apps.analytics.models import PublicEvent

                PublicEvent.objects.create(
                    name=PublicEvent.Name.PAID_UPGRADE,
                    plan_code=plan.code,
                    metadata={"source": "winlib"},
                )
            return intent

    @staticmethod
    def _payment_intent_dict(intent: PaymentIntent, *, include_plan: bool = False) -> dict:
        provider_payload = (
            intent.provider_payload if isinstance(intent.provider_payload, dict) else {}
        )
        payload = {
            "id": str(intent.id),
            "reference": intent.reference,
            "provider": intent.provider,
            "provider_payment_id": intent.provider_payment_id,
            "method": intent.method,
            "status": intent.status,
            "amount_cents": intent.amount_cents,
            "currency": intent.currency,
            "payer_phone": intent.payer_phone,
            "checkout": intent.checkout_data,
            "failure_code": str(provider_payload.get("failure_code") or ""),
            "failure_reason": str(provider_payload.get("failure_reason") or ""),
            "invoice_id": str(intent.invoice_id) if intent.invoice_id else None,
            "paid_at": intent.paid_at.isoformat() if intent.paid_at else None,
            "created_at": intent.created_at.isoformat(),
        }
        if include_plan:
            payload["plan_code"] = intent.plan.code
            payload["plan_name"] = intent.plan.name
        return payload

    def portal(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_owner_or_admin(actor_id, organization_id)
        session = self._dodo.create_portal(organization_id=str(organization_id))
        return {"portal_url": session.portal_url, "stub": self._dodo.is_stub}

    def list_invoices(self, actor_id: UUID, organization_id: UUID) -> list[InvoiceDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._invoice_dto(i) for i in Invoice.objects.filter(organization_id=organization_id)
        ]

    def list_all_invoices(self) -> list[dict]:
        return [
            {
                **InvoiceSerializer(self._invoice_dto(invoice)).data,
                "organization_name": invoice.organization.name,
            }
            for invoice in Invoice.objects.select_related("organization", "subscription")[:500]
        ]

    def validate_coupon(self, code: str) -> dict:
        try:
            coupon = Coupon.objects.get(code=code)
        except Coupon.DoesNotExist as exc:
            raise CouponInvalidError() from exc
        now = timezone.now()
        if coupon.valid_until and coupon.valid_until < now:
            raise CouponInvalidError("Coupon expired.")
        if coupon.max_redemptions is not None and coupon.times_redeemed >= coupon.max_redemptions:
            raise CouponInvalidError("Coupon redemption limit reached.")
        return {
            "code": coupon.code,
            "percent_off": coupon.percent_off,
            "amount_off": coupon.amount_off,
            "valid": True,
        }

    @staticmethod
    def _coupon_dict(coupon: Coupon) -> dict:
        return {
            "id": str(coupon.id),
            "code": coupon.code,
            "percent_off": coupon.percent_off,
            "amount_off": coupon.amount_off,
            "valid_until": coupon.valid_until.isoformat() if coupon.valid_until else None,
            "max_redemptions": coupon.max_redemptions,
            "times_redeemed": coupon.times_redeemed,
            "is_active": coupon.is_active,
            "created_at": coupon.created_at.isoformat(),
        }

    def list_coupons(self) -> list[dict]:
        return [self._coupon_dict(c) for c in Coupon.objects.order_by("-created_at")[:200]]

    def create_coupon(self, data: dict) -> dict:
        code = (data.get("code") or "").strip().upper()
        if not code:
            raise ValidationError("Coupon code is required.")
        if Coupon.objects.filter(code__iexact=code).exists():
            raise ValidationError("That coupon code already exists.")
        percent = data.get("percent_off")
        amount = data.get("amount_off")
        if not percent and not amount:
            raise ValidationError("Set a percent or amount discount.")
        if percent and not 1 <= int(percent) <= 100:
            raise ValidationError("Percent off must be between 1 and 100.")
        coupon = Coupon.objects.create(
            code=code,
            percent_off=int(percent) if percent else None,
            amount_off=int(amount) if amount else None,
            valid_until=data.get("valid_until"),
            max_redemptions=data.get("max_redemptions"),
        )
        return self._coupon_dict(coupon)

    def set_coupon_active(self, coupon_id: UUID, active: bool) -> dict:
        coupon = Coupon.objects.filter(pk=coupon_id).first()
        if coupon is None:
            raise ValidationError("Coupon not found.")
        coupon.is_active = active
        coupon.save(update_fields=["is_active", "updated_at"])
        return self._coupon_dict(coupon)

    def redeem_coupon(
        self, actor_id: UUID, organization_id: UUID, code: str, plan_code: str
    ) -> dict:
        """Apply a coupon. A coupon covering the full price activates the plan."""
        self._require_owner_or_admin(actor_id, organization_id)
        coupon = Coupon.objects.filter(code__iexact=(code or "").strip()).first()
        if coupon is None or not coupon.is_active:
            raise CouponInvalidError()
        now = timezone.now()
        if coupon.valid_until and coupon.valid_until < now:
            raise CouponInvalidError("Coupon expired.")
        if coupon.max_redemptions is not None and coupon.times_redeemed >= coupon.max_redemptions:
            raise CouponInvalidError("Coupon redemption limit reached.")
        plan = self.get_public_plan(plan_code)
        if plan is None:
            raise PlanNotFoundError()

        amount = int(plan.amount_cents)
        discount = 0
        if coupon.percent_off:
            discount = amount * int(coupon.percent_off) // 100
        if coupon.amount_off:
            discount = max(discount, int(coupon.amount_off))
        discount = min(discount, amount)
        due = amount - discount
        if due > 0:
            return {
                "fully_covered": False,
                "coupon": coupon.code,
                "plan_code": plan.code,
                "discount_cents": discount,
                "amount_due_cents": due,
                "message": (
                    f"Coupon applied: {discount / 100:.2f} USD off. "
                    f"Pay the remaining {due / 100:.2f} USD with mobile money or card."
                ),
            }

        with transaction.atomic():
            locked = Coupon.objects.select_for_update().get(pk=coupon.pk)
            if not locked.is_active or (
                locked.max_redemptions is not None
                and locked.times_redeemed >= locked.max_redemptions
            ):
                raise CouponInvalidError("Coupon redemption limit reached.")
            open_subs = (
                Subscription.objects.filter(organization_id=organization_id)
                .exclude(status=Subscription.Status.CANCELLED)
                .order_by("-created_at")
            )
            sub = open_subs.first()
            if sub is None:
                sub = Subscription.objects.create(
                    organization_id=organization_id,
                    plan_id=plan.id,
                    status=Subscription.Status.ACTIVE,
                    current_period_start=now,
                    current_period_end=self._period_end_for_plan(plan, now),
                    payment_method="coupon",
                    payment_method_ref=f"coupon:{locked.code}",
                    auto_charge=False,
                )
            else:
                open_subs.exclude(pk=sub.pk).update(status=Subscription.Status.CANCELLED)
                sub.plan_id = plan.id
                sub.status = Subscription.Status.ACTIVE
                sub.current_period_start = now
                sub.current_period_end = self._period_end_for_plan(plan, now)
                sub.cancel_at_period_end = False
                sub.trial_end = None
                sub.payment_method = "coupon"
                sub.payment_method_ref = f"coupon:{locked.code}"
                sub.auto_charge = False
                sub.last_charged_at = now
                sub.grace_period_ends_at = None
                sub.renewal_attempts = 0
                sub.last_renewal_error = ""
                sub.save(
                    update_fields=[
                        "plan",
                        "status",
                        "current_period_start",
                        "current_period_end",
                        "cancel_at_period_end",
                        "trial_end",
                        "payment_method",
                        "payment_method_ref",
                        "auto_charge",
                        "last_charged_at",
                        "grace_period_ends_at",
                        "renewal_attempts",
                        "last_renewal_error",
                        "updated_at",
                    ]
                )
            Organization.objects.filter(pk=organization_id).update(
                plan=self._organization_plan(plan.code)
            )
            invoice = self._issue_paid_documents(
                sub,
                payment_provider="coupon",
                payment_reference=f"COUPON-{locked.code}",
            )
            invoice.amount_cents = 0
            invoice.save(update_fields=["amount_cents", "updated_at"])
            locked.times_redeemed += 1
            locked.save(update_fields=["times_redeemed", "updated_at"])
        return {
            "fully_covered": True,
            "coupon": locked.code,
            "plan_code": plan.code,
            "discount_cents": discount,
            "amount_due_cents": 0,
            "subscription_id": str(sub.id),
            "invoice_id": str(invoice.id),
            "message": f"Coupon {locked.code} cleared this subscription.",
        }

    def refund(
        self,
        actor_id: UUID,
        organization_id: UUID,
        invoice_id: UUID,
        amount_cents: int | None = None,
    ) -> dict:
        self._require_owner_or_admin(actor_id, organization_id)
        try:
            invoice = Invoice.objects.get(pk=invoice_id, organization_id=organization_id)
        except Invoice.DoesNotExist as exc:
            from apps.billing.domain.exceptions import InvoiceNotFoundError

            raise InvoiceNotFoundError() from exc
        result = self._dodo.refund(
            invoice_id=str(invoice.id), amount_cents=amount_cents or invoice.amount_cents
        )
        invoice.status = Invoice.Status.VOID
        invoice.save(update_fields=["status", "updated_at"])
        return result

    def usage(self, actor_id: UUID, organization_id: UUID) -> list[UsageDTO]:
        self._require_member(actor_id, organization_id)
        records = UsageRecord.objects.filter(organization_id=organization_id)
        if not records.exists():
            now = timezone.now()
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            UsageRecord.objects.create(
                organization_id=organization_id,
                metric=UsageRecord.Metric.AI_TOKENS,
                quantity=0,
                period_start=start,
                period_end=now,
            )
            records = UsageRecord.objects.filter(organization_id=organization_id)
        return [
            UsageDTO(
                metric=r.metric,
                quantity=r.quantity,
                period_start=r.period_start,
                period_end=r.period_end,
            )
            for r in records
        ]

    def usage_limits(self, actor_id: UUID, organization_id: UUID) -> dict:
        """Current AI token usage against the subscription and daily caps."""
        self._require_member(actor_id, organization_id)
        from infrastructure.ai.quota import custom_daily_limit, evaluate_token_quota

        quota = evaluate_token_quota(organization_id)
        return {
            "plan_code": quota.plan_code,
            "allowed": quota.allowed,
            "blocked_reason": quota.blocked_reason,
            "daily": {
                "used": quota.daily_used,
                "limit": quota.daily_limit,
                "remaining": max(0, quota.daily_limit - quota.daily_used)
                if quota.daily_limit
                else None,
                "custom_limit": custom_daily_limit(organization_id),
            },
            "monthly": {
                "used": quota.monthly_used,
                "limit": quota.monthly_limit,
                "remaining": max(0, quota.monthly_limit - quota.monthly_used)
                if quota.monthly_limit
                else None,
            },
            "settings_url": quota.settings_url,
            "upgrade_url": quota.upgrade_url,
        }

    def update_daily_token_limit(
        self, actor_id: UUID, organization_id: UUID, daily_limit: int
    ) -> dict:
        """Lower (or reset) the daily AI token cap within the plan allowance."""
        self._require_owner_or_admin(actor_id, organization_id)
        from infrastructure.ai.quota import token_limits

        _monthly, plan_daily = token_limits(organization_id)
        value = max(0, int(daily_limit or 0))
        if value and plan_daily > 0 and value > plan_daily:
            raise ValidationError(
                f"Daily limit cannot exceed your plan allowance ({plan_daily:,} tokens)."
            )
        org = Organization.objects.get(pk=organization_id)
        context = dict(org.business_context or {})
        if value:
            context["ai_daily_token_limit"] = value
        else:
            context.pop("ai_daily_token_limit", None)
        org.business_context = context
        org.save(update_fields=["business_context", "updated_at"])
        return self.usage_limits(actor_id, organization_id)

    def handle_dodo_webhook(
        self,
        payload: dict,
        signature: str | None,
        *,
        raw_payload: bytes | None = None,
        webhook_id: str | None = None,
        webhook_timestamp: str | None = None,
    ) -> dict:
        import json

        raw = raw_payload or json.dumps(payload, separators=(",", ":")).encode("utf-8")
        if not self._dodo.verify_webhook_signature(raw, signature, webhook_id, webhook_timestamp):
            from apps.core.domain.exceptions import PermissionDeniedError

            raise PermissionDeniedError("Invalid webhook signature.")
        event = PaymentEvent.objects.create(
            provider="dodo",
            event_type=payload.get("type") or payload.get("event_type") or "unknown",
            payload=payload,
        )
        data = payload.get("data") or payload
        metadata = data.get("metadata") or {}
        org_id = data.get("organization_id") or metadata.get("organization_id")
        sub_id = data.get("dodo_subscription_id") or data.get("subscription_id")
        if org_id:
            sub = (
                Subscription.objects.filter(organization_id=org_id)
                .select_related("plan")
                .order_by("-created_at")
                .first()
            )
            if sub:
                previous_status = sub.status
                status = data.get("status")
                event_type = payload.get("type") or payload.get("event_type") or ""
                if event_type in {"payment.succeeded", "subscription.active"}:
                    status = (
                        Subscription.Status.TRIALING
                        if sub.trial_end and sub.trial_end > timezone.now()
                        else Subscription.Status.ACTIVE
                    )
                elif event_type in {
                    "payment.failed",
                    "subscription.failed",
                    "subscription.on_hold",
                }:
                    status = Subscription.Status.PAST_DUE
                elif event_type in {"subscription.cancelled", "subscription.canceled"}:
                    status = Subscription.Status.CANCELLED
                if status in {s.value for s in Subscription.Status}:
                    sub.status = status
                if status in {Subscription.Status.TRIALING, Subscription.Status.ACTIVE}:
                    payment_ref = (
                        data.get("payment_id")
                        or sub_id
                        or data.get("customer_id")
                        or sub.dodo_subscription_id
                    )
                    sub.dodo_subscription_id = sub_id or sub.dodo_subscription_id
                    sub.payment_method = "card"
                    sub.payment_method_ref = str(payment_ref)
                    sub.card_last4 = str(data.get("card_last4") or "")[-4:]
                    sub.card_brand = str(data.get("card_brand") or "")
                    sub.auto_charge = True
                    Organization.objects.filter(pk=org_id).update(
                        plan=self._organization_plan(sub.plan.code)
                    )
                sub.save(
                    update_fields=[
                        "status",
                        "dodo_subscription_id",
                        "payment_method",
                        "payment_method_ref",
                        "card_last4",
                        "card_brand",
                        "auto_charge",
                        "updated_at",
                    ]
                )
                # Count verified paid conversions once, when a subscription
                # leaves trial/past-due for an active state. Never store payer
                # details or payment references in product analytics.
                if (
                    sub.status == Subscription.Status.ACTIVE
                    and previous_status != Subscription.Status.ACTIVE
                ):
                    from apps.analytics.models import PublicEvent

                    PublicEvent.objects.create(
                        name=PublicEvent.Name.PAID_UPGRADE,
                        plan_code=sub.plan.code,
                        metadata={"source": "dodo_webhook"},
                    )
                if status == Subscription.Status.ACTIVE:
                    self._issue_paid_documents(
                        sub,
                        payment_provider="dodo",
                        payment_reference=sub.payment_method_ref,
                    )
        event.processed_at = timezone.now()
        event.save(update_fields=["processed_at", "updated_at"])
        return {"received": True, "event_id": str(event.id)}

    def manual_payment_instructions(self) -> dict:
        from django.conf import settings

        return {
            "currency": "usd",
            "online": self.payment_options(),
            "providers": [
                {
                    "id": PaymentRequest.Provider.MTN_MOMO,
                    "name": "MTN Mobile Money",
                    "number": getattr(settings, "MTN_MOMO_NUMBER", "") or "",
                    "account_name": getattr(settings, "MTN_MOMO_ACCOUNT_NAME", "Novixa"),
                },
                {
                    "id": PaymentRequest.Provider.ORANGE_MONEY,
                    "name": "Orange Money",
                    "number": getattr(settings, "ORANGE_MONEY_NUMBER", "") or "",
                    "account_name": getattr(settings, "ORANGE_MONEY_ACCOUNT_NAME", "Novixa"),
                },
            ],
            "steps": [
                "Choose a plan and payment method (MTN MoMo or Orange Money).",
                "Send the exact USD plan amount to the merchant number shown, using the payment reference as the transfer note.",
                "Submit your payer phone number and MoMo/Orange transaction ID.",
                "A Novixa admin will verify the USD payment and activate your package.",
            ],
        }

    def create_manual_payment(
        self,
        actor_id: UUID,
        *,
        organization_id: UUID,
        plan_code: str,
        provider: str,
        payer_phone: str,
        payer_name: str = "",
        transaction_id: str = "",
        notes: str = "",
    ) -> dict:
        self._require_owner_or_admin(actor_id, organization_id)
        self.seed_plans()
        try:
            plan = Plan.objects.get(code=plan_code, is_active=True)
        except Plan.DoesNotExist as exc:
            raise PlanNotFoundError() from exc
        if provider not in {p.value for p in PaymentRequest.Provider}:
            raise PaymentRequestInvalidError("Unsupported payment provider.")

        # Plans and manual payments are USD-only (amount stored in USD cents).
        currency = "usd"
        amount_cents = int(plan.amount_cents)
        reference = f"NVX-{uuid4().hex[:8].upper()}"

        # Cancel older open requests for this org so only one is in flight.
        PaymentRequest.objects.filter(
            organization_id=organization_id,
            status__in=[PaymentRequest.Status.PENDING, PaymentRequest.Status.SUBMITTED],
        ).update(status=PaymentRequest.Status.CANCELLED)

        status = (
            PaymentRequest.Status.SUBMITTED
            if payer_phone.strip() and transaction_id.strip()
            else PaymentRequest.Status.PENDING
        )
        req = PaymentRequest.objects.create(
            organization_id=organization_id,
            plan=plan,
            provider=provider,
            status=status,
            amount_cents=amount_cents,
            currency=currency,
            reference=reference,
            payer_phone=payer_phone.strip(),
            payer_name=payer_name.strip(),
            transaction_id=transaction_id.strip(),
            notes=notes.strip(),
            requested_by_id=actor_id,
        )
        return self._payment_request_dict(req)

    def submit_manual_payment(
        self,
        actor_id: UUID,
        request_id: UUID,
        *,
        payer_phone: str,
        payer_name: str = "",
        transaction_id: str = "",
        notes: str = "",
    ) -> dict:
        try:
            req = PaymentRequest.objects.select_related("plan", "organization").get(pk=request_id)
        except PaymentRequest.DoesNotExist as exc:
            raise PaymentRequestNotFoundError() from exc
        self._require_owner_or_admin(actor_id, req.organization_id)
        if req.status not in {PaymentRequest.Status.PENDING, PaymentRequest.Status.SUBMITTED}:
            raise PaymentRequestInvalidError("Only pending payments can be updated.")
        if not payer_phone.strip() or not transaction_id.strip():
            raise PaymentRequestInvalidError("payer_phone and transaction_id are required.")
        req.payer_phone = payer_phone.strip()
        req.payer_name = payer_name.strip()
        req.transaction_id = transaction_id.strip()
        if notes.strip():
            req.notes = notes.strip()
        req.status = PaymentRequest.Status.SUBMITTED
        req.save(
            update_fields=[
                "payer_phone",
                "payer_name",
                "transaction_id",
                "notes",
                "status",
                "updated_at",
            ]
        )
        return self._payment_request_dict(req)

    def list_manual_payments(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self._require_member(actor_id, organization_id)
        qs = PaymentRequest.objects.filter(organization_id=organization_id).select_related("plan")
        return [self._payment_request_dict(r) for r in qs[:100]]

    def list_all_manual_payments(self, *, status: str | None = None) -> list[dict]:
        qs = PaymentRequest.objects.select_related("plan", "organization", "requested_by").order_by(
            "-created_at"
        )
        if status:
            qs = qs.filter(status=status)
        return [self._payment_request_dict(r, include_org=True) for r in qs[:200]]

    def approve_manual_payment(self, admin_id: UUID, request_id: UUID) -> dict:
        try:
            req = PaymentRequest.objects.select_related("plan", "organization").get(pk=request_id)
        except PaymentRequest.DoesNotExist as exc:
            raise PaymentRequestNotFoundError() from exc
        if req.status not in {PaymentRequest.Status.PENDING, PaymentRequest.Status.SUBMITTED}:
            raise PaymentRequestInvalidError("Only pending/submitted payments can be approved.")

        now = timezone.now()
        # Cancel other active/trialing subs for this org.
        Subscription.objects.filter(organization_id=req.organization_id).exclude(
            status=Subscription.Status.CANCELLED
        ).update(status=Subscription.Status.CANCELLED)

        sub = Subscription.objects.create(
            organization_id=req.organization_id,
            plan=req.plan,
            status=Subscription.Status.ACTIVE,
            dodo_subscription_id="",
            current_period_start=now,
            current_period_end=self._period_end_for_plan(req.plan, now),
            trial_end=None,
            payment_method=req.provider,
            payment_method_ref=req.transaction_id,
            auto_charge=False,
            last_charged_at=now,
        )
        self._issue_paid_documents(
            sub,
            payment_provider=req.provider,
            payment_reference=req.transaction_id or req.reference,
            to_email=getattr(req.requested_by, "email", ""),
        )
        PaymentEvent.objects.create(
            provider=req.provider,
            event_type="payment.approved",
            payload={
                "payment_request_id": str(req.id),
                "reference": req.reference,
                "transaction_id": req.transaction_id,
                "organization_id": str(req.organization_id),
                "plan_code": req.plan.code,
                "approved_by": str(admin_id),
            },
            processed_at=now,
        )

        Organization.objects.filter(pk=req.organization_id).update(
            plan=self._organization_plan(req.plan.code)
        )

        from apps.analytics.models import PublicEvent

        PublicEvent.objects.create(
            name=PublicEvent.Name.PAID_UPGRADE,
            plan_code=req.plan.code,
            metadata={"source": "manual_payment"},
        )

        req.status = PaymentRequest.Status.APPROVED
        req.reviewed_by_id = admin_id
        req.reviewed_at = now
        req.subscription = sub
        req.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "subscription",
                "updated_at",
            ]
        )
        return self._payment_request_dict(req, include_org=True)

    def reject_manual_payment(self, admin_id: UUID, request_id: UUID, reason: str = "") -> dict:
        try:
            req = PaymentRequest.objects.select_related("plan", "organization").get(pk=request_id)
        except PaymentRequest.DoesNotExist as exc:
            raise PaymentRequestNotFoundError() from exc
        if req.status not in {PaymentRequest.Status.PENDING, PaymentRequest.Status.SUBMITTED}:
            raise PaymentRequestInvalidError("Only pending/submitted payments can be rejected.")
        req.status = PaymentRequest.Status.REJECTED
        req.rejection_reason = reason.strip()
        req.reviewed_by_id = admin_id
        req.reviewed_at = timezone.now()
        req.save(
            update_fields=[
                "status",
                "rejection_reason",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )
        PaymentEvent.objects.create(
            provider=req.provider,
            event_type="payment.rejected",
            payload={
                "payment_request_id": str(req.id),
                "reference": req.reference,
                "reason": req.rejection_reason,
                "rejected_by": str(admin_id),
            },
            processed_at=timezone.now(),
        )
        return self._payment_request_dict(req, include_org=True)

    def _payment_request_dict(self, req: PaymentRequest, *, include_org: bool = False) -> dict:
        data = {
            "id": str(req.id),
            "organization_id": str(req.organization_id),
            "plan_code": req.plan.code,
            "plan_name": req.plan.name,
            "provider": req.provider,
            "status": req.status,
            "amount_cents": req.amount_cents,
            "currency": req.currency,
            "reference": req.reference,
            "payer_phone": req.payer_phone,
            "payer_name": req.payer_name,
            "transaction_id": req.transaction_id,
            "notes": req.notes,
            "rejection_reason": req.rejection_reason,
            "subscription_id": str(req.subscription_id) if req.subscription_id else None,
            "requested_by_id": str(req.requested_by_id) if req.requested_by_id else None,
            "reviewed_by_id": str(req.reviewed_by_id) if req.reviewed_by_id else None,
            "reviewed_at": req.reviewed_at,
            "created_at": req.created_at,
            "updated_at": req.updated_at,
        }
        if include_org:
            data["organization_name"] = getattr(req.organization, "name", "")
            data["requested_by_email"] = getattr(req.requested_by, "email", "") or ""
        return data

    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        if self._memberships.get(user_id, organization_id) is None:
            raise NotOrganizationMemberError()

    def _require_owner_or_admin(self, user_id: UUID, organization_id: UUID) -> None:
        membership = self._memberships.get(user_id, organization_id)
        if membership is None:
            raise NotOrganizationMemberError()
        if membership.role not in {MembershipRole.OWNER, MembershipRole.ADMIN}:
            raise InsufficientRoleError()

    @staticmethod
    def _organization_plan(plan_code: str) -> str:
        """Map a billing plan code to the organization's coarse plan bucket.

        Organization.plan predates the public catalog and only understands
        free/starter/pro/enterprise. Keep it consistent while billing plans take
        their own codes (solo/business/agency).
        """
        return {
            "solo": Organization.Plan.STARTER,
            "solo_annual": Organization.Plan.STARTER,
            "starter": Organization.Plan.STARTER,
            "business": Organization.Plan.PRO,
            "business_annual": Organization.Plan.PRO,
            "pro": Organization.Plan.PRO,
            "agency": Organization.Plan.ENTERPRISE,
            "agency_annual": Organization.Plan.ENTERPRISE,
            "business_legacy": Organization.Plan.ENTERPRISE,
        }.get(plan_code, Organization.Plan.FREE)

    @staticmethod
    def _plan_dto(p: Plan) -> PlanDTO:
        return PlanDTO(
            id=p.id,
            code=p.code,
            name=p.name,
            amount_cents=p.amount_cents,
            currency=p.currency,
            interval=p.interval,
            trial_days=p.trial_days,
            features=p.features or {},
            is_active=p.is_active,
        )

    @staticmethod
    def _subscription_dto(s: Subscription) -> SubscriptionDTO:
        trial_days_left = 0
        is_trial_expired = False
        if s.trial_end:
            seconds = (s.trial_end - timezone.now()).total_seconds()
            is_trial_expired = seconds <= 0
            trial_days_left = max(0, int((seconds + 86399) // 86400)) if seconds > 0 else 0
        return SubscriptionDTO(
            id=s.id,
            organization_id=s.organization_id,
            plan_id=s.plan_id,
            plan_code=s.plan.code,
            status=s.status,
            dodo_subscription_id=s.dodo_subscription_id,
            current_period_start=s.current_period_start,
            current_period_end=s.current_period_end,
            cancel_at_period_end=s.cancel_at_period_end,
            trial_end=s.trial_end,
            payment_method=s.payment_method,
            card_last4=s.card_last4,
            card_brand=s.card_brand,
            auto_charge=s.auto_charge,
            trial_days_left=trial_days_left,
            is_trial_expired=is_trial_expired,
            created_at=s.created_at,
            plan_name=s.plan.name,
            plan_interval=s.plan.interval,
            amount_cents=s.plan.amount_cents,
            grace_period_ends_at=s.grace_period_ends_at,
            renewal_attempts=s.renewal_attempts,
            last_renewal_error=s.last_renewal_error,
        )

    def attach_card(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        payment_method_ref: str,
        card_last4: str = "",
        card_brand: str = "",
        plan_code: str | None = None,
    ) -> SubscriptionDTO:
        """Attach a payment method so the trial auto-charges when it ends.

        Production accepts mobile-money refs ("mtn_momo:<phone>" /
        "orange_money:<phone>"); card refs are only accepted in Dodo stub
        mode — in production cards must go through checkout.
        """
        self._require_owner_or_admin(actor_id, organization_id)
        ref = (payment_method_ref or "").strip()
        method_prefix = ref.split(":", 1)[0]
        is_mobile_ref = (
            method_prefix
            in {
                PaymentIntent.Method.MTN_MOMO.value,
                PaymentIntent.Method.ORANGE_MONEY.value,
            }
            and ":" in ref
            and ref.split(":", 1)[1].strip()
        )
        is_card_ref = ref.startswith(("card_", "pm_"))
        if is_card_ref and not self._dodo.is_stub:
            raise ValidationError(
                "Cards must be added via checkout in production. "
                "Use mobile money (mtn_momo:<phone>) to add a payment method."
            )
        if not is_mobile_ref and not is_card_ref:
            raise ValidationError(
                "Use a card reference from checkout, or mobile money as "
                "'mtn_momo:<phone>' / 'orange_money:<phone>'."
            )
        self.seed_plans()
        sub = (
            Subscription.objects.filter(organization_id=organization_id)
            .exclude(status=Subscription.Status.CANCELLED)
            .select_related("plan")
            .order_by("-created_at")
            .first()
        )
        if sub is None:
            code = (plan_code or "starter").strip().lower()
            try:
                plan = Plan.objects.get(code=code, is_active=True)
            except Plan.DoesNotExist:
                plan = Plan.objects.filter(is_active=True).order_by("amount_cents").first()
            if plan is None:
                raise PlanNotFoundError("No plans available to start a trial.")
            now = timezone.now()
            trial_days = int(plan.trial_days or getattr(settings, "TRIAL_DAYS", 30) or 30)
            sub = Subscription.objects.create(
                organization_id=organization_id,
                plan=plan,
                status=Subscription.Status.TRIALING if trial_days else Subscription.Status.ACTIVE,
                dodo_subscription_id=f"card_{uuid4().hex[:12]}",
                current_period_start=now,
                current_period_end=self._period_end_for_plan(plan, now),
                trial_end=now + timedelta(days=trial_days) if trial_days else None,
                payment_method=method_prefix if is_mobile_ref else "card",
                auto_charge=True,
            )
            Organization.objects.filter(pk=organization_id).update(
                plan=self._organization_plan(plan.code)
            )
        if is_mobile_ref:
            sub.payment_method = method_prefix
            sub.payment_method_ref = ref
            sub.card_last4 = ""
            sub.card_brand = ""
        else:
            sub.payment_method = "card"
            sub.payment_method_ref = ref
            sub.card_last4 = (card_last4 or "")[:4]
            sub.card_brand = card_brand or ""
        # A stored method means automatic renewal/charge when payment is due.
        sub.auto_charge = True
        sub.save(
            update_fields=[
                "payment_method",
                "payment_method_ref",
                "card_last4",
                "card_brand",
                "auto_charge",
                "updated_at",
            ]
        )
        return self._subscription_dto(sub)

    def update_payment_method(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        payment_method_ref: str,
        card_last4: str = "",
        card_brand: str = "",
    ) -> SubscriptionDTO:
        """Update the payment method on a trial or active subscription.

        Cards are only allowed when Dodo is in stub mode (development).
        In production, only mobile money refs are accepted; card updates are
        rejected with a clear message to use the proper checkout flow.
        """
        self._require_owner_or_admin(actor_id, organization_id)
        sub = (
            Subscription.objects.filter(organization_id=organization_id)
            .exclude(status=Subscription.Status.CANCELLED)
            .select_related("plan")
            .order_by("-created_at")
            .first()
        )
        if sub is None:
            raise ValidationError("No active subscription found.")
        ref = (payment_method_ref or "").strip()
        prefix = ref.split(":", 1)[0]
        is_mobile_ref = (
            prefix
            in {
                PaymentIntent.Method.MTN_MOMO.value,
                PaymentIntent.Method.ORANGE_MONEY.value,
            }
            and ":" in ref
            and ref.split(":", 1)[1].strip()
        )
        is_card_ref = ref.startswith(("card_", "pm_"))
        if not self._dodo.is_stub and is_card_ref:
            raise ValidationError(
                "Card payments must be added via the checkout flow. "
                "Use mobile money to add a payment method."
            )
        if not is_mobile_ref and not is_card_ref:
            raise ValidationError(
                "Use mobile money as 'mtn_momo:<phone>' / 'orange_money:<phone>', "
                "or a card reference from checkout."
            )
        sub.payment_method = prefix if is_mobile_ref else "card"
        sub.payment_method_ref = ref
        if is_mobile_ref:
            sub.card_last4 = ""
            sub.card_brand = ""
        else:
            sub.card_last4 = (card_last4 or "")[:4]
            sub.card_brand = card_brand or ""
        # A stored method means automatic renewal when payment is due.
        sub.auto_charge = True
        sub.save(
            update_fields=[
                "payment_method",
                "payment_method_ref",
                "card_last4",
                "card_brand",
                "auto_charge",
                "updated_at",
            ]
        )
        return self._subscription_dto(sub)

    def cancel_subscription(self, actor_id: UUID, organization_id: UUID) -> dict:
        """Schedule cancellation at the end of the current paid/trial period.

        Access continues until the period ends; the renewal job then cancels
        the subscription without charging. Use reactivate to undo this.
        """
        self._require_owner_or_admin(actor_id, organization_id)
        sub = (
            Subscription.objects.filter(organization_id=organization_id)
            .exclude(status=Subscription.Status.CANCELLED)
            .select_related("plan")
            .order_by("-created_at")
            .first()
        )
        if sub is None:
            raise ValidationError("No active subscription found.")
        sub.cancel_at_period_end = True
        sub.save(update_fields=["cancel_at_period_end", "updated_at"])
        effective_end = sub.trial_end or sub.current_period_end
        return {
            "cancelled": True,
            "cancel_at_period_end": True,
            "status": sub.status,
            "plan_code": sub.plan.code,
            "effective_at": effective_end.isoformat() if effective_end else None,
        }

    def reactivate_subscription(self, actor_id: UUID, organization_id: UUID) -> dict:
        """Undo a scheduled cancellation. For an already-cancelled or
        period-expired subscription, a new checkout/payment is required —
        reactivation never fabricates a paid period."""
        self._require_owner_or_admin(actor_id, organization_id)
        sub = (
            Subscription.objects.filter(
                organization_id=organization_id,
                cancel_at_period_end=True,
            )
            .exclude(status=Subscription.Status.CANCELLED)
            .select_related("plan")
            .order_by("-created_at")
            .first()
        )
        if sub is None:
            raise ValidationError(
                "No scheduled cancellation to undo. If your subscription has "
                "already ended, complete checkout to resubscribe."
            )
        sub.cancel_at_period_end = False
        sub.save(update_fields=["cancel_at_period_end", "updated_at"])
        return {
            "reactivated": True,
            "cancel_at_period_end": False,
            "status": sub.status,
            "plan_code": sub.plan.code,
        }

    def charge_expired_trials(self) -> dict:
        """
        Charge trials that ended. Runs on a schedule.
        - Dodo stub cards: off-session charge (development only).
        - Winlib mobile money: a real RENEWAL collection is created for the
          stored phone; confirmation activates via webhook/renewal refresh,
          and the subscription sits in grace (past_due) until then.
        - cancel_at_period_end trials are cancelled without charging.
        """
        now = timezone.now()
        summary = {
            "charged": 0,
            "failed": 0,
            "pending": 0,
            "cancelled": 0,
            "checked_at": now.isoformat(),
        }

        # Trials the customer cancelled at period end: cancel, never charge.
        for sub in Subscription.objects.filter(
            status=Subscription.Status.TRIALING,
            cancel_at_period_end=True,
            trial_end__lte=now,
        ).select_related("plan"):
            sub.status = Subscription.Status.CANCELLED
            sub.save(update_fields=["status", "updated_at"])
            self._notify_org_admins(
                sub,
                title=f"{sub.plan.name} trial ended — subscription cancelled",
                body=(
                    "Your trial ended and the subscription was cancelled as requested. "
                    "Choose a plan to resubscribe."
                ),
                notification_type="info",
                dedupe_key=f"trialcancel:{sub.id.hex[:16]}:{now.strftime('%Y%m%d')}",
            )
            summary["cancelled"] += 1

        due = (
            Subscription.objects.filter(
                status=Subscription.Status.TRIALING,
                auto_charge=True,
                cancel_at_period_end=False,
                trial_end__lte=now,
            )
            .exclude(payment_method_ref="")
            .select_related("plan", "organization")
        )
        for sub in due:
            # ── Dodo stub cards (development) ──
            if self._dodo.is_stub and sub.payment_method == "card":
                try:
                    result = self._dodo.charge_off_session(
                        organization_id=str(sub.organization_id),
                        payment_method_ref=sub.payment_method_ref,
                        amount_cents=sub.plan.amount_cents,
                        currency=sub.plan.currency or "usd",
                        description=f"Novixa {sub.plan.name} after trial",
                    )
                    self._issue_paid_documents(
                        sub,
                        payment_provider="dodo",
                        payment_reference=str(result.get("id") or sub.payment_method_ref),
                        provider_receipt_url=str(result.get("receipt_url") or ""),
                    )
                    sub.status = Subscription.Status.ACTIVE
                    sub.trial_end = None
                    sub.last_charged_at = now
                    sub.current_period_start = now
                    sub.current_period_end = self._period_end_for_plan(sub.plan, now)
                    sub.grace_period_ends_at = None
                    sub.renewal_attempts = 0
                    sub.last_renewal_error = ""
                    sub.save(
                        update_fields=[
                            "status",
                            "trial_end",
                            "last_charged_at",
                            "current_period_start",
                            "current_period_end",
                            "grace_period_ends_at",
                            "renewal_attempts",
                            "last_renewal_error",
                            "updated_at",
                        ]
                    )
                    Organization.objects.filter(pk=sub.organization_id).update(
                        plan=self._organization_plan(sub.plan.code)
                    )
                    summary["charged"] += 1
                except Exception as exc:
                    self._mark_past_due(
                        sub,
                        now=now,
                        reason="Trial-ending payment failed. Update your payment method.",
                        notify=True,
                        increment_attempt=True,
                    )
                    sub.last_renewal_error = str(exc)[:1000]
                    sub.save(update_fields=["last_renewal_error", "updated_at"])
                    summary["failed"] += 1
                continue

            # ── Winlib mobile money ──
            try:
                method_enum = PaymentIntent.Method(sub.payment_method)
            except ValueError:
                method_enum = None
            phone = ""
            if sub.payment_method_ref and ":" in sub.payment_method_ref:
                suffix = sub.payment_method_ref.split(":", 1)[1].strip()
                if suffix and suffix != sub.payment_method_ref:
                    phone = suffix
            if not phone:
                previous = (
                    PaymentIntent.objects.filter(
                        organization_id=sub.organization_id,
                        status=PaymentIntent.Status.SUCCEEDED,
                    )
                    .exclude(payer_phone="")
                    .order_by("-paid_at", "-created_at")
                    .first()
                )
                phone = previous.payer_phone if previous else ""
            if method_enum is None or not self._winlib.is_configured or not phone.strip():
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "Your trial ended and no usable mobile-money method is on file "
                        "for automatic renewal. Add a payment method or complete checkout."
                    ),
                    notify=True,
                    increment_attempt=True,
                )
                summary["failed"] += 1
                continue

            reference = self._renewal_reference(sub)
            intent = PaymentIntent.objects.filter(reference=reference).first()
            if intent is None:
                intent = PaymentIntent.objects.create(
                    organization_id=sub.organization_id,
                    plan=sub.plan,
                    subscription=sub,
                    purpose=PaymentIntent.Purpose.RENEWAL,
                    method=method_enum,
                    amount_cents=sub.plan.amount_cents,
                    currency="USD",
                    reference=reference,
                    payer_phone=phone.strip(),
                )
                provider_map = {
                    PaymentIntent.Method.MTN_MOMO: "mtn",
                    PaymentIntent.Method.ORANGE_MONEY: "orange",
                    PaymentIntent.Method.CARD: "stripe",
                }
                try:
                    payment = self._winlib.create_payment(
                        provider=provider_map[method_enum],
                        amount_cents=intent.amount_cents,
                        currency=intent.currency,
                        external_id=intent.reference,
                        phone=phone.strip(),
                        idempotency_key=intent.reference,
                    )
                except WinlibError as exc:
                    intent.status = PaymentIntent.Status.FAILED
                    intent.provider_payload = {"error": str(exc)[:500]}
                    intent.save(update_fields=["status", "provider_payload", "updated_at"])
                    self._mark_past_due(
                        sub,
                        now=now,
                        reason="Could not start your trial-ending Winlib payment. Complete checkout to renew.",
                        notify=True,
                        increment_attempt=True,
                    )
                    summary["failed"] += 1
                    continue
                intent.provider_payment_id = payment.id
                intent.status = self._intent_status(payment.status)
                intent.provider_payload = payment.raw
                if payment.client_secret or payment.publishable_key:
                    intent.checkout_data = {
                        "client_secret": payment.client_secret,
                        "publishable_key": payment.publishable_key,
                    }
                intent.save(
                    update_fields=[
                        "provider_payment_id",
                        "status",
                        "provider_payload",
                        "checkout_data",
                        "updated_at",
                    ]
                )
            if intent.status == PaymentIntent.Status.SUCCEEDED:
                self._activate_payment_intent(intent.id)
                summary["charged"] += 1
            elif intent.status == PaymentIntent.Status.FAILED:
                self._mark_past_due(
                    sub,
                    now=now,
                    reason="Your trial-ending Winlib payment failed. Update your payment method or complete checkout.",
                    notify=True,
                    increment_attempt=True,
                )
                summary["failed"] += 1
            else:
                self._mark_past_due(
                    sub,
                    now=now,
                    reason=(
                        "Trial-ending payment is awaiting confirmation. Approve the "
                        "mobile-money prompt to activate your plan."
                    ),
                    notify=True,
                    increment_attempt=True,
                )
                summary["pending"] += 1
        return summary

    _RENEWAL_BUCKETS = ((7, 6.0), (3, 2.0), (1, 0.0))

    def send_renewal_reminders(self) -> dict:
        """Notify owners/admins at 7, 3 and 1 days before a trial ends or a
        paid period renews. Each bucket is recorded once per subscription."""
        from apps.dashboard.infrastructure.models import Notification
        from apps.security.infrastructure.models import AuditLog

        now = timezone.now()
        notifications = 0
        reminded = 0
        candidates = Subscription.objects.filter(
            status__in=[Subscription.Status.TRIALING, Subscription.Status.ACTIVE]
        ).select_related("plan")

        for sub in candidates:
            is_trial = sub.status == Subscription.Status.TRIALING
            target = sub.trial_end if is_trial else sub.current_period_end
            if target is None:
                continue
            days_left = (target - now).total_seconds() / 86400
            if days_left <= 0:
                continue
            bucket = None
            for days, low in self._RENEWAL_BUCKETS:
                if low < days_left <= days:
                    bucket = days
                    break
            if bucket is None:
                continue

            kind = "trial" if is_trial else "renewal"
            dedupe_key = f"{sub.id}:{kind}:{bucket}"
            if AuditLog.objects.filter(
                action="billing.renewal_reminder",
                resource_id=dedupe_key,
            ).exists():
                continue

            recipient_ids = list(
                Membership.objects.filter(
                    organization_id=sub.organization_id,
                    role__in=[MembershipRole.OWNER.value, MembershipRole.ADMIN.value],
                    user__is_active=True,
                )
                .values_list("user_id", flat=True)
                .distinct()
            )
            if not recipient_ids:
                continue

            day_label = "1 day" if bucket == 1 else f"{bucket} days"
            due_label = target.strftime("%b %d, %Y")
            if is_trial:
                title = f"Your free trial ends in {day_label}"
                body = (
                    f"Your {sub.plan.name} trial ends on {due_label}. "
                    "Choose a plan to keep your workspace active."
                )
                notification_type = Notification.Type.WARNING
            else:
                title = f"Your {sub.plan.name} plan renews in {day_label}"
                body = (
                    f"Your subscription renews on {due_label}. "
                    "Make sure your payment method is up to date."
                )
                notification_type = Notification.Type.INFO

            Notification.objects.bulk_create(
                [
                    Notification(
                        user_id=user_id,
                        organization_id=sub.organization_id,
                        title=title,
                        body=body,
                        type=notification_type,
                        link="/billing",
                    )
                    for user_id in recipient_ids
                ]
            )
            AuditLog.objects.create(
                action="billing.renewal_reminder",
                organization_id=sub.organization_id,
                resource_type="subscription",
                resource_id=dedupe_key,
                metadata={
                    "subscription_id": str(sub.id),
                    "kind": kind,
                    "days": bucket,
                    "recipients": len(recipient_ids),
                },
            )
            notifications += len(recipient_ids)
            reminded += 1

        return {
            "subscriptions": reminded,
            "notifications": notifications,
            "checked_at": now.isoformat(),
        }

    @staticmethod
    def _invoice_dto(i: Invoice) -> InvoiceDTO:
        return InvoiceDTO(
            id=i.id,
            organization_id=i.organization_id,
            subscription_id=i.subscription_id,
            number=i.number,
            amount_cents=i.amount_cents,
            tax_cents=i.tax_cents,
            status=i.status,
            hosted_url=i.hosted_url,
            pdf_url=i.pdf_url,
            issued_at=i.issued_at,
            paid_at=i.paid_at,
            receipt_number=i.receipt_number or "",
            receipt_url=i.receipt_url,
            payment_provider=i.payment_provider,
            payment_reference=i.payment_reference,
            emailed_to=i.emailed_to,
            emailed_at=i.emailed_at,
        )

    def _issue_paid_documents(
        self,
        sub: Subscription,
        *,
        payment_provider: str,
        payment_reference: str,
        to_email: str = "",
        provider_receipt_url: str = "",
    ) -> Invoice:
        existing = Invoice.objects.filter(
            subscription=sub, payment_reference=payment_reference
        ).first()
        if existing:
            return existing
        now = timezone.now()
        token = uuid4().hex[:10].upper()
        frontend = getattr(settings, "FRONTEND_URL", "https://novixa.ai").rstrip("/")
        if not to_email:
            membership = (
                Membership.objects.filter(organization_id=sub.organization_id)
                .select_related("user")
                .order_by("created_at")
                .first()
            )
            to_email = membership.user.email if membership else ""
        invoice = Invoice.objects.create(
            organization_id=sub.organization_id,
            subscription=sub,
            number=f"INV-{token}",
            receipt_number=f"RCT-{token}",
            amount_cents=sub.plan.amount_cents,
            tax_cents=0,
            status=Invoice.Status.PAID,
            hosted_url=f"{frontend}/billing?invoice=INV-{token}",
            receipt_url=provider_receipt_url or f"{frontend}/billing?receipt=RCT-{token}",
            payment_provider=payment_provider,
            payment_reference=payment_reference,
            issued_at=now,
            paid_at=now,
            emailed_to=to_email,
            emailed_at=now if to_email else None,
        )
        if to_email:
            body = (
                f"Payment received for {sub.plan.name}.\n\n"
                f"Invoice: {invoice.number}\nReceipt: {invoice.receipt_number}\n"
                f"Amount: ${invoice.amount_cents / 100:.2f} USD\n"
                f"Payment method: {payment_provider}\nReference: {payment_reference}\n\n"
                f"View your records: {frontend}/billing\n"
            )
            transaction.on_commit(
                lambda: send_mail(
                    f"Novixa payment receipt {invoice.receipt_number}",
                    body,
                    settings.DEFAULT_FROM_EMAIL,
                    [to_email],
                    fail_silently=True,
                )
            )
        return invoice
