"""Reports application services."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.reports.application.dto import ReportDTO
from apps.reports.domain.entities import REPORT_TEMPLATES
from apps.reports.domain.exceptions import InvalidReportTypeError, ReportNotFoundError
from apps.reports.infrastructure.models import Report, ReportSchedule
from infrastructure.ai.llm import complete
from infrastructure.ai.organization_context import with_organization_context

logger = logging.getLogger("apps.reports")


class ReportService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    def list_reports(self, actor_id: UUID, organization_id: UUID) -> list[ReportDTO]:
        self._require_member(actor_id, organization_id)
        return [self._report_dto(r) for r in Report.objects.filter(organization_id=organization_id)]

    def get_report(self, actor_id: UUID, report_id: UUID) -> ReportDTO:
        report = self._get_report(report_id)
        self._require_member(actor_id, report.organization_id)
        return self._report_dto(report)

    def create_report(
        self,
        actor_id: UUID,
        organization_id: UUID,
        report_type: str,
        *,
        title: str = "",
        period_start: date | None = None,
        period_end: date | None = None,
    ) -> ReportDTO:
        return self.generate(
            actor_id,
            organization_id,
            report_type=report_type,
            title=title,
            period_start=period_start,
            period_end=period_end,
        )

    def generate(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        report_type: str,
        title: str = "",
        period_start: date | None = None,
        period_end: date | None = None,
    ) -> ReportDTO:
        self._require_member(actor_id, organization_id)
        if report_type not in Report.Type.values:
            raise InvalidReportTypeError(f"Unknown report type: {report_type}")

        today = timezone.now().date()
        if period_end is None:
            period_end = today
        if period_start is None:
            period_start = period_end - timedelta(days=30)

        report = Report.objects.create(
            organization_id=organization_id,
            type=report_type,
            title=title or f"{report_type.replace('_', ' ').title()} Report",
            period_start=period_start,
            period_end=period_end,
            status=Report.Status.PENDING,
            created_by_id=actor_id,
        )
        self._enqueue_generate(report.id)
        report.refresh_from_db()
        return self._report_dto(report)

    def templates(self) -> list[dict]:
        return list(REPORT_TEMPLATES)

    def process_report(self, report_id: str | UUID) -> ReportDTO:
        report = Report.objects.get(pk=report_id)
        report.status = Report.Status.GENERATING
        report.save(update_fields=["status", "updated_at"])
        try:
            metrics = self._collect_metrics(report)
            narrative = complete(
                f"Write a concise {report.type} report narrative for period "
                f"{report.period_start} to {report.period_end}.\n\n"
                f"Metrics:\n{metrics}\n\n"
                "Include highlights, risks, and recommended next steps in markdown. "
                "Use only the metrics and dates above; do not invent figures, dates, or events.",
                system=with_organization_context(
                    "You are a business intelligence analyst for Novixa.",
                    report.organization_id,
                ),
                organization_id=str(report.organization_id),
            )
            report.content = {
                "markdown": narrative,
                "metrics": metrics,
                "generated_at": timezone.now().isoformat(),
            }
            report.status = Report.Status.READY
            report.save(update_fields=["content", "status", "updated_at"])
        except Exception as exc:
            logger.exception("report_generation_failed", extra={"report_id": str(report_id)})
            report.status = Report.Status.FAILED
            report.content = {"error": str(exc)[:2000]}
            report.save(update_fields=["status", "content", "updated_at"])
        return self._report_dto(report)

    @staticmethod
    def _schedule_is_due(schedule: ReportSchedule, now) -> bool:
        last = schedule.last_run_at
        if last is None:
            return True
        last_local = timezone.localtime(last)
        now_local = timezone.localtime(now)
        period = schedule.period
        if period == ReportSchedule.Period.DAILY:
            return last_local.date() < now_local.date()
        if period == ReportSchedule.Period.WEEKLY:
            return (now_local - last_local) >= timedelta(days=7)
        if period == ReportSchedule.Period.MONTHLY:
            return (last_local.year, last_local.month) != (now_local.year, now_local.month)
        if period == ReportSchedule.Period.QUARTERLY:
            return (last_local.year, (last_local.month - 1) // 3) != (
                now_local.year,
                (now_local.month - 1) // 3,
            )
        if period == ReportSchedule.Period.ANNUAL:
            return last_local.year != now_local.year
        return False

    @staticmethod
    def _schedule_window(period: str, today: date) -> tuple[date, date]:
        """Reporting window for the most recently completed period."""
        if period == ReportSchedule.Period.DAILY:
            day = today - timedelta(days=1)
            return day, day
        if period == ReportSchedule.Period.WEEKLY:
            return today - timedelta(days=7), today - timedelta(days=1)
        if period == ReportSchedule.Period.MONTHLY:
            end = today.replace(day=1) - timedelta(days=1)
            return end.replace(day=1), end
        if period == ReportSchedule.Period.QUARTERLY:
            current_q = (today.month - 1) // 3
            prev_q = current_q - 1
            year = today.year
            if prev_q < 0:
                prev_q = 3
                year -= 1
            start_month = prev_q * 3 + 1
            end_month = prev_q * 3 + 3
            start = date(year, start_month, 1)
            end = (
                date(year, end_month + 1, 1) - timedelta(days=1)
                if end_month < 12
                else date(year, 12, 31)
            )
            return start, end
        # annual
        year = today.year - 1
        return date(year, 1, 1), date(year, 12, 31)

    def run_due_schedules(self, *, limit: int = 20) -> dict:
        """Generate reports for active schedules whose period has elapsed."""
        from apps.dashboard.infrastructure.models import Notification
        from apps.organizations.domain.entities import MembershipRole
        from apps.organizations.infrastructure.models import Membership

        now = timezone.now()
        today = timezone.localtime(now).date()
        schedules = ReportSchedule.objects.filter(is_active=True).order_by("created_at")[:200]
        generated = 0
        skipped = 0
        failed = 0

        for schedule in schedules:
            if not self._schedule_is_due(schedule, now):
                continue
            if generated + failed >= limit:
                break

            memberships = Membership.objects.filter(
                organization_id=schedule.organization_id
            ).order_by("created_at")
            actor_row = memberships.filter(role=MembershipRole.OWNER.value).first()
            if actor_row is None:
                actor_row = memberships.first()
            if actor_row is None:
                skipped += 1
                continue

            period_start, period_end = self._schedule_window(schedule.period, today)
            title = (
                f"{schedule.get_period_display()} "
                f"{schedule.report_type.replace('_', ' ').title()} Report"
            )
            try:
                report = self.generate(
                    actor_row.user_id,
                    schedule.organization_id,
                    report_type=schedule.report_type,
                    title=title,
                    period_start=period_start,
                    period_end=period_end,
                )
            except Exception:
                logger.exception("report_schedule_failed", extra={"schedule_id": str(schedule.id)})
                failed += 1
                continue

            schedule.last_run_at = now
            schedule.save(update_fields=["last_run_at", "updated_at"])
            generated += 1

            recipient_ids = list(
                memberships.filter(
                    role__in=[MembershipRole.OWNER.value, MembershipRole.ADMIN.value],
                    user__is_active=True,
                )
                .values_list("user_id", flat=True)
                .distinct()
            )
            if recipient_ids:
                Notification.objects.bulk_create(
                    [
                        Notification(
                            user_id=user_id,
                            organization_id=schedule.organization_id,
                            title=f"Scheduled report ready: {report.title}",
                            body=(
                                f"Your {schedule.get_period_display().lower()} "
                                f"{schedule.report_type} report for "
                                f"{period_start} to {period_end} is ready."
                            ),
                            type=(
                                Notification.Type.SUCCESS
                                if report.status == Report.Status.READY
                                else Notification.Type.WARNING
                            ),
                            link="/reports",
                        )
                        for user_id in recipient_ids
                    ]
                )

        return {"generated": generated, "skipped": skipped, "failed": failed}

    def _enqueue_generate(self, report_id: UUID) -> None:
        from infrastructure.celery.tasks import process_report_generation

        rid = str(report_id)
        if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False) or getattr(
            settings, "REPORTS_PROCESS_INLINE", True
        ):
            self.process_report(rid)
            return

        def _enqueue() -> None:
            try:
                process_report_generation.delay(rid)
            except Exception:
                self.process_report(rid)

        transaction.on_commit(_enqueue)

    def _collect_metrics(self, report: Report) -> dict:
        org_id = report.organization_id
        metrics: dict = {"organization_id": str(org_id), "type": report.type}

        try:
            from apps.crm.infrastructure.models import (
                Company,
                Contact,
                Lead,
                Opportunity,
            )

            metrics["crm"] = {
                "companies": Company.objects.filter(organization_id=org_id).count(),
                "contacts": Contact.objects.filter(organization_id=org_id).count(),
                "leads": Lead.objects.filter(organization_id=org_id).count(),
                "opportunities": Opportunity.objects.filter(organization_id=org_id).count(),
                "pipeline_amount": float(
                    sum(
                        (
                            o.amount
                            for o in Opportunity.objects.filter(organization_id=org_id)
                            if o.stage
                            not in (
                                Opportunity.Stage.CLOSED_WON,
                                Opportunity.Stage.CLOSED_LOST,
                            )
                        ),
                        Decimal("0"),
                    )
                ),
                "won_amount": float(
                    sum(
                        (
                            o.amount
                            for o in Opportunity.objects.filter(
                                organization_id=org_id,
                                stage=Opportunity.Stage.CLOSED_WON,
                            )
                        ),
                        Decimal("0"),
                    )
                ),
            }
        except Exception:
            metrics["crm"] = {"available": False}

        try:
            from apps.automations.infrastructure.models import AutomationRun
            from apps.workflows.infrastructure.models import Workflow

            metrics["automations"] = {
                "workflows": Workflow.objects.filter(organization_id=org_id).count(),
                "runs": AutomationRun.objects.filter(organization_id=org_id).count(),
            }
        except Exception:
            metrics["automations"] = {"available": False}

        try:
            from apps.marketing.infrastructure.models import Campaign, MarketingAsset

            metrics["marketing"] = {
                "assets": MarketingAsset.objects.filter(organization_id=org_id).count(),
                "campaigns": Campaign.objects.filter(organization_id=org_id).count(),
            }
        except Exception:
            metrics["marketing"] = {"available": False}

        try:
            from apps.support.infrastructure.models import Ticket

            qs = Ticket.objects.filter(organization_id=org_id)
            metrics["support"] = {
                "tickets": qs.count(),
                "open": qs.filter(status=Ticket.Status.OPEN).count(),
            }
        except Exception:
            metrics["support"] = {"available": False}

        try:
            from apps.dashboard.infrastructure.models import AiUsageRecord

            metrics["ai_usage"] = AiUsageRecord.objects.filter(organization_id=org_id).count()
        except Exception:
            metrics["ai_usage"] = 0

        # Finance (AI Finance Officer): approved income/expense in period,
        # net, receivables, and overdue invoices. Amounts are reported in
        # record currency; converted totals are included only when an explicit
        # manual FX rate exists (no fabricated rates).
        try:
            from apps.finance.infrastructure.models import ExchangeRate, Expense, Income, Invoice
            from apps.organizations.infrastructure.models import Organization

            start = report.period_start
            end = report.period_end
            org = Organization.objects.filter(pk=org_id).only("base_currency").first()
            base_currency = ((org.base_currency if org else "") or "USD").upper()
            as_of = end or timezone.now().date()

            def _rate_for(quote: str) -> Decimal | None:
                quote = (quote or base_currency).upper()
                if quote == base_currency:
                    return Decimal("1")
                row = (
                    ExchangeRate.objects.filter(
                        organization_id=org_id,
                        base_currency=base_currency,
                        quote_currency=quote,
                        effective_date__lte=as_of,
                    )
                    .order_by("-effective_date", "-created_at")
                    .first()
                )
                if row:
                    return Decimal(str(row.rate))
                # allow inverse rate if only base->quote was stored
                inverse = (
                    ExchangeRate.objects.filter(
                        organization_id=org_id,
                        base_currency=quote,
                        quote_currency=base_currency,
                        effective_date__lte=as_of,
                    )
                    .order_by("-effective_date", "-created_at")
                    .first()
                )
                if inverse and Decimal(str(inverse.rate)) != 0:
                    return Decimal("1") / Decimal(str(inverse.rate))
                return None

            def _sum_converted(rows, amount_attr: str, currency_attr: str = "currency"):
                total = Decimal("0")
                missing: set[str] = set()
                by_currency: dict[str, float] = {}
                converted = True
                for row in rows:
                    amount = Decimal(str(getattr(row, amount_attr) or 0))
                    currency = (getattr(row, currency_attr, None) or base_currency).upper()
                    by_currency[currency] = by_currency.get(currency, 0.0) + float(amount)
                    rate = _rate_for(currency)
                    if rate is None:
                        missing.add(currency)
                        converted = False
                    else:
                        total += amount * rate
                return total, converted, sorted(missing), by_currency

            income_qs = Income.objects.filter(
                organization_id=org_id, is_deleted=False, status=Income.Status.APPROVED
            )
            expense_qs = Expense.objects.filter(
                organization_id=org_id, is_deleted=False, status=Expense.Status.APPROVED
            )
            if start:
                income_qs = income_qs.filter(received_on__gte=start)
                expense_qs = expense_qs.filter(paid_on__gte=start)
            if end:
                income_qs = income_qs.filter(received_on__lte=end)
                expense_qs = expense_qs.filter(paid_on__lte=end)

            income_rows = list(income_qs.only("amount", "currency"))
            expense_rows = list(expense_qs.only("amount", "currency"))
            income_total, income_converted, income_missing, income_by_currency = _sum_converted(
                income_rows, "amount"
            )
            expense_total, expense_converted, expense_missing, expense_by_currency = _sum_converted(
                expense_rows, "amount"
            )

            open_invoices = list(
                Invoice.objects.filter(
                    organization_id=org_id,
                    is_deleted=False,
                    status__in=[
                        Invoice.Status.SENT,
                        Invoice.Status.PARTIAL,
                        Invoice.Status.OVERDUE,
                    ],
                ).only("total", "amount_paid", "currency", "due_date", "status")
            )
            today = timezone.now().date()
            overdue = [i for i in open_invoices if i.due_date and i.due_date < today]
            recv_total, recv_converted, recv_missing, recv_by_currency = _sum_converted(
                open_invoices, "balance_due"
            )
            overdue_total, overdue_converted, overdue_missing, overdue_by_currency = _sum_converted(
                overdue, "balance_due"
            )

            missing = sorted(set(income_missing + expense_missing + recv_missing + overdue_missing))
            fx_note = (
                f"Converted to {base_currency} using manual org exchange rates effective on/before {as_of}."
                if not missing
                else f"Missing manual FX rate(s) for {', '.join(missing)} -> {base_currency}; mixed-currency totals are not fully converted."
            )
            metrics["finance"] = {
                "available": True,
                "base_currency": base_currency,
                "income": float(income_total) if income_converted else None,
                "expenses": float(expense_total) if expense_converted else None,
                "net": float(income_total - expense_total)
                if (income_converted and expense_converted)
                else None,
                "receivables": float(recv_total) if recv_converted else None,
                "overdue_invoices": len(overdue),
                "overdue_amount": float(overdue_total) if overdue_converted else None,
                "by_currency": {
                    "income": income_by_currency,
                    "expenses": expense_by_currency,
                    "receivables": recv_by_currency,
                    "overdue": overdue_by_currency,
                },
                "fx": {
                    "converted": not missing,
                    "assumption": "manual_rates_only",
                    "missing_currencies": missing,
                    "note": fx_note,
                },
            }
        except Exception as exc:
            logger.warning("report_finance_metrics_failed: %s", exc)
            metrics["finance"] = {"available": False}

        # HR (AI HR Officer): headcount by status and pending leave.
        try:
            from apps.hr.infrastructure.models import Employee, LeaveRequest

            employees = Employee.objects.filter(organization_id=org_id)
            metrics["hr"] = {
                "available": True,
                "employees": employees.count(),
                "active": employees.filter(status=Employee.Status.ACTIVE).count(),
                "on_leave": employees.filter(status=Employee.Status.ON_LEAVE).count(),
                "pending_leave_requests": LeaveRequest.objects.filter(
                    organization_id=org_id, status=LeaveRequest.Status.PENDING
                ).count(),
            }
        except Exception:
            metrics["hr"] = {"available": False}

        # Projects (AI Operations Manager): portfolio and task health.
        try:
            from apps.projects.infrastructure.models import Project, ProjectTask

            tasks = ProjectTask.objects.filter(organization_id=org_id)
            today = timezone.now().date()
            metrics["projects"] = {
                "available": True,
                "projects": Project.objects.filter(organization_id=org_id).count(),
                "active_projects": Project.objects.filter(
                    organization_id=org_id, status=Project.Status.ACTIVE
                ).count(),
                "tasks": tasks.count(),
                "open_tasks": tasks.exclude(status=ProjectTask.Status.DONE).count(),
                "overdue_tasks": tasks.filter(due_date__lt=today)
                .exclude(status=ProjectTask.Status.DONE)
                .count(),
                "blocked_tasks": tasks.filter(status=ProjectTask.Status.BLOCKED).count(),
            }
        except Exception:
            metrics["projects"] = {"available": False}

        return metrics

    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        if self._memberships.get(user_id, organization_id) is None:
            raise NotOrganizationMemberError()

    def _get_report(self, report_id: UUID) -> Report:
        try:
            return Report.objects.get(pk=report_id)
        except Report.DoesNotExist as exc:
            raise ReportNotFoundError() from exc

    def publish_report(self, actor_id: UUID, report_id: UUID, *, approve: bool = True) -> ReportDTO:
        report = self._get_report(report_id)
        self._require_manager(actor_id, report.organization_id)
        if report.status != Report.Status.READY:
            from apps.core.domain.exceptions import ValidationError

            raise ValidationError("Only a ready report can be approved/published.")
        if approve:
            report.approval_status = Report.ApprovalStatus.APPROVED
            report.approved_by_id = actor_id
            report.approved_at = timezone.now()
            report.published_at = timezone.now()
        else:
            report.approval_status = Report.ApprovalStatus.REJECTED
            report.approved_by_id = actor_id
            report.approved_at = timezone.now()
            report.published_at = None
        report.save(
            update_fields=[
                "approval_status",
                "approved_by_id",
                "approved_at",
                "published_at",
                "updated_at",
            ]
        )
        return self._report_dto(report)

    def _require_manager(self, user_id: UUID, organization_id: UUID) -> None:
        membership = self._memberships.get(user_id, organization_id)
        if membership is None:
            raise NotOrganizationMemberError()
        if membership.role not in {"owner", "admin", "approver"}:
            from apps.core.domain.exceptions import PermissionDeniedError

            raise PermissionDeniedError(
                "Report publication requires an owner, admin, or approver role."
            )

    @staticmethod
    def _report_dto(r: Report) -> ReportDTO:
        return ReportDTO(
            id=r.id,
            organization_id=r.organization_id,
            type=r.type,
            title=r.title,
            period_start=r.period_start,
            period_end=r.period_end,
            status=r.status,
            content=r.content or {},
            created_by_id=r.created_by_id,
            created_at=r.created_at,
            updated_at=r.updated_at,
            approval_status=r.approval_status,
            approved_by_id=r.approved_by_id,
            approved_at=r.approved_at,
            published_at=r.published_at,
        )
