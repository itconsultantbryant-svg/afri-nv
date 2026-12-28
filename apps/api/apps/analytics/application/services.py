"""Analytics application services — real database metrics only.

No metric is fabricated or seeded with a baseline. When an organization has no
underlying records for a metric, the response says so explicitly (``available``
false / empty series / ``None``) so the UI can show an honest empty state.
"""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository


class AnalyticsService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    def overview(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        mrr = self._mrr_cents(organization_id)
        arr = mrr * 12
        customers = self._active_subscriptions(organization_id)
        total_subscriptions = self._total_subscriptions(organization_id)
        churn = self._churn_rate(organization_id)
        ai_tokens = self._ai_tokens(organization_id)
        paid_invoices = self._paid_invoice_totals(organization_id)
        csat = self._csat(organization_id)
        return {
            "organization_id": str(organization_id),
            "revenue": mrr,  # current monthly revenue cents
            "mrr": mrr,
            "arr": arr,
            "customers": customers,
            "churn_rate": churn,
            "churn_available": total_subscriptions > 0,
            "ai_tokens": ai_tokens,
            "paid_invoice_total_cents": paid_invoices["total_cents"],
            "paid_invoice_count": paid_invoices["count"],
            "csat": csat,
        }

    def revenue_series(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        """Monthly paid-invoice revenue for the last 12 months (real records only)."""
        self._require_member(actor_id, organization_id)
        try:
            from apps.billing.infrastructure.models import Invoice
        except Exception:
            return []
        now = timezone.now()
        current_month = now.date().replace(day=1)
        start_index = current_month.year * 12 + (current_month.month - 1) - 11
        start_date = date(start_index // 12, start_index % 12 + 1, 1)
        rows = (
            Invoice.objects.filter(
                organization_id=organization_id,
                status=Invoice.Status.PAID,
                paid_at__gte=start_date,
            )
            .annotate(month=TruncMonth("paid_at"))
            .values("month")
            .annotate(amount_cents=Sum("amount_cents"))
            .order_by("month")
        )
        by_month = {
            row["month"].date().replace(day=1).isoformat(): int(row["amount_cents"] or 0)
            for row in rows
            if row["month"] is not None
        }
        # Fill missing calendar months with real zero revenue (not a synthetic curve).
        series: list[dict] = []
        for offset in range(12):
            index = start_index + offset
            key = date(index // 12, index % 12 + 1, 1).isoformat()
            series.append({"period": key, "amount_cents": by_month.get(key, 0)})
        return series

    def mrr(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        return {"mrr_cents": self._mrr_cents(organization_id)}

    def arr(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        return {"arr_cents": self._mrr_cents(organization_id) * 12}

    def retention(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        total = self._total_subscriptions(organization_id)
        churn = self._churn_rate(organization_id)
        return {
            "retention_rate": round(1 - churn, 4) if total else 0.0,
            "churn_rate": churn,
            "available": total > 0,
            "cohorts": [],
            "reason": None
            if total
            else "Cohort retention requires subscription history; none recorded yet.",
        }

    def churn(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        total = self._total_subscriptions(organization_id)
        return {
            "churn_rate": self._churn_rate(organization_id),
            "available": total > 0,
            "cancelled": self._cancelled_subscriptions(organization_id),
            "total_subscriptions": total,
        }

    def ai_usage(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        return {
            "tokens": self._ai_tokens(organization_id),
            "series": self._ai_series(organization_id),
        }

    def performance(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        success_rate, total_runs = self._automation_success_rate(organization_id)
        return {
            "avg_latency_ms": None,
            "p95_latency_ms": None,
            "latency_available": False,
            "latency_reason": "Request latency is not instrumented on this deployment.",
            "automation_success_rate": success_rate,
            "automation_runs": total_runs,
            "automation_available": total_runs > 0,
        }

    def satisfaction(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        csat, count = self._csat_with_count(organization_id)
        return {
            "csat": csat,
            "nps": None,
            "available": count > 0,
            "sample_size": count,
            "source": "client_feedback_ratings",
            "reason": None if count else "No rated client feedback has been recorded yet.",
        }

    # ── Real metric helpers ────────────────────────────────────

    def _mrr_cents(self, organization_id: UUID) -> int:
        try:
            from apps.billing.infrastructure.models import Subscription

            total = 0
            for sub in Subscription.objects.filter(
                organization_id=organization_id,
                status__in=["active", "trialing"],
            ).select_related("plan"):
                amount = sub.plan.amount_cents
                if sub.plan.interval == "year":
                    amount = amount // 12
                total += amount
            return total
        except Exception:
            return 0

    def _active_subscriptions(self, organization_id: UUID) -> int:
        try:
            from apps.billing.infrastructure.models import Subscription

            return Subscription.objects.filter(
                organization_id=organization_id, status__in=["active", "trialing"]
            ).count()
        except Exception:
            return 0

    def _total_subscriptions(self, organization_id: UUID) -> int:
        try:
            from apps.billing.infrastructure.models import Subscription

            return Subscription.objects.filter(organization_id=organization_id).count()
        except Exception:
            return 0

    def _cancelled_subscriptions(self, organization_id: UUID) -> int:
        try:
            from apps.billing.infrastructure.models import Subscription

            return Subscription.objects.filter(
                organization_id=organization_id, status="cancelled"
            ).count()
        except Exception:
            return 0

    def _churn_rate(self, organization_id: UUID) -> float:
        total = self._total_subscriptions(organization_id)
        if total == 0:
            return 0.0
        return round(self._cancelled_subscriptions(organization_id) / total, 4)

    def _paid_invoice_totals(self, organization_id: UUID) -> dict:
        try:
            from apps.billing.infrastructure.models import Invoice

            qs = Invoice.objects.filter(organization_id=organization_id, status=Invoice.Status.PAID)
            total = qs.aggregate(total=Sum("amount_cents")).get("total") or 0
            return {"total_cents": int(total), "count": qs.count()}
        except Exception:
            return {"total_cents": 0, "count": 0}

    def _ai_tokens(self, organization_id: UUID) -> int:
        try:
            from apps.dashboard.infrastructure.models import AiUsageRecord

            result = AiUsageRecord.objects.filter(organization_id=organization_id).aggregate(
                total=Sum("tokens")
            )
            return int(result["total"] or 0)
        except Exception:
            return 0

    def _ai_series(self, organization_id: UUID) -> list[dict]:
        try:
            from apps.dashboard.infrastructure.models import AiUsageRecord

            now = timezone.now()
            start = (now.replace(day=1) - timedelta(days=150)).replace(day=1)
            rows = (
                AiUsageRecord.objects.filter(organization_id=organization_id, created_at__gte=start)
                .annotate(month=TruncMonth("created_at"))
                .values("month")
                .annotate(tokens=Sum("tokens"))
                .order_by("month")
            )
            return [
                {
                    "period": row["month"].date().replace(day=1).isoformat(),
                    "tokens": int(row["tokens"] or 0),
                }
                for row in rows
                if row["month"] is not None
            ]
        except Exception:
            return []

    def _automation_success_rate(self, organization_id: UUID) -> tuple[float | None, int]:
        try:
            from apps.automations.infrastructure.models import AutomationRun

            qs = AutomationRun.objects.filter(organization_id=organization_id)
            total = qs.count()
            if total == 0:
                return None, 0
            ok = qs.filter(status="succeeded").count()
            return round(ok / total, 4), total
        except Exception:
            return None, 0

    def _csat_with_count(self, organization_id: UUID) -> tuple[float | None, int]:
        try:
            from apps.crm.infrastructure.models import ClientFeedback

            qs = ClientFeedback.objects.filter(
                organization_id=organization_id, rating__isnull=False
            )
            count = qs.count()
            if count == 0:
                return None, 0
            total = qs.aggregate(total=Sum("rating")).get("total") or 0
            return round(float(total) / count, 2), count
        except Exception:
            return None, 0

    def _csat(self, organization_id: UUID) -> float | None:
        csat, _ = self._csat_with_count(organization_id)
        return csat

    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        if self._memberships.get(user_id, organization_id) is None:
            raise NotOrganizationMemberError()
