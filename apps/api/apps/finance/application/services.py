"""Finance application service — real double-entry accounting operations."""

from __future__ import annotations

import csv
import io
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.finance.application.catalog import (
    DEFAULT_ACCOUNTS,
    EXPENSE_CATEGORY_ACCOUNTS,
    INCOME_CATEGORY_ACCOUNTS,
    ZERO,
)
from apps.finance.domain.exceptions import (
    FinanceNotFoundError,
    ImmutableEntryError,
    InsufficientPermissionError,
    MakerCheckerError,
    PeriodClosedError,
    UnbalancedEntryError,
)
from apps.finance.infrastructure.models import (
    Account,
    ApprovalRequest,
    BankAccount,
    BankTransaction,
    Bill,
    BillPayment,
    Budget,
    BudgetLine,
    Expense,
    FinanceAuditLog,
    FinancialPeriod,
    Income,
    Invoice,
    InvoiceItem,
    JournalEntry,
    JournalLine,
    Payment,
    PettyCashAccount,
    PettyCashVoucher,
    Reconciliation,
    TaxRate,
    Vendor,
)
from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository

# Finance roles: writers can record transactions (maker-checker still gates
# sensitive entries), approvers can decide approval requests, and every member
# role (including viewer) can read finance records.
_FINANCE_WRITER_ROLES = frozenset({"owner", "admin", "member", "accountant"})
_FINANCE_APPROVER_ROLES = frozenset({"owner", "admin", "approver"})
DEFAULT_ADMIN_AUTO_APPROVE_LIMIT = Decimal("1000.00")


def _money(value: Any) -> Decimal:
    try:
        return Decimal(str(value or 0)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Invalid monetary amount.") from exc


def _parse_date(value: Any, default: date | None = None) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str) and value.strip():
        try:
            return date.fromisoformat(value.strip()[:10])
        except ValueError as exc:
            raise ValueError(f"Invalid date: {value}") from exc
    if default is not None:
        return default
    return timezone.localdate()


class FinanceService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    # ── Access control ─────────────────────────────────────────

    def _membership(self, user_id: UUID, organization_id: UUID):
        membership = self._memberships.get(user_id, organization_id)
        if membership is None:
            raise NotOrganizationMemberError()
        return membership

    def _require_member(self, user_id: UUID, organization_id: UUID) -> str:
        return self._membership(user_id, organization_id).role

    def _require_admin(self, user_id: UUID, organization_id: UUID) -> str:
        role = self._require_member(user_id, organization_id)
        if role not in {"owner", "admin"}:
            raise InsufficientPermissionError()
        return role

    def _require_editor(self, user_id: UUID, organization_id: UUID) -> str:
        """Roles allowed to record/update finance data (not viewers/approvers)."""
        role = self._require_member(user_id, organization_id)
        if role not in _FINANCE_WRITER_ROLES:
            raise InsufficientPermissionError()
        return role

    def _require_approver(self, user_id: UUID, organization_id: UUID) -> str:
        """Only owner/admin/approver can decide maker-checker requests."""
        role = self._require_member(user_id, organization_id)
        if role not in _FINANCE_APPROVER_ROLES:
            raise InsufficientPermissionError()
        return role

    def _is_admin(self, user_id: UUID, organization_id: UUID) -> bool:
        try:
            return self._require_member(user_id, organization_id) in {"owner", "admin"}
        except NotOrganizationMemberError:
            return False

    @staticmethod
    def _finance_settings(organization_id: UUID) -> dict:
        from apps.organizations.infrastructure.models import Organization

        org = Organization.objects.filter(pk=organization_id).first()
        context = (org.business_context if org else {}) or {}
        return dict(context.get("finance") or {})

    def _maker_checker(self, organization_id: UUID) -> bool:
        # Maker-checker is enabled by default; an organisation can turn it off
        # explicitly in finance settings.
        return bool(self._finance_settings(organization_id).get("maker_checker", True))

    def _admin_auto_approve_limit(self, organization_id: UUID) -> Decimal:
        raw = self._finance_settings(organization_id).get("admin_auto_approve_limit")
        if raw is None or raw == "":
            return DEFAULT_ADMIN_AUTO_APPROVE_LIMIT
        try:
            return max(Decimal(str(raw)), Decimal("0"))
        except (InvalidOperation, TypeError, ValueError):
            return Decimal("0")

    def _audit(
        self,
        *,
        organization_id: UUID,
        actor_id: UUID | None,
        action: str,
        entity_type: str,
        entity_id: UUID | None = None,
        before: dict | None = None,
        after: dict | None = None,
    ) -> None:
        FinanceAuditLog.objects.create(
            organization_id=organization_id,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before=before or {},
            after=after or {},
        )

    # ── Finance settings ───────────────────────────────────────

    def get_finance_settings(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        settings = self._finance_settings(organization_id)
        return {
            "maker_checker": bool(settings.get("maker_checker", True)),
            "admin_auto_approve_limit": str(self._admin_auto_approve_limit(organization_id)),
            "default_maker_checker": True,
            "default_admin_auto_approve_limit": str(DEFAULT_ADMIN_AUTO_APPROVE_LIMIT),
        }

    def update_finance_settings(self, actor_id: UUID, organization_id: UUID, data: dict) -> dict:
        from apps.organizations.infrastructure.models import Organization

        self._require_admin(actor_id, organization_id)
        org = Organization.objects.filter(pk=organization_id).first()
        if org is None:
            raise FinanceNotFoundError("Organization not found.")
        before = self.get_finance_settings(actor_id, organization_id)
        context = dict(org.business_context or {})
        finance = dict(context.get("finance") or {})
        if "maker_checker" in data:
            finance["maker_checker"] = bool(data["maker_checker"])
        if "admin_auto_approve_limit" in data:
            raw = data["admin_auto_approve_limit"]
            if raw is None:
                finance.pop("admin_auto_approve_limit", None)
            else:
                try:
                    limit = Decimal(str(raw))
                except (InvalidOperation, TypeError, ValueError) as exc:
                    raise ValueError("Auto-approval limit must be a valid amount.") from exc
                if limit < 0:
                    raise ValueError("Auto-approval limit cannot be negative.")
                finance["admin_auto_approve_limit"] = str(limit.quantize(Decimal("0.01")))
        context["finance"] = finance
        org.business_context = context
        org.save(update_fields=["business_context", "updated_at"])
        after = self.get_finance_settings(actor_id, organization_id)
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="finance.settings_updated",
            entity_type="organization",
            entity_id=organization_id,
            before=before,
            after=after,
        )
        return after

    # ── Chart of accounts ──────────────────────────────────────

    def ensure_accounts(self, organization_id: UUID) -> None:
        if Account.objects.filter(organization_id=organization_id).exists():
            return
        Account.objects.bulk_create(
            [
                Account(
                    organization_id=organization_id,
                    code=item["code"],
                    name=item["name"],
                    type=item["type"],
                    subtype=item.get("subtype", ""),
                    is_cash=item.get("is_cash", False),
                    currency="",
                )
                for item in DEFAULT_ACCOUNTS
            ],
            ignore_conflicts=True,
        )

    def list_accounts(self, actor_id: UUID, organization_id: UUID) -> list[Account]:
        self._require_member(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        return list(Account.objects.filter(organization_id=organization_id))

    def create_account(self, actor_id: UUID, organization_id: UUID, data: dict) -> Account:
        self._require_editor(actor_id, organization_id)
        account = Account.objects.create(
            organization_id=organization_id,
            code=str(data["code"]).strip(),
            name=data["name"].strip(),
            type=data["type"],
            subtype=data.get("subtype", ""),
            description=data.get("description", ""),
            is_cash=bool(data.get("is_cash", False)),
            is_active=bool(data.get("is_active", True)),
            currency=data.get("currency", ""),
        )
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="account.created",
            entity_type="account",
            entity_id=account.id,
            after={"code": account.code, "name": account.name},
        )
        return account

    def update_account(
        self, actor_id: UUID, organization_id: UUID, account_id: UUID, data: dict
    ) -> Account:
        self._require_editor(actor_id, organization_id)
        account = self._get_account(organization_id, account_id)
        for key in ("name", "subtype", "description", "is_cash", "is_active", "currency"):
            if key in data:
                setattr(account, key, data[key])
        account.save()
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="account.updated",
            entity_type="account",
            entity_id=account.id,
            after={"code": account.code, "name": account.name},
        )
        return account

    def _get_account(self, organization_id: UUID, account_id: UUID) -> Account:
        account = Account.objects.filter(pk=account_id, organization_id=organization_id).first()
        if account is None:
            raise FinanceNotFoundError("Account not found.")
        return account

    def _account_by_code(self, organization_id: UUID, code: str) -> Account:
        self.ensure_accounts(organization_id)
        account = Account.objects.filter(organization_id=organization_id, code=code).first()
        if account is None:
            raise FinanceNotFoundError(f"Account {code} is not configured.")
        return account

    def _resolve_cash_account(
        self,
        organization_id: UUID,
        *,
        account_id: UUID | None,
        method: str = "bank_transfer",
    ) -> Account:
        """Return the cash/bank account that actually holds the money."""
        if account_id:
            account = self._get_account(organization_id, account_id)
            if not account.is_cash:
                raise FinanceNotFoundError("Select a cash or bank account for this transaction.")
            return account
        code = "1000" if (method or "").lower() == "cash" else "1010"
        return self._account_by_code(organization_id, code)

    def _resolve_account(
        self,
        organization_id: UUID,
        *,
        account_id: UUID | None,
        category: str,
        mapping: dict[str, str],
        fallback: str,
        require_cash: bool = False,
    ) -> Account:
        if account_id:
            account = self._get_account(organization_id, account_id)
            if require_cash and not account.is_cash:
                raise FinanceNotFoundError("Select a cash or bank account for this transaction.")
            return account
        return self._account_by_code(organization_id, mapping.get(category, fallback))

    # ── Numbering / periods / journals ─────────────────────────

    def _next_number(self, model, organization_id: UUID, field: str, prefix: str) -> str:
        year = timezone.localdate().year
        base = f"{prefix}-{year}-"
        existing = set(
            model.objects.filter(
                organization_id=organization_id, **{f"{field}__startswith": base}
            ).values_list(field, flat=True)
        )
        seq = len(existing) + 1
        while f"{base}{seq:05d}" in existing:
            seq += 1
        return f"{base}{seq:05d}"

    def _period_for(self, organization_id: UUID, entry_date: date) -> FinancialPeriod | None:
        return (
            FinancialPeriod.objects.filter(
                organization_id=organization_id,
                start_date__lte=entry_date,
                end_date__gte=entry_date,
            )
            .order_by("-start_date")
            .first()
        )

    def _assert_period_open(
        self, organization_id: UUID, entry_date: date
    ) -> FinancialPeriod | None:
        period = self._period_for(organization_id, entry_date)
        if period and period.status == FinancialPeriod.Status.CLOSED:
            raise PeriodClosedError()
        return period

    @transaction.atomic
    def _post_entry(
        self,
        *,
        organization_id: UUID,
        actor_id: UUID | None,
        entry_date: date,
        lines: list[dict],
        memo: str = "",
        reference: str = "",
        source_type: str = "",
        source_id: UUID | None = None,
        reversal_of: JournalEntry | None = None,
    ) -> JournalEntry:
        cleaned = []
        total_debit = ZERO
        total_credit = ZERO
        for line in lines:
            debit = _money(line.get("debit"))
            credit = _money(line.get("credit"))
            if debit and credit:
                raise UnbalancedEntryError("A journal line cannot have both debit and credit.")
            if not debit and not credit:
                continue
            account = line["account"]
            if isinstance(account, UUID):
                account = self._get_account(organization_id, account)
            cleaned.append(
                {
                    "account": account,
                    "debit": debit,
                    "credit": credit,
                    "description": line.get("description", ""),
                    "department": line.get("department", ""),
                    "project": line.get("project", ""),
                }
            )
            total_debit += debit
            total_credit += credit
        if not cleaned:
            raise UnbalancedEntryError("A journal entry needs at least two lines.")
        if total_debit != total_credit:
            raise UnbalancedEntryError(
                f"Debits ({total_debit}) must equal credits ({total_credit})."
            )

        period = self._assert_period_open(organization_id, entry_date)
        entry_no = self._next_number(JournalEntry, organization_id, "entry_no", "JE")
        entry = JournalEntry.objects.create(
            organization_id=organization_id,
            period=period,
            entry_no=entry_no,
            date=entry_date,
            memo=memo,
            reference=reference,
            status=JournalEntry.Status.POSTED,
            source_type=source_type,
            source_id=source_id,
            reversal_of=reversal_of,
            created_by_id=actor_id,
            posted_by_id=actor_id,
            posted_at=timezone.now(),
        )
        JournalLine.objects.bulk_create(
            [JournalLine(entry=entry, **line) for line in cleaned]  # type: ignore[arg-type]
        )
        return entry

    def list_journal_entries(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[JournalEntry]:
        self._require_member(actor_id, organization_id)
        qs = JournalEntry.objects.filter(organization_id=organization_id).prefetch_related(
            "lines__account"
        )
        filters = filters or {}
        if filters.get("start"):
            qs = qs.filter(date__gte=_parse_date(filters["start"]))
        if filters.get("end"):
            qs = qs.filter(date__lte=_parse_date(filters["end"]))
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        return list(qs[:500])

    def get_journal_entry(
        self, actor_id: UUID, organization_id: UUID, entry_id: UUID
    ) -> JournalEntry:
        self._require_member(actor_id, organization_id)
        entry = (
            JournalEntry.objects.filter(pk=entry_id, organization_id=organization_id)
            .prefetch_related("lines__account")
            .first()
        )
        if entry is None:
            raise FinanceNotFoundError("Journal entry not found.")
        return entry

    def create_journal_entry(
        self, actor_id: UUID, organization_id: UUID, data: dict, *, post: bool = True
    ) -> JournalEntry:
        self._require_editor(actor_id, organization_id)
        entry_date = _parse_date(data.get("date"))
        lines = []
        for line in data.get("lines") or []:
            account = self._get_account(organization_id, UUID(str(line["account_id"])))
            lines.append(
                {
                    "account": account,
                    "debit": _money(line.get("debit")),
                    "credit": _money(line.get("credit")),
                    "description": line.get("description", ""),
                    "department": line.get("department", ""),
                    "project": line.get("project", ""),
                }
            )
        entry = self._post_entry(
            organization_id=organization_id,
            actor_id=actor_id,
            entry_date=entry_date,
            lines=lines,
            memo=data.get("memo", ""),
            reference=data.get("reference", ""),
            source_type="manual",
        )
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="journal.posted",
            entity_type="journal_entry",
            entity_id=entry.id,
            after={"entry_no": entry.entry_no, "date": str(entry.date)},
        )
        return entry

    def reverse_journal_entry(
        self, actor_id: UUID, organization_id: UUID, entry_id: UUID, data: dict
    ) -> JournalEntry:
        self._require_editor(actor_id, organization_id)
        original = self.get_journal_entry(actor_id, organization_id, entry_id)
        if original.status != JournalEntry.Status.POSTED:
            raise ImmutableEntryError("Only posted entries can be reversed.")
        entry_date = _parse_date(data.get("date"), default=timezone.localdate())
        lines = [
            {
                "account": line.account,
                "debit": line.credit,
                "credit": line.debit,
                "description": f"Reversal: {line.description}".strip(),
                "department": line.department,
                "project": line.project,
            }
            for line in original.lines.all()
        ]
        reversal = self._post_entry(
            organization_id=organization_id,
            actor_id=actor_id,
            entry_date=entry_date,
            lines=lines,
            memo=f"Reversal of {original.entry_no}",
            reference=original.entry_no,
            source_type="reversal",
            reversal_of=original,
        )
        original.status = JournalEntry.Status.REVERSED
        original.save(update_fields=["status", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="journal.reversed",
            entity_type="journal_entry",
            entity_id=original.id,
            after={"reversal_entry_id": str(reversal.id)},
        )
        return reversal

    # ── Financial periods ──────────────────────────────────────

    def list_periods(self, actor_id: UUID, organization_id: UUID) -> list[FinancialPeriod]:
        self._require_member(actor_id, organization_id)
        return list(FinancialPeriod.objects.filter(organization_id=organization_id))

    def create_period(self, actor_id: UUID, organization_id: UUID, data: dict) -> FinancialPeriod:
        self._require_editor(actor_id, organization_id)
        return FinancialPeriod.objects.create(
            organization_id=organization_id,
            name=data["name"],
            start_date=_parse_date(data["start_date"]),
            end_date=_parse_date(data["end_date"]),
        )

    def close_period(
        self, actor_id: UUID, organization_id: UUID, period_id: UUID
    ) -> FinancialPeriod:
        self._require_editor(actor_id, organization_id)
        period = FinancialPeriod.objects.filter(
            pk=period_id, organization_id=organization_id
        ).first()
        if period is None:
            raise FinanceNotFoundError("Financial period not found.")
        period.status = FinancialPeriod.Status.CLOSED
        period.closed_at = timezone.now()
        period.closed_by_id = actor_id
        period.save()
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="period.closed",
            entity_type="financial_period",
            entity_id=period.id,
        )
        return period

    # ── Approval helpers ───────────────────────────────────────

    def _approval_needed(self, actor_id: UUID, organization_id: UUID, amount: Decimal) -> bool:
        role = self._require_member(actor_id, organization_id)
        if not self._maker_checker(organization_id):
            return False
        if role in {"owner", "admin"}:
            # Auto-approval is only allowed up to the configured limit
            # (default $1,000); larger entries need a second approver.
            return amount > self._admin_auto_approve_limit(organization_id)
        # Accountants, members, approvers and viewers never auto-approve
        # financial records they created.
        return True

    def _request_approval(
        self,
        *,
        organization_id: UUID,
        actor_id: UUID,
        entity_type: str,
        entity_id: UUID,
        action: str,
        title: str,
        amount: Decimal,
        currency: str,
        description: str = "",
    ) -> ApprovalRequest:
        return ApprovalRequest.objects.create(
            organization_id=organization_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            title=title,
            description=description,
            amount=amount,
            currency=currency,
            requested_by_id=actor_id,
        )

    # ── Income ─────────────────────────────────────────────────

    def list_income(self, actor_id: UUID, organization_id: UUID, filters: dict | None = None):
        self._require_member(actor_id, organization_id)
        qs = Income.objects.filter(organization_id=organization_id, is_deleted=False)
        filters = filters or {}
        if filters.get("start"):
            qs = qs.filter(received_on__gte=_parse_date(filters["start"]))
        if filters.get("end"):
            qs = qs.filter(received_on__lte=_parse_date(filters["end"]))
        if filters.get("category"):
            qs = qs.filter(category=filters["category"])
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        return list(qs)

    @transaction.atomic
    def create_income(self, actor_id: UUID, organization_id: UUID, data: dict) -> Income:
        self._require_editor(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        category = data.get("category") or "other_income"
        amount = _money(data.get("amount"))
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        account = self._resolve_cash_account(
            organization_id,
            account_id=data.get("account_id"),
            method=data.get("payment_method") or "bank_transfer",
        )
        reference = data.get("reference") or self._next_number(
            Income, organization_id, "reference", "INC"
        )
        requires_approval = self._approval_needed(actor_id, organization_id, amount)
        income = Income.objects.create(
            organization_id=organization_id,
            reference=reference,
            category=category,
            contact_id=data.get("contact_id"),
            payer_name=data.get("payer_name", ""),
            description=data.get("description", ""),
            amount=amount,
            currency=data.get("currency") or "USD",
            payment_method=data.get("payment_method") or "bank_transfer",
            received_on=_parse_date(data.get("received_on")),
            account=account,
            invoice_id=data.get("invoice_id"),
            status=Income.Status.PENDING,
            notes=data.get("notes", ""),
            is_recurring=bool(data.get("is_recurring", False)),
            recurrence=data.get("recurrence", ""),
            next_due_date=(
                _parse_date(data["next_due_date"]) if data.get("next_due_date") else None
            ),
            created_by_id=actor_id,
        )
        if requires_approval:
            self._request_approval(
                organization_id=organization_id,
                actor_id=actor_id,
                entity_type="income",
                entity_id=income.id,
                action="approve_income",
                title=f"Income {income.reference}",
                amount=amount,
                currency=income.currency,
                description=income.description,
            )
        else:
            self._approve_income_record(income, actor_id)
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="income.created",
            entity_type="income",
            entity_id=income.id,
            after={"reference": income.reference, "amount": str(income.amount)},
        )
        return income

    def _approve_income_record(self, income: Income, actor_id: UUID | None) -> Income:
        if income.journal_entry_id:
            if income.status != Income.Status.APPROVED:
                income.status = Income.Status.APPROVED
                income.save(update_fields=["status", "updated_at"])
            return income
        revenue = self._account_by_code(
            income.organization_id, INCOME_CATEGORY_ACCOUNTS.get(income.category, "4300")
        )
        entry = self._post_entry(
            organization_id=income.organization_id,
            actor_id=actor_id,
            entry_date=income.received_on,
            lines=[
                {
                    "account": income.account
                    or self._account_by_code(income.organization_id, "1010"),
                    "debit": income.amount,
                    "credit": ZERO,
                    "description": f"Income {income.reference}",
                },
                {
                    "account": revenue,
                    "debit": ZERO,
                    "credit": income.amount,
                    "description": income.category,
                },
            ],
            memo=f"Income received — {income.category}",
            reference=income.reference,
            source_type="income",
            source_id=income.id,
        )
        income.journal_entry = entry
        income.status = Income.Status.APPROVED
        income.approved_by_id = actor_id
        income.approved_at = timezone.now()
        income.save()
        return income

    def update_income(
        self, actor_id: UUID, organization_id: UUID, income_id: UUID, data: dict
    ) -> Income:
        self._require_editor(actor_id, organization_id)
        income = Income.objects.filter(
            pk=income_id, organization_id=organization_id, is_deleted=False
        ).first()
        if income is None:
            raise FinanceNotFoundError("Income record not found.")
        if income.status == Income.Status.APPROVED and income.journal_entry_id:
            raise ImmutableEntryError(
                "Approved income is posted. Reverse the journal entry to correct it."
            )
        for key in (
            "category",
            "payer_name",
            "description",
            "currency",
            "payment_method",
            "notes",
            "recurrence",
        ):
            if key in data:
                setattr(income, key, data[key])
        if "amount" in data:
            income.amount = _money(data["amount"])
        if "received_on" in data:
            income.received_on = _parse_date(data["received_on"])
        if "contact_id" in data:
            income.contact_id = data["contact_id"]
        income.save()
        return income

    def delete_income(self, actor_id: UUID, organization_id: UUID, income_id: UUID) -> None:
        self._require_editor(actor_id, organization_id)
        income = Income.objects.filter(
            pk=income_id, organization_id=organization_id, is_deleted=False
        ).first()
        if income is None:
            raise FinanceNotFoundError("Income record not found.")
        if income.status == Income.Status.APPROVED:
            raise ImmutableEntryError("Posted income cannot be deleted. Reverse it instead.")
        income.is_deleted = True
        income.save(update_fields=["is_deleted", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="income.deleted",
            entity_type="income",
            entity_id=income.id,
        )

    # ── Expenses ───────────────────────────────────────────────

    def list_expenses(self, actor_id: UUID, organization_id: UUID, filters: dict | None = None):
        self._require_member(actor_id, organization_id)
        qs = Expense.objects.filter(organization_id=organization_id, is_deleted=False)
        filters = filters or {}
        if filters.get("start"):
            qs = qs.filter(paid_on__gte=_parse_date(filters["start"]))
        if filters.get("end"):
            qs = qs.filter(paid_on__lte=_parse_date(filters["end"]))
        if filters.get("category"):
            qs = qs.filter(category=filters["category"])
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        return list(qs)

    @transaction.atomic
    def create_expense(
        self,
        actor_id: UUID,
        organization_id: UUID,
        data: dict,
        *,
        require_approval_override: bool | None = None,
    ) -> Expense:
        self._require_editor(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        category = data.get("category") or "operational"
        amount = _money(data.get("amount"))
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        account = self._resolve_cash_account(
            organization_id,
            account_id=data.get("account_id"),
            method=data.get("payment_method") or "bank_transfer",
        )
        reference = data.get("reference") or self._next_number(
            Expense, organization_id, "reference", "EXP"
        )
        requires_approval = (
            self._approval_needed(actor_id, organization_id, amount)
            if require_approval_override is None
            else require_approval_override
        )
        expense = Expense.objects.create(
            organization_id=organization_id,
            reference=reference,
            category=category,
            description=data.get("description", ""),
            amount=amount,
            currency=data.get("currency") or "USD",
            payment_method=data.get("payment_method") or "bank_transfer",
            paid_on=_parse_date(data.get("paid_on")),
            account=account,
            vendor_id=data.get("vendor_id"),
            recipient=data.get("recipient", ""),
            status=Expense.Status.PENDING,
            notes=data.get("notes", ""),
            is_recurring=bool(data.get("is_recurring", False)),
            recurrence=data.get("recurrence", ""),
            next_due_date=(
                _parse_date(data["next_due_date"]) if data.get("next_due_date") else None
            ),
            reimbursable=bool(data.get("reimbursable", False)),
            created_by_id=actor_id,
        )
        if requires_approval:
            self._request_approval(
                organization_id=organization_id,
                actor_id=actor_id,
                entity_type="expense",
                entity_id=expense.id,
                action="approve_expense",
                title=f"Expense {expense.reference}",
                amount=amount,
                currency=expense.currency,
                description=expense.description,
            )
        else:
            self._approve_expense_record(expense, actor_id)
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="expense.created",
            entity_type="expense",
            entity_id=expense.id,
            after={"reference": expense.reference, "amount": str(expense.amount)},
        )
        return expense

    def _approve_expense_record(self, expense: Expense, actor_id: UUID | None) -> Expense:
        if expense.journal_entry_id:
            if expense.status != Expense.Status.APPROVED:
                expense.status = Expense.Status.APPROVED
                expense.save(update_fields=["status", "updated_at"])
            return expense
        expense_account = self._account_by_code(
            expense.organization_id, EXPENSE_CATEGORY_ACCOUNTS.get(expense.category, "5150")
        )
        entry = self._post_entry(
            organization_id=expense.organization_id,
            actor_id=actor_id,
            entry_date=expense.paid_on,
            lines=[
                {
                    "account": expense_account,
                    "debit": expense.amount,
                    "credit": ZERO,
                    "description": expense.category,
                },
                {
                    "account": expense.account
                    or self._account_by_code(expense.organization_id, "1010"),
                    "debit": ZERO,
                    "credit": expense.amount,
                    "description": f"Expense {expense.reference}",
                },
            ],
            memo=f"Expense paid — {expense.category}",
            reference=expense.reference,
            source_type="expense",
            source_id=expense.id,
        )
        expense.journal_entry = entry
        expense.status = Expense.Status.APPROVED
        expense.approved_by_id = actor_id
        expense.approved_at = timezone.now()
        expense.save()
        return expense

    def update_expense(
        self, actor_id: UUID, organization_id: UUID, expense_id: UUID, data: dict
    ) -> Expense:
        self._require_editor(actor_id, organization_id)
        expense = Expense.objects.filter(
            pk=expense_id, organization_id=organization_id, is_deleted=False
        ).first()
        if expense is None:
            raise FinanceNotFoundError("Expense record not found.")
        if expense.status == Expense.Status.APPROVED and expense.journal_entry_id:
            raise ImmutableEntryError(
                "Approved expenses are posted. Reverse the journal entry to correct them."
            )
        for key in (
            "category",
            "description",
            "currency",
            "payment_method",
            "recipient",
            "notes",
            "recurrence",
            "reimbursable",
        ):
            if key in data:
                setattr(expense, key, data[key])
        if "amount" in data:
            expense.amount = _money(data["amount"])
        if "paid_on" in data:
            expense.paid_on = _parse_date(data["paid_on"])
        if "account_id" in data:
            expense.account_id = data["account_id"]
        if "vendor_id" in data:
            expense.vendor_id = data["vendor_id"]
        expense.save()
        return expense

    def delete_expense(self, actor_id: UUID, organization_id: UUID, expense_id: UUID) -> None:
        self._require_editor(actor_id, organization_id)
        expense = Expense.objects.filter(
            pk=expense_id, organization_id=organization_id, is_deleted=False
        ).first()
        if expense is None:
            raise FinanceNotFoundError("Expense record not found.")
        if expense.status == Expense.Status.APPROVED:
            raise ImmutableEntryError("Posted expenses cannot be deleted. Reverse them instead.")
        expense.is_deleted = True
        expense.save(update_fields=["is_deleted", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="expense.deleted",
            entity_type="expense",
            entity_id=expense.id,
        )

    # ── Budgets ────────────────────────────────────────────────

    def list_budgets(self, actor_id: UUID, organization_id: UUID) -> list[Budget]:
        self._require_member(actor_id, organization_id)
        return list(
            Budget.objects.filter(organization_id=organization_id).prefetch_related("lines")
        )

    @transaction.atomic
    def create_budget(
        self,
        actor_id: UUID,
        organization_id: UUID,
        data: dict,
        *,
        require_approval_override: bool | None = None,
    ) -> Budget:
        self._require_editor(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        start = _parse_date(data["start_date"])
        end = _parse_date(data["end_date"])
        if end < start:
            raise ValueError("Budget end date must be on or after the start date.")
        requires_approval = (
            self._approval_needed(actor_id, organization_id, _money(data.get("total_amount", 0)))
            if require_approval_override is None
            else require_approval_override
        )
        budget = Budget.objects.create(
            organization_id=organization_id,
            name=data["name"],
            fiscal_year=int(data.get("fiscal_year") or start.year),
            start_date=start,
            end_date=end,
            scope=data.get("scope", Budget.Scope.ORGANIZATION),
            department=data.get("department", ""),
            project=data.get("project", ""),
            currency=data.get("currency") or "USD",
            status=Budget.Status.DRAFT,
            notes=data.get("notes", ""),
            created_by_id=actor_id,
        )
        lines = data.get("lines") or []
        for line_data in lines:
            account = None
            if line_data.get("account_id"):
                account = self._get_account(organization_id, UUID(str(line_data["account_id"])))
            BudgetLine.objects.create(
                budget=budget,
                account=account,
                category=line_data.get("category", ""),
                label=line_data.get("label") or (account.name if account else "Budget line"),
                planned_amount=_money(line_data.get("planned_amount")),
                notes=line_data.get("notes", ""),
            )
        if not lines and data.get("total_amount"):
            BudgetLine.objects.create(
                budget=budget,
                label=data.get("name", "Budget"),
                planned_amount=_money(data.get("total_amount")),
            )
        if requires_approval:
            budget.status = Budget.Status.PENDING
            budget.save(update_fields=["status", "updated_at"])
            self._request_approval(
                organization_id=organization_id,
                actor_id=actor_id,
                entity_type="budget",
                entity_id=budget.id,
                action="approve_budget",
                title=f"Budget {budget.name}",
                amount=budget.total_planned,
                currency=budget.currency,
            )
        else:
            budget.approved_by_id = actor_id
            budget.approved_at = timezone.now()
            budget.status = Budget.Status.ACTIVE
            budget.save(update_fields=["approved_by", "approved_at", "status", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="budget.created",
            entity_type="budget",
            entity_id=budget.id,
            after={"name": budget.name, "total": str(budget.total_planned)},
        )
        return budget

    def update_budget(
        self, actor_id: UUID, organization_id: UUID, budget_id: UUID, data: dict
    ) -> Budget:
        self._require_editor(actor_id, organization_id)
        budget = Budget.objects.filter(pk=budget_id, organization_id=organization_id).first()
        if budget is None:
            raise FinanceNotFoundError("Budget not found.")
        if budget.status in {Budget.Status.ACTIVE, Budget.Status.CLOSED} and not self._is_admin(
            actor_id, organization_id
        ):
            raise InsufficientPermissionError("Only an administrator can change an active budget.")
        for key in ("name", "department", "project", "currency", "notes"):
            if key in data:
                setattr(budget, key, data[key])
        budget.save()
        if "lines" in data:
            budget.lines.all().delete()
            for line_data in data["lines"]:
                account = None
                if line_data.get("account_id"):
                    account = self._get_account(organization_id, UUID(str(line_data["account_id"])))
                BudgetLine.objects.create(
                    budget=budget,
                    account=account,
                    category=line_data.get("category", ""),
                    label=line_data.get("label") or (account.name if account else "Budget line"),
                    planned_amount=_money(line_data.get("planned_amount")),
                )
        return budget

    def budget_report(self, actor_id: UUID, organization_id: UUID, budget_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        budget = (
            Budget.objects.filter(pk=budget_id, organization_id=organization_id)
            .prefetch_related("lines")
            .first()
        )
        if budget is None:
            raise FinanceNotFoundError("Budget not found.")
        expenses = Expense.objects.filter(
            organization_id=organization_id,
            is_deleted=False,
            status=Expense.Status.APPROVED,
            paid_on__gte=budget.start_date,
            paid_on__lte=budget.end_date,
        )
        if budget.department:
            expenses = expenses.filter(description__icontains=budget.department)
        lines = []
        total_planned = ZERO
        total_actual = ZERO
        for line in budget.lines.all():
            if line.account_id:
                actual = JournalLine.objects.filter(
                    entry__organization_id=organization_id,
                    entry__status=JournalEntry.Status.POSTED,
                    account_id=line.account_id,
                    entry__date__gte=budget.start_date,
                    entry__date__lte=budget.end_date,
                ).aggregate(debit=Sum("debit"), credit=Sum("credit"))
                actual_amount = _money(actual.get("debit") or 0) - _money(actual.get("credit") or 0)
            else:
                qs = expenses
                if line.category:
                    qs = qs.filter(category=line.category)
                actual_amount = _money(qs.aggregate(total=Sum("amount")).get("total") or 0)
            planned = _money(line.planned_amount)
            total_planned += planned
            total_actual += actual_amount
            lines.append(
                {
                    "id": str(line.id),
                    "label": line.label,
                    "category": line.category,
                    "account_id": str(line.account_id) if line.account_id else None,
                    "planned": str(planned),
                    "actual": str(actual_amount),
                    "remaining": str(planned - actual_amount),
                    "utilization": round(
                        (float(actual_amount) / float(planned) * 100) if planned else 0.0, 2
                    ),
                }
            )
        return {
            "id": str(budget.id),
            "name": budget.name,
            "status": budget.status,
            "currency": budget.currency,
            "start_date": str(budget.start_date),
            "end_date": str(budget.end_date),
            "total_planned": str(total_planned),
            "total_actual": str(total_actual),
            "remaining": str(total_planned - total_actual),
            "utilization": round(
                (float(total_actual) / float(total_planned) * 100) if total_planned else 0.0, 2
            ),
            "lines": lines,
        }

    # ── Invoices / AR ──────────────────────────────────────────

    def list_invoices(self, actor_id: UUID, organization_id: UUID) -> list[Invoice]:
        self._require_member(actor_id, organization_id)
        return list(
            Invoice.objects.filter(
                organization_id=organization_id, is_deleted=False
            ).prefetch_related("items", "payments")
        )

    @transaction.atomic
    def create_invoice(self, actor_id: UUID, organization_id: UUID, data: dict) -> Invoice:
        self._require_editor(actor_id, organization_id)
        number = data.get("number") or self._next_number(Invoice, organization_id, "number", "INV")
        issue = _parse_date(data.get("issue_date"))
        due = _parse_date(data.get("due_date"), default=issue + timedelta(days=30))
        invoice = Invoice.objects.create(
            organization_id=organization_id,
            number=number,
            contact_id=data.get("contact_id"),
            client_name=data.get("client_name", ""),
            issue_date=issue,
            due_date=due,
            currency=data.get("currency") or "USD",
            status=Invoice.Status.DRAFT,
            notes=data.get("notes", ""),
            created_by_id=actor_id,
        )
        subtotal = ZERO
        tax_total = ZERO
        for item in data.get("items") or []:
            quantity = Decimal(str(item.get("quantity") or 1))
            unit_price = _money(item.get("unit_price"))
            tax_rate = Decimal(str(item.get("tax_rate") or 0))
            line_total = _money(quantity * unit_price)
            line_tax = _money(line_total * tax_rate / Decimal("100"))
            subtotal += line_total
            tax_total += line_tax
            InvoiceItem.objects.create(
                invoice=invoice,
                description=item.get("description", "Item"),
                quantity=quantity,
                unit_price=unit_price,
                tax_rate=tax_rate,
                line_total=line_total,
            )
        invoice.subtotal = subtotal
        invoice.tax_amount = tax_total
        invoice.total = subtotal + tax_total
        invoice.save(update_fields=["subtotal", "tax_amount", "total", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="invoice.created",
            entity_type="invoice",
            entity_id=invoice.id,
            after={"number": invoice.number, "total": str(invoice.total)},
        )
        return invoice

    def _get_invoice(self, organization_id: UUID, invoice_id: UUID) -> Invoice:
        invoice = (
            Invoice.objects.filter(pk=invoice_id, organization_id=organization_id, is_deleted=False)
            .prefetch_related("items", "payments")
            .first()
        )
        if invoice is None:
            raise FinanceNotFoundError("Invoice not found.")
        return invoice

    @transaction.atomic
    def send_invoice(self, actor_id: UUID, organization_id: UUID, invoice_id: UUID) -> Invoice:
        self._require_editor(actor_id, organization_id)
        invoice = self._get_invoice(organization_id, invoice_id)
        if invoice.status not in {Invoice.Status.DRAFT, Invoice.Status.SENT}:
            raise ValueError("Only draft or sent invoices can be issued.")
        if invoice.journal_entry_id is None:
            ar = self._account_by_code(organization_id, "1100")
            revenue = self._account_by_code(organization_id, "4100")
            tax_account = self._account_by_code(organization_id, "2200")
            lines = [
                {
                    "account": ar,
                    "debit": invoice.total,
                    "credit": ZERO,
                    "description": f"Invoice {invoice.number}",
                },
                {
                    "account": revenue,
                    "debit": ZERO,
                    "credit": invoice.subtotal,
                    "description": "Services rendered",
                },
            ]
            if invoice.tax_amount:
                lines.append(
                    {
                        "account": tax_account,
                        "debit": ZERO,
                        "credit": invoice.tax_amount,
                        "description": "Tax on invoice",
                    }
                )
            invoice.journal_entry = self._post_entry(
                organization_id=organization_id,
                actor_id=actor_id,
                entry_date=invoice.issue_date,
                lines=lines,
                memo=f"Client invoice {invoice.number}",
                reference=invoice.number,
                source_type="invoice",
                source_id=invoice.id,
            )
        invoice.status = Invoice.Status.SENT
        invoice.save(update_fields=["status", "journal_entry", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="invoice.sent",
            entity_type="invoice",
            entity_id=invoice.id,
        )
        return invoice

    @transaction.atomic
    def add_invoice_payment(
        self, actor_id: UUID, organization_id: UUID, invoice_id: UUID, data: dict
    ) -> Payment:
        self._require_editor(actor_id, organization_id)
        invoice = self._get_invoice(organization_id, invoice_id)
        if invoice.status == Invoice.Status.VOID:
            raise ValueError("Void invoices cannot receive payments.")
        amount = _money(data.get("amount"))
        if amount <= 0:
            raise ValueError("Payment amount must be greater than zero.")
        if amount > invoice.balance_due:
            raise ValueError("Payment exceeds the invoice balance.")
        account = self._resolve_cash_account(
            organization_id,
            account_id=data.get("account_id"),
            method=data.get("method") or Payment.Method.BANK_TRANSFER,
        )
        payment = Payment.objects.create(
            organization_id=organization_id,
            invoice=invoice,
            amount=amount,
            currency=invoice.currency,
            method=data.get("method") or Payment.Method.BANK_TRANSFER,
            reference=data.get("reference", ""),
            received_on=_parse_date(data.get("received_on")),
            account=account,
            created_by_id=actor_id,
            notes=data.get("notes", ""),
        )
        ar = self._account_by_code(organization_id, "1100")
        payment.journal_entry = self._post_entry(
            organization_id=organization_id,
            actor_id=actor_id,
            entry_date=payment.received_on,
            lines=[
                {
                    "account": account,
                    "debit": amount,
                    "credit": ZERO,
                    "description": f"Payment for {invoice.number}",
                },
                {
                    "account": ar,
                    "debit": ZERO,
                    "credit": amount,
                    "description": f"Invoice {invoice.number}",
                },
            ],
            memo=f"Client payment — {invoice.number}",
            reference=payment.reference or invoice.number,
            source_type="invoice_payment",
            source_id=payment.id,
        )
        payment.save(update_fields=["journal_entry", "updated_at"])
        invoice.amount_paid = _money(invoice.amount_paid + amount)
        if invoice.balance_due <= 0:
            invoice.status = Invoice.Status.PAID
        elif invoice.amount_paid > 0:
            invoice.status = Invoice.Status.PARTIAL
        invoice.save(update_fields=["amount_paid", "status", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="invoice.payment_recorded",
            entity_type="invoice",
            entity_id=invoice.id,
            after={"amount": str(amount)},
        )
        return payment

    # ── Vendors / AP ───────────────────────────────────────────

    def list_vendors(self, actor_id: UUID, organization_id: UUID) -> list[Vendor]:
        self._require_member(actor_id, organization_id)
        return list(Vendor.objects.filter(organization_id=organization_id))

    def create_vendor(self, actor_id: UUID, organization_id: UUID, data: dict) -> Vendor:
        self._require_editor(actor_id, organization_id)
        return Vendor.objects.create(
            organization_id=organization_id,
            name=data["name"],
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            address=data.get("address", ""),
            tax_id=data.get("tax_id", ""),
            notes=data.get("notes", ""),
        )

    def update_vendor(
        self, actor_id: UUID, organization_id: UUID, vendor_id: UUID, data: dict
    ) -> Vendor:
        self._require_editor(actor_id, organization_id)
        vendor = Vendor.objects.filter(pk=vendor_id, organization_id=organization_id).first()
        if vendor is None:
            raise FinanceNotFoundError("Vendor not found.")
        for key in ("name", "email", "phone", "address", "tax_id", "status", "notes"):
            if key in data:
                setattr(vendor, key, data[key])
        vendor.save()
        return vendor

    def list_bills(self, actor_id: UUID, organization_id: UUID) -> list[Bill]:
        self._require_member(actor_id, organization_id)
        return list(
            Bill.objects.filter(organization_id=organization_id, is_deleted=False).prefetch_related(
                "payments"
            )
        )

    @transaction.atomic
    def create_bill(self, actor_id: UUID, organization_id: UUID, data: dict) -> Bill:
        self._require_editor(actor_id, organization_id)
        vendor = Vendor.objects.filter(
            pk=data["vendor_id"], organization_id=organization_id
        ).first()
        if vendor is None:
            raise FinanceNotFoundError("Vendor not found.")
        subtotal = _money(data.get("subtotal", data.get("total", 0)))
        tax_amount = _money(data.get("tax_amount", 0))
        total = _money(subtotal + tax_amount)
        bill = Bill.objects.create(
            organization_id=organization_id,
            vendor=vendor,
            number=data.get("number") or self._next_number(Bill, organization_id, "number", "BILL"),
            issue_date=_parse_date(data.get("issue_date")),
            due_date=_parse_date(
                data.get("due_date"),
                default=_parse_date(data.get("issue_date")) + timedelta(days=30),
            ),
            currency=data.get("currency") or "USD",
            subtotal=subtotal,
            tax_amount=tax_amount,
            total=total,
            amount_paid=ZERO,
            status=Bill.Status.DRAFT,
            notes=data.get("notes", ""),
            created_by_id=actor_id,
        )
        if self._approval_needed(actor_id, organization_id, total):
            self._request_approval(
                organization_id=organization_id,
                actor_id=actor_id,
                entity_type="bill",
                entity_id=bill.id,
                action="approve_bill",
                title=f"Vendor bill {bill.number}",
                amount=total,
                currency=bill.currency,
                description=vendor.name,
            )
        return bill

    @transaction.atomic
    def approve_bill(self, actor_id: UUID, organization_id: UUID, bill: Bill) -> Bill:
        self._require_approver(actor_id, organization_id)
        if ApprovalRequest.objects.filter(
            organization_id=organization_id,
            entity_type="bill",
            entity_id=bill.id,
            status=ApprovalRequest.Status.PENDING,
        ).exists():
            raise ValueError("This bill is awaiting maker-checker approval in the approvals queue.")
        if bill.status not in {Bill.Status.DRAFT, Bill.Status.APPROVED}:
            return bill
        if bill.journal_entry_id is None:
            expense = self._account_by_code(organization_id, "5150")
            ap = self._account_by_code(organization_id, "2000")
            bill.journal_entry = self._post_entry(
                organization_id=organization_id,
                actor_id=actor_id,
                entry_date=bill.issue_date,
                lines=[
                    {
                        "account": expense,
                        "debit": bill.total,
                        "credit": ZERO,
                        "description": f"Vendor bill {bill.number}",
                    },
                    {
                        "account": ap,
                        "debit": ZERO,
                        "credit": bill.total,
                        "description": bill.vendor.name,
                    },
                ],
                memo=f"Vendor bill {bill.number}",
                reference=bill.number,
                source_type="bill",
                source_id=bill.id,
            )
        bill.status = Bill.Status.APPROVED
        bill.approved_by_id = actor_id
        bill.save(update_fields=["journal_entry", "status", "approved_by", "updated_at"])
        return bill

    @transaction.atomic
    def add_bill_payment(
        self, actor_id: UUID, organization_id: UUID, bill_id: UUID, data: dict
    ) -> BillPayment:
        self._require_editor(actor_id, organization_id)
        bill = (
            Bill.objects.filter(pk=bill_id, organization_id=organization_id, is_deleted=False)
            .prefetch_related("payments")
            .first()
        )
        if bill is None:
            raise FinanceNotFoundError("Bill not found.")
        if bill.status == Bill.Status.DRAFT:
            raise ValueError("Approve the vendor bill before paying it.")
        amount = _money(data.get("amount"))
        if amount <= 0 or amount > bill.balance_due:
            raise ValueError("Payment amount is invalid for this bill.")
        account = self._resolve_cash_account(
            organization_id,
            account_id=data.get("account_id"),
            method=data.get("method") or Payment.Method.BANK_TRANSFER,
        )
        payment = BillPayment.objects.create(
            organization_id=organization_id,
            bill=bill,
            amount=amount,
            currency=bill.currency,
            method=data.get("method") or Payment.Method.BANK_TRANSFER,
            reference=data.get("reference", ""),
            paid_on=_parse_date(data.get("paid_on")),
            account=account,
            created_by_id=actor_id,
        )
        ap = self._account_by_code(organization_id, "2000")
        payment.journal_entry = self._post_entry(
            organization_id=organization_id,
            actor_id=actor_id,
            entry_date=payment.paid_on,
            lines=[
                {
                    "account": ap,
                    "debit": amount,
                    "credit": ZERO,
                    "description": f"Bill {bill.number}",
                },
                {
                    "account": account,
                    "debit": ZERO,
                    "credit": amount,
                    "description": bill.vendor.name,
                },
            ],
            memo=f"Vendor payment — {bill.number}",
            source_type="bill_payment",
            source_id=payment.id,
        )
        payment.save(update_fields=["journal_entry", "updated_at"])
        bill.amount_paid = _money(bill.amount_paid + amount)
        if bill.balance_due <= 0:
            bill.status = Bill.Status.PAID
        else:
            bill.status = Bill.Status.PARTIAL
        bill.save(update_fields=["amount_paid", "status", "updated_at"])
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="bill.payment_recorded",
            entity_type="bill",
            entity_id=bill.id,
            after={"amount": str(amount)},
        )
        return payment

    # ── Petty cash ─────────────────────────────────────────────

    def list_petty_cash(self, actor_id: UUID, organization_id: UUID) -> list[PettyCashAccount]:
        self._require_member(actor_id, organization_id)
        return list(
            PettyCashAccount.objects.filter(organization_id=organization_id).prefetch_related(
                "vouchers"
            )
        )

    def create_petty_cash(
        self, actor_id: UUID, organization_id: UUID, data: dict
    ) -> PettyCashAccount:
        self._require_editor(actor_id, organization_id)
        amount = _money(data.get("float_amount"))
        if amount <= 0:
            raise ValueError("Float amount must be greater than zero.")
        account = PettyCashAccount.objects.create(
            organization_id=organization_id,
            name=data["name"],
            custodian_name=data.get("custodian_name", ""),
            custodian_id=data.get("custodian_id"),
            float_amount=amount,
            balance=amount,
            currency=data.get("currency") or "USD",
        )
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="petty_cash.created",
            entity_type="petty_cash_account",
            entity_id=account.id,
        )
        return account

    def create_voucher(self, actor_id: UUID, organization_id: UUID, data: dict) -> PettyCashVoucher:
        self._require_editor(actor_id, organization_id)
        account = PettyCashAccount.objects.filter(
            pk=data["account_id"], organization_id=organization_id
        ).first()
        if account is None:
            raise FinanceNotFoundError("Petty cash account not found.")
        amount = _money(data.get("amount"))
        if amount <= 0:
            raise ValueError("Voucher amount must be greater than zero.")
        if amount > account.balance:
            raise ValueError("Voucher exceeds the available petty cash balance.")
        voucher = PettyCashVoucher.objects.create(
            organization_id=organization_id,
            account=account,
            voucher_no=data.get("voucher_no")
            or self._next_number(PettyCashVoucher, organization_id, "voucher_no", "PCV"),
            payee=data["payee"],
            purpose=data.get("purpose", ""),
            amount=amount,
            issued_on=_parse_date(data.get("issued_on")),
            status=PettyCashVoucher.Status.PENDING,
            created_by_id=actor_id,
        )
        self._request_approval(
            organization_id=organization_id,
            actor_id=actor_id,
            entity_type="petty_cash_voucher",
            entity_id=voucher.id,
            action="approve_petty_cash_voucher",
            title=f"Petty cash voucher {voucher.voucher_no}",
            amount=amount,
            currency=account.currency,
            description=voucher.purpose,
        )
        return voucher

    @transaction.atomic
    def approve_voucher(
        self, actor_id: UUID, organization_id: UUID, voucher: PettyCashVoucher
    ) -> PettyCashVoucher:
        self._require_approver(actor_id, organization_id)
        if voucher.status not in {
            PettyCashVoucher.Status.PENDING,
            PettyCashVoucher.Status.APPROVED,
        }:
            raise ValueError("Voucher is not awaiting approval.")
        voucher.status = PettyCashVoucher.Status.APPROVED
        voucher.approved_by_id = actor_id
        voucher.approved_at = timezone.now()
        voucher.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
        return voucher

    @transaction.atomic
    def disburse_voucher(
        self, actor_id: UUID, organization_id: UUID, voucher_id: UUID
    ) -> PettyCashVoucher:
        self._require_editor(actor_id, organization_id)
        voucher = (
            PettyCashVoucher.objects.filter(pk=voucher_id, organization_id=organization_id)
            .select_related("account")
            .first()
        )
        if voucher is None:
            raise FinanceNotFoundError("Voucher not found.")
        if voucher.status not in {
            PettyCashVoucher.Status.APPROVED,
            PettyCashVoucher.Status.PENDING,
        }:
            raise ValueError("Voucher cannot be disbursed in its current state.")
        account = voucher.account
        if voucher.amount > account.balance:
            raise ValueError("Insufficient petty cash balance.")
        expense = self._account_by_code(organization_id, "5150")
        cash = self._account_by_code(organization_id, "1000")
        voucher.journal_entry = self._post_entry(
            organization_id=organization_id,
            actor_id=actor_id,
            entry_date=voucher.issued_on,
            lines=[
                {
                    "account": expense,
                    "debit": voucher.amount,
                    "credit": ZERO,
                    "description": voucher.purpose or voucher.payee,
                },
                {
                    "account": cash,
                    "debit": ZERO,
                    "credit": voucher.amount,
                    "description": f"Petty cash {voucher.voucher_no}",
                },
            ],
            memo=f"Petty cash — {voucher.payee}",
            reference=voucher.voucher_no,
            source_type="petty_cash_voucher",
            source_id=voucher.id,
        )
        account.balance = _money(account.balance - voucher.amount)
        account.save(update_fields=["balance", "updated_at"])
        voucher.status = PettyCashVoucher.Status.DISBURSED
        voucher.approved_by_id = voucher.approved_by_id or actor_id
        voucher.approved_at = voucher.approved_at or timezone.now()
        voucher.save()
        return voucher

    def replenish_petty_cash(
        self, actor_id: UUID, organization_id: UUID, account_id: UUID, data: dict
    ) -> PettyCashAccount:
        self._require_editor(actor_id, organization_id)
        account = PettyCashAccount.objects.filter(
            pk=account_id, organization_id=organization_id
        ).first()
        if account is None:
            raise FinanceNotFoundError("Petty cash account not found.")
        amount = _money(data.get("amount"))
        if amount <= 0:
            raise ValueError("Replenishment amount must be greater than zero.")
        cash = self._account_by_code(organization_id, "1000")
        bank = self._account_by_code(organization_id, "1010")
        self._post_entry(
            organization_id=organization_id,
            actor_id=actor_id,
            entry_date=_parse_date(data.get("date")),
            lines=[
                {
                    "account": cash,
                    "debit": amount,
                    "credit": ZERO,
                    "description": "Petty cash replenishment",
                },
                {
                    "account": bank,
                    "debit": ZERO,
                    "credit": amount,
                    "description": "Transfer from bank",
                },
            ],
            memo="Petty cash replenishment",
            reference=account.name,
            source_type="petty_cash_replenishment",
            source_id=account.id,
        )
        account.balance = _money(account.balance + amount)
        account.save(update_fields=["balance", "updated_at"])
        return account

    # ── Banking / reconciliation ───────────────────────────────

    def list_bank_accounts(self, actor_id: UUID, organization_id: UUID) -> list[BankAccount]:
        self._require_member(actor_id, organization_id)
        return list(BankAccount.objects.filter(organization_id=organization_id))

    def create_bank_account(self, actor_id: UUID, organization_id: UUID, data: dict) -> BankAccount:
        self._require_editor(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        gl_account = None
        if data.get("gl_account_id"):
            gl_account = self._get_account(organization_id, UUID(str(data["gl_account_id"])))
        opening = _money(data.get("opening_balance"))
        account = BankAccount.objects.create(
            organization_id=organization_id,
            name=data["name"],
            bank_name=data.get("bank_name", ""),
            account_number=data.get("account_number", ""),
            currency=data.get("currency") or "USD",
            opening_balance=opening,
            current_balance=opening,
            gl_account=gl_account or self._account_by_code(organization_id, "1010"),
        )
        return account

    def import_bank_transactions(
        self, actor_id: UUID, organization_id: UUID, data: dict
    ) -> list[BankTransaction]:
        self._require_editor(actor_id, organization_id)
        account = BankAccount.objects.filter(
            pk=data["bank_account_id"], organization_id=organization_id
        ).first()
        if account is None:
            raise FinanceNotFoundError("Bank account not found.")
        rows = data.get("transactions") or []
        raw_file = data.get("csv")
        if raw_file:
            rows = list(csv.DictReader(io.StringIO(raw_file)))
        created = []
        for row in rows:
            row_date = row.get("date") or row.get("Date")
            description = row.get("description") or row.get("Description") or "Bank transaction"
            amount_raw = row.get("amount") or row.get("Amount") or 0
            created.append(
                BankTransaction.objects.create(
                    organization_id=organization_id,
                    bank_account=account,
                    date=_parse_date(row_date),
                    description=str(description)[:255],
                    amount=_money(amount_raw),
                    reference=str(row.get("reference") or row.get("Reference") or ""),
                    source="import",
                )
            )
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="bank.transactions_imported",
            entity_type="bank_account",
            entity_id=account.id,
            after={"count": len(created)},
        )
        return created

    def list_bank_transactions(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[BankTransaction]:
        self._require_member(actor_id, organization_id)
        qs = BankTransaction.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("bank_account_id"):
            qs = qs.filter(bank_account_id=filters["bank_account_id"])
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        return list(qs)

    def create_reconciliation(
        self, actor_id: UUID, organization_id: UUID, data: dict
    ) -> Reconciliation:
        self._require_editor(actor_id, organization_id)
        account = BankAccount.objects.filter(
            pk=data["bank_account_id"], organization_id=organization_id
        ).first()
        if account is None:
            raise FinanceNotFoundError("Bank account not found.")
        return Reconciliation.objects.create(
            organization_id=organization_id,
            bank_account=account,
            start_date=_parse_date(data["start_date"]),
            end_date=_parse_date(data["end_date"]),
            statement_balance=_money(data.get("statement_balance")),
            book_balance=account.current_balance,
            notes=data.get("notes", ""),
        )

    def suggest_matches(
        self, actor_id: UUID, organization_id: UUID, reconciliation_id: UUID
    ) -> list[dict]:
        self._require_member(actor_id, organization_id)
        reconciliation = Reconciliation.objects.filter(
            pk=reconciliation_id, organization_id=organization_id
        ).first()
        if reconciliation is None:
            raise FinanceNotFoundError("Reconciliation not found.")
        account = reconciliation.bank_account
        txns = BankTransaction.objects.filter(
            organization_id=organization_id,
            bank_account=account,
            status=BankTransaction.Status.UNMATCHED,
            date__gte=reconciliation.start_date - timedelta(days=3),
            date__lte=reconciliation.end_date + timedelta(days=3),
        )
        suggestions = []
        for txn in txns:
            qs = JournalLine.objects.filter(
                entry__organization_id=organization_id,
                entry__status=JournalEntry.Status.POSTED,
                account__is_cash=True,
                entry__date__gte=txn.date - timedelta(days=7),
                entry__date__lte=txn.date + timedelta(days=7),
            )
            if txn.amount >= 0:
                qs = qs.filter(debit=txn.amount)
            else:
                qs = qs.filter(credit=abs(txn.amount))
            candidates = [
                {
                    "journal_line_id": str(line.id),
                    "entry_id": str(line.entry_id),
                    "entry_no": line.entry.entry_no,
                    "date": str(line.entry.date),
                    "description": line.description or line.entry.memo,
                    "amount": str(line.debit or line.credit),
                }
                for line in qs.select_related("entry")[:5]
            ]
            suggestions.append(
                {
                    "transaction_id": str(txn.id),
                    "date": str(txn.date),
                    "description": txn.description,
                    "amount": str(txn.amount),
                    "candidates": candidates,
                }
            )
        return suggestions

    def match_transaction(
        self, actor_id: UUID, organization_id: UUID, transaction_id: UUID, data: dict
    ) -> BankTransaction:
        self._require_editor(actor_id, organization_id)
        txn = BankTransaction.objects.filter(
            pk=transaction_id, organization_id=organization_id
        ).first()
        if txn is None:
            raise FinanceNotFoundError("Bank transaction not found.")
        line_id = data.get("journal_line_id")
        if line_id:
            line = JournalLine.objects.filter(
                pk=line_id, entry__organization_id=organization_id
            ).first()
            if line is None:
                raise FinanceNotFoundError("Journal line not found.")
            txn.journal_line = line
        txn.status = BankTransaction.Status.MATCHED if line_id else BankTransaction.Status.IGNORED
        txn.save(update_fields=["journal_line", "status", "updated_at"])
        return txn

    def complete_reconciliation(
        self, actor_id: UUID, organization_id: UUID, reconciliation_id: UUID
    ) -> Reconciliation:
        self._require_editor(actor_id, organization_id)
        reconciliation = Reconciliation.objects.filter(
            pk=reconciliation_id, organization_id=organization_id
        ).first()
        if reconciliation is None:
            raise FinanceNotFoundError("Reconciliation not found.")
        unmatched = BankTransaction.objects.filter(
            organization_id=organization_id,
            bank_account=reconciliation.bank_account,
            status=BankTransaction.Status.UNMATCHED,
            date__lte=reconciliation.end_date,
        ).count()
        if unmatched:
            raise ValueError(
                f"{unmatched} bank transaction(s) are still unmatched. Match or ignore them first."
            )
        reconciliation.status = Reconciliation.Status.COMPLETED
        reconciliation.completed_by_id = actor_id
        reconciliation.completed_at = timezone.now()
        reconciliation.save()
        self._audit(
            organization_id=organization_id,
            actor_id=actor_id,
            action="reconciliation.completed",
            entity_type="reconciliation",
            entity_id=reconciliation.id,
        )
        return reconciliation

    # ── Tax ────────────────────────────────────────────────────

    def list_tax_rates(self, actor_id: UUID, organization_id: UUID) -> list[TaxRate]:
        self._require_member(actor_id, organization_id)
        return list(TaxRate.objects.filter(organization_id=organization_id))

    def create_tax_rate(self, actor_id: UUID, organization_id: UUID, data: dict) -> TaxRate:
        self._require_editor(actor_id, organization_id)
        return TaxRate.objects.create(
            organization_id=organization_id,
            name=data["name"],
            rate=Decimal(str(data.get("rate") or 0)),
            country=data.get("country", ""),
            account_id=data.get("account_id"),
            is_active=bool(data.get("is_active", True)),
        )

    # ── Approvals ──────────────────────────────────────────────

    def list_approvals(
        self, actor_id: UUID, organization_id: UUID, status: str | None = None
    ) -> list[ApprovalRequest]:
        self._require_member(actor_id, organization_id)
        qs = ApprovalRequest.objects.filter(organization_id=organization_id)
        if status:
            qs = qs.filter(status=status)
        return list(qs)

    def decide_approval(
        self,
        actor_id: UUID,
        organization_id: UUID,
        approval_id: UUID,
        approve: bool,
        notes: str = "",
        *,
        allow_self: bool = False,
    ) -> ApprovalRequest:
        try:
            self._require_approver(actor_id, organization_id)
        except InsufficientPermissionError:
            self._audit(
                organization_id=organization_id,
                actor_id=actor_id,
                action="approval.denied",
                entity_type="approval_request",
                entity_id=approval_id,
                after={"reason": "insufficient_role", "approve": approve},
            )
            raise
        try:
            with transaction.atomic():
                request = (
                    ApprovalRequest.objects.select_for_update()
                    .filter(pk=approval_id, organization_id=organization_id)
                    .first()
                )
                if request is None:
                    raise FinanceNotFoundError("Approval request not found.")
                if request.status != ApprovalRequest.Status.PENDING:
                    raise ValueError("This request has already been decided.")
                if (
                    not allow_self
                    and self._maker_checker(organization_id)
                    and request.requested_by_id == actor_id
                ):
                    raise MakerCheckerError()
                request.status = (
                    ApprovalRequest.Status.APPROVED if approve else ApprovalRequest.Status.REJECTED
                )
                request.decided_by_id = actor_id
                request.decided_at = timezone.now()
                request.decision_notes = notes
                request.save()

                if approve:
                    self._apply_approval(request, actor_id)
                else:
                    self._reject_entity(request)
                self._audit(
                    organization_id=organization_id,
                    actor_id=actor_id,
                    action="approval.approved" if approve else "approval.rejected",
                    entity_type=request.entity_type,
                    entity_id=request.entity_id,
                )
                return request
        except MakerCheckerError:
            # Record the blocked self-approval attempt outside the rolled-back
            # decision transaction so it remains in the audit trail.
            self._audit(
                organization_id=organization_id,
                actor_id=actor_id,
                action="approval.self_approval_blocked",
                entity_type="approval_request",
                entity_id=approval_id,
                after={"approve": approve} if "approve" in locals() else {},
            )
            raise

    def _apply_approval(self, request: ApprovalRequest, actor_id: UUID) -> None:
        if request.entity_type == "income":
            income = Income.objects.filter(pk=request.entity_id).first()
            if income:
                self._approve_income_record(income, actor_id)
        elif request.entity_type == "expense":
            expense = Expense.objects.filter(pk=request.entity_id).first()
            if expense:
                self._approve_expense_record(expense, actor_id)
        elif request.entity_type == "budget":
            budget = Budget.objects.filter(pk=request.entity_id).first()
            if budget:
                budget.status = Budget.Status.ACTIVE
                budget.approved_by_id = actor_id
                budget.approved_at = timezone.now()
                budget.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
        elif request.entity_type == "bill":
            bill = Bill.objects.filter(pk=request.entity_id).first()
            if bill:
                self.approve_bill(actor_id, request.organization_id, bill)
        elif request.entity_type == "petty_cash_voucher":
            voucher = PettyCashVoucher.objects.filter(pk=request.entity_id).first()
            if voucher:
                self.approve_voucher(actor_id, request.organization_id, voucher)
        elif request.entity_type == "workflow_email":
            self._send_workflow_email(request)

    @staticmethod
    def _send_workflow_email(request: ApprovalRequest) -> None:
        from django.conf import settings
        from django.core.mail import send_mail

        meta = request.metadata if isinstance(request.metadata, dict) else {}
        recipient = str(meta.get("to") or "").strip()
        subject = str(meta.get("subject") or request.title or "Novixa workflow email").strip()
        body = str(meta.get("body") or request.description or "")
        if not recipient:
            raise ValueError("Workflow email is missing a recipient.")
        send_mail(
            subject,
            body,
            getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@novixa.ai"),
            [recipient],
            fail_silently=False,
        )

    def _reject_entity(self, request: ApprovalRequest) -> None:
        if request.entity_type == "income":
            Income.objects.filter(pk=request.entity_id).update(status=Income.Status.REJECTED)
        elif request.entity_type == "expense":
            Expense.objects.filter(pk=request.entity_id).update(status=Expense.Status.REJECTED)
        elif request.entity_type == "petty_cash_voucher":
            PettyCashVoucher.objects.filter(pk=request.entity_id).update(
                status=PettyCashVoucher.Status.REJECTED
            )
        elif request.entity_type == "budget":
            Budget.objects.filter(pk=request.entity_id).update(status=Budget.Status.DRAFT)

    # ── Audit ──────────────────────────────────────────────────

    def list_audit_logs(
        self, actor_id: UUID, organization_id: UUID, limit: int = 200
    ) -> list[FinanceAuditLog]:
        self._require_member(actor_id, organization_id)
        return list(FinanceAuditLog.objects.filter(organization_id=organization_id)[:limit])

    # ── Reporting ──────────────────────────────────────────────

    def _range(self, start: Any, end: Any) -> tuple[date, date]:
        today = timezone.localdate()
        start_date = _parse_date(start, default=today.replace(day=1))
        end_date = _parse_date(end, default=today)
        return start_date, end_date

    def summary(self, actor_id: UUID, organization_id: UUID, start: Any, end: Any) -> dict:
        self._require_member(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        start_date, end_date = self._range(start, end)
        income_qs = Income.objects.filter(
            organization_id=organization_id,
            is_deleted=False,
            status=Income.Status.APPROVED,
            received_on__gte=start_date,
            received_on__lte=end_date,
        )
        expense_qs = Expense.objects.filter(
            organization_id=organization_id,
            is_deleted=False,
            status=Expense.Status.APPROVED,
            paid_on__gte=start_date,
            paid_on__lte=end_date,
        )
        total_income = _money(income_qs.aggregate(total=Sum("amount")).get("total") or 0)
        total_expenses = _money(expense_qs.aggregate(total=Sum("amount")).get("total") or 0)
        net_profit = total_income - total_expenses

        cash_account_ids = list(
            Account.objects.filter(
                organization_id=organization_id, is_cash=True, is_active=True
            ).values_list("id", flat=True)
        )
        cash_lines = JournalLine.objects.filter(
            entry__organization_id=organization_id,
            entry__status=JournalEntry.Status.POSTED,
            account_id__in=cash_account_ids,
            entry__date__lte=end_date,
        ).aggregate(debit=Sum("debit"), credit=Sum("credit"))
        cash_balance = _money(cash_lines.get("debit") or 0) - _money(cash_lines.get("credit") or 0)

        receivables = sum(
            (
                inv.balance_due
                for inv in Invoice.objects.filter(
                    organization_id=organization_id,
                    is_deleted=False,
                    status__in=[
                        Invoice.Status.SENT,
                        Invoice.Status.PARTIAL,
                        Invoice.Status.OVERDUE,
                    ],
                )
            ),
            ZERO,
        )
        payables = sum(
            (
                bill.balance_due
                for bill in Bill.objects.filter(
                    organization_id=organization_id,
                    is_deleted=False,
                    status__in=[
                        Bill.Status.APPROVED,
                        Bill.Status.PARTIAL,
                        Bill.Status.OVERDUE,
                    ],
                )
            ),
            ZERO,
        )

        overdue_invoices = Invoice.objects.filter(
            organization_id=organization_id,
            is_deleted=False,
            status__in=[Invoice.Status.SENT, Invoice.Status.PARTIAL, Invoice.Status.OVERDUE],
            due_date__lt=timezone.localdate(),
        )
        overdue_amount = sum((inv.balance_due for inv in overdue_invoices), ZERO)

        revenue_by_category = list(
            income_qs.values("category").annotate(total=Sum("amount")).order_by("-total")
        )
        expense_by_category = list(
            expense_qs.values("category").annotate(total=Sum("amount")).order_by("-total")
        )

        monthly: dict[str, dict[str, Decimal]] = {}
        for row in income_qs.values("received_on", "amount"):
            key = row["received_on"].strftime("%Y-%m")
            monthly.setdefault(key, {"income": ZERO, "expenses": ZERO})
            monthly[key]["income"] += _money(row["amount"])
        for row in expense_qs.values("paid_on", "amount"):
            key = row["paid_on"].strftime("%Y-%m")
            monthly.setdefault(key, {"income": ZERO, "expenses": ZERO})
            monthly[key]["expenses"] += _money(row["amount"])
        monthly_series = [
            {
                "month": key,
                "income": str(values["income"]),
                "expenses": str(values["expenses"]),
                "net": str(values["income"] - values["expenses"]),
            }
            for key, values in sorted(monthly.items())
        ]

        budgets = Budget.objects.filter(
            organization_id=organization_id,
            status__in=[Budget.Status.APPROVED, Budget.Status.ACTIVE],
        )
        budget_planned = ZERO
        budget_actual = ZERO
        for budget in budgets:
            report = self.budget_report(actor_id, organization_id, budget.id)
            budget_planned += _money(report["total_planned"])
            budget_actual += _money(report["total_actual"])

        alerts = []
        if overdue_amount > 0:
            alerts.append(
                {
                    "severity": "high",
                    "title": "Overdue receivables",
                    "message": f"{overdue_invoices.count()} overdue invoice(s) worth {overdue_amount}.",
                }
            )
        if budget_planned and budget_actual > budget_planned:
            alerts.append(
                {
                    "severity": "high",
                    "title": "Budget overrun",
                    "message": "Approved spending exceeds the active budget.",
                }
            )
        if cash_balance < 0:
            alerts.append(
                {
                    "severity": "critical",
                    "title": "Negative cash position",
                    "message": "Cash and bank accounts are overdrawn.",
                }
            )
        if total_expenses > total_income and total_income > 0:
            alerts.append(
                {
                    "severity": "moderate",
                    "title": "Operating at a loss",
                    "message": "Expenses exceed income for the selected period.",
                }
            )

        return {
            "period": {"start": str(start_date), "end": str(end_date)},
            "currency": "USD",
            "total_income": str(total_income),
            "total_expenses": str(total_expenses),
            "net_profit": str(net_profit),
            "gross_profit": str(net_profit),
            "cash_balance": str(cash_balance),
            "receivables": str(receivables),
            "payables": str(payables),
            "overdue_receivables": str(overdue_amount),
            "budget_planned": str(budget_planned),
            "budget_actual": str(budget_actual),
            "budget_utilization": round(
                (float(budget_actual) / float(budget_planned) * 100) if budget_planned else 0.0,
                2,
            ),
            "monthly_series": monthly_series,
            "income_by_category": [
                {"category": row["category"], "total": str(_money(row["total"]))}
                for row in revenue_by_category
            ],
            "expenses_by_category": [
                {"category": row["category"], "total": str(_money(row["total"]))}
                for row in expense_by_category
            ],
            "alerts": alerts,
            "counts": {
                "income_records": income_qs.count(),
                "expense_records": expense_qs.count(),
                "pending_approvals": ApprovalRequest.objects.filter(
                    organization_id=organization_id, status=ApprovalRequest.Status.PENDING
                ).count(),
                "unmatched_bank_transactions": BankTransaction.objects.filter(
                    organization_id=organization_id,
                    status=BankTransaction.Status.UNMATCHED,
                ).count(),
            },
        }

    def trial_balance(
        self, actor_id: UUID, organization_id: UUID, start: Any, end: Any
    ) -> list[dict]:
        self._require_member(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        start_date, end_date = self._range(start, end)
        rows = (
            JournalLine.objects.filter(
                entry__organization_id=organization_id,
                entry__status=JournalEntry.Status.POSTED,
                entry__date__gte=start_date,
                entry__date__lte=end_date,
            )
            .values("account__code", "account__name", "account__type")
            .annotate(debit=Sum("debit"), credit=Sum("credit"))
            .order_by("account__code")
        )
        result = []
        total_debit = ZERO
        total_credit = ZERO
        for row in rows:
            debit = _money(row["debit"] or 0)
            credit = _money(row["credit"] or 0)
            total_debit += debit
            total_credit += credit
            result.append(
                {
                    "code": row["account__code"],
                    "name": row["account__name"],
                    "type": row["account__type"],
                    "debit": str(debit),
                    "credit": str(credit),
                    "balance": str(debit - credit),
                }
            )
        return result

    def income_statement(self, actor_id: UUID, organization_id: UUID, start: Any, end: Any) -> dict:
        rows = self.trial_balance(actor_id, organization_id, start, end)
        revenue = [
            row
            for row in rows
            if row["type"] == Account.Type.REVENUE and Decimal(row["credit"]) > 0
        ]
        expenses = [
            row for row in rows if row["type"] == Account.Type.EXPENSE and Decimal(row["debit"]) > 0
        ]
        total_revenue = sum(
            (Decimal(row["credit"]) - Decimal(row["debit"]) for row in revenue), ZERO
        )
        total_expenses = sum(
            (Decimal(row["debit"]) - Decimal(row["credit"]) for row in expenses), ZERO
        )
        return {
            "revenue": revenue,
            "expenses": expenses,
            "total_revenue": str(total_revenue),
            "total_expenses": str(total_expenses),
            "net_profit": str(total_revenue - total_expenses),
            "period": {"start": str(_parse_date(start)), "end": str(_parse_date(end))},
        }

    def balance_sheet(self, actor_id: UUID, organization_id: UUID, as_of: Any) -> dict:
        self._require_member(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        end_date = _parse_date(as_of, default=timezone.localdate())
        rows = (
            JournalLine.objects.filter(
                entry__organization_id=organization_id,
                entry__status=JournalEntry.Status.POSTED,
                entry__date__lte=end_date,
            )
            .values("account__code", "account__name", "account__type")
            .annotate(debit=Sum("debit"), credit=Sum("credit"))
            .order_by("account__code")
        )
        assets = []
        liabilities = []
        equity = []
        revenue_total = ZERO
        expense_total = ZERO
        for row in rows:
            debit = _money(row["debit"] or 0)
            credit = _money(row["credit"] or 0)
            entry = {
                "code": row["account__code"],
                "name": row["account__name"],
                "amount": str(debit - credit),
            }
            if row["account__type"] == Account.Type.ASSET:
                assets.append(entry)
            elif row["account__type"] == Account.Type.LIABILITY:
                liabilities.append({**entry, "amount": str(credit - debit)})
            elif row["account__type"] == Account.Type.EQUITY:
                equity.append({**entry, "amount": str(credit - debit)})
            elif row["account__type"] == Account.Type.REVENUE:
                revenue_total += credit - debit
            elif row["account__type"] == Account.Type.EXPENSE:
                expense_total += debit - credit
        net_income = revenue_total - expense_total
        total_assets = sum((Decimal(item["amount"]) for item in assets), ZERO)
        total_liabilities = sum((Decimal(item["amount"]) for item in liabilities), ZERO)
        total_equity = sum((Decimal(item["amount"]) for item in equity), ZERO) + net_income
        return {
            "as_of": str(end_date),
            "assets": assets,
            "liabilities": liabilities,
            "equity": [
                *equity,
                {"code": "3900", "name": "Current period earnings", "amount": str(net_income)},
            ],
            "total_assets": str(total_assets),
            "total_liabilities": str(total_liabilities),
            "total_equity": str(total_equity),
            "balanced": total_assets == total_liabilities + total_equity,
        }

    def cash_flow(self, actor_id: UUID, organization_id: UUID, start: Any, end: Any) -> dict:
        self._require_member(actor_id, organization_id)
        self.ensure_accounts(organization_id)
        start_date, end_date = self._range(start, end)
        cash_ids = list(
            Account.objects.filter(organization_id=organization_id, is_cash=True).values_list(
                "id", flat=True
            )
        )
        lines = JournalLine.objects.filter(
            entry__organization_id=organization_id,
            entry__status=JournalEntry.Status.POSTED,
            account_id__in=cash_ids,
            entry__date__gte=start_date,
            entry__date__lte=end_date,
        ).select_related("entry")
        inflow = sum((line.debit for line in lines), ZERO)
        outflow = sum((line.credit for line in lines), ZERO)
        by_source: dict[str, dict[str, Decimal]] = {}
        for line in lines:
            key = line.entry.source_type or "manual"
            by_source.setdefault(key, {"in": ZERO, "out": ZERO})
            by_source[key]["in"] += line.debit
            by_source[key]["out"] += line.credit
        return {
            "period": {"start": str(start_date), "end": str(end_date)},
            "inflows": str(inflow),
            "outflows": str(outflow),
            "net": str(inflow - outflow),
            "by_source": [
                {
                    "source": key,
                    "inflow": str(values["in"]),
                    "outflow": str(values["out"]),
                    "net": str(values["in"] - values["out"]),
                }
                for key, values in sorted(by_source.items())
            ],
        }

    # ── AI snapshot (used by assistant/agents) ────────────────

    def ai_snapshot(self, actor_id: UUID, organization_id: UUID, start: Any, end: Any) -> dict:
        data = self.summary(actor_id, organization_id, start, end)
        data["trial_balance"] = self.trial_balance(actor_id, organization_id, start, end)
        data["balance_sheet"] = self.balance_sheet(actor_id, organization_id, end)
        return data
