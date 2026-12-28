"""Authorized finance tools used by AI employees and the command center.

Every tool reads or writes real records through :class:`FinanceService`. It
never reports an action as completed unless the underlying operation succeeded.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from apps.finance.application.services import FinanceService

MONEY_RE = re.compile(r"(?:[$€£₦]|usd|ghs|ngn|eur|gbp)?\s*(\d[\d,]*(?:\.\d{1,2})?)", re.I)

EXPENSE_KEYWORDS = {
    "rent": "rent",
    "salary": "salaries",
    "salaries": "salaries",
    "wage": "salaries",
    "payroll": "salaries",
    "electric": "utilities",
    "utility": "utilities",
    "utilities": "utilities",
    "water": "utilities",
    "internet": "internet",
    "airtime": "internet",
    "data": "internet",
    "transport": "transportation",
    "uber": "transportation",
    "taxi": "transportation",
    "fuel": "fuel",
    "petrol": "fuel",
    "diesel": "fuel",
    "marketing": "marketing",
    "advert": "marketing",
    "ads": "marketing",
    "software": "software",
    "subscription": "software",
    "saas": "software",
    "equipment": "equipment",
    "laptop": "equipment",
    "computer": "equipment",
    "office": "office_supplies",
    "stationery": "office_supplies",
    "supplies": "office_supplies",
    "travel": "travel",
    "hotel": "travel",
    "flight": "travel",
    "professional": "professional_services",
    "consult": "professional_services",
    "legal": "professional_services",
    "audit": "professional_services",
    "maintenance": "maintenance",
    "repair": "maintenance",
    "tax": "taxes",
    "project": "project",
}


def _amount(text: str) -> Decimal | None:
    for match in MONEY_RE.finditer(text):
        raw = match.group(1).replace(",", "")
        try:
            value = Decimal(raw)
        except Exception:
            continue
        if 0 < value < Decimal("1000000000"):
            return value.quantize(Decimal("0.01"))
    return None


def _category(text: str) -> str:
    lowered = text.lower()
    for keyword, category in EXPENSE_KEYWORDS.items():
        if keyword in lowered:
            return category
    return "operational"


def _currency(text: str) -> str:
    lowered = text.lower()
    if "₦" in text or "ngn" in lowered or "naira" in lowered:
        return "NGN"
    if "ghs" in lowered or "cedi" in lowered:
        return "GHS"
    if "€" in text or "eur" in lowered:
        return "EUR"
    if "£" in text or "gbp" in lowered:
        return "GBP"
    return "USD"


def _fmt(value: object) -> str:
    try:
        return f"{Decimal(str(value or 0)):,.2f}"
    except Exception:
        return str(value)


def execute_finance_intent(
    service: FinanceService,
    actor_id: UUID,
    organization_id: UUID,
    message: str,
    *,
    read_only: bool = False,
) -> dict:
    """Route a natural-language finance instruction to a real operation."""
    text = message.strip()
    lowered = text.lower()
    today = date.today()
    month_start = today.replace(day=1)

    wants_create = any(
        word in lowered
        for word in (
            "create",
            "record",
            "log",
            "add",
            "enter",
            "prepare",
            "draft",
            "make",
            "plan",
            "set up",
            "setup",
        )
    )
    if read_only and wants_create:
        return {
            "intent": "read_only_blocked",
            "status": "read_only",
            "answer": (
                "Ask and Analyze modes are read-only. Switch to Create or Execute mode "
                "to draft or perform a workspace action; sensitive finance actions will "
                "still require human approval."
            ),
            "requires_approval": False,
        }
    wants_report = any(
        word in lowered
        for word in (
            "summary",
            "review",
            "how much",
            "profit",
            "loss",
            "cash",
            "income",
            "expense",
            "financial",
            "performance",
            "report",
            "position",
            "budget",
            "owe",
            "receivable",
            "payable",
            "overdue",
            "unpaid",
        )
    )

    # Record income that has come in.
    if "income" in lowered and wants_create and "invoice" not in lowered:
        amount = _amount(text)
        if amount is None:
            return {
                "intent": "create_income",
                "status": "needs_information",
                "answer": "What amount came in, and who paid it?",
                "requires_approval": False,
            }
        income = service.create_income(
            actor_id,
            organization_id,
            {
                "category": _category(text),
                "amount": str(amount),
                "description": text[:500],
                "received_on": str(today),
                "currency": _currency(text),
                "payment_method": (
                    "mobile_money"
                    if "momo" in lowered or "mobile money" in lowered
                    else "bank_transfer"
                ),
                "payer_name": "",
            },
        )
        pending = income.status == income.Status.PENDING
        return {
            "intent": "create_income",
            "status": "pending_approval" if pending else "recorded",
            "answer": (
                f"I recorded income {income.reference} for {_fmt(income.amount)} "
                f"{income.currency}."
                + (" It is pending approval before it posts to the ledger." if pending else "")
            ),
            "record": {"id": str(income.id), "reference": income.reference},
            "requires_approval": pending,
        }

    # Petty cash voucher (always approval-gated before disbursement).
    if "petty cash" in lowered and wants_create:
        amount = _amount(text)
        if amount is None:
            return {
                "intent": "petty_cash_voucher",
                "status": "needs_information",
                "answer": "What amount should the petty cash voucher be for, and what was it used for?",
                "requires_approval": False,
            }
        from apps.finance.infrastructure.models import PettyCashAccount

        account = (
            PettyCashAccount.objects.filter(organization_id=organization_id)
            .order_by("created_at")
            .first()
        )
        if account is None:
            return {
                "intent": "petty_cash_voucher",
                "status": "needs_setup",
                "answer": "Create a petty cash account first in Finance → Petty Cash, then ask me again.",
                "requires_approval": False,
            }
        payee_match = re.search(r"for\s+(.+)$", text, re.I)
        payee = (payee_match.group(1) if payee_match else text)[:128]
        voucher = service.create_voucher(
            actor_id,
            organization_id,
            {
                "account_id": str(account.id),
                "amount": str(amount),
                "payee": payee,
                "purpose": text[:255],
                "issued_on": str(today),
            },
        )
        return {
            "intent": "petty_cash_voucher",
            "status": "pending_approval",
            "answer": (
                f"I prepared petty cash voucher {voucher.voucher_no} for "
                f"{_fmt(voucher.amount)} ({payee}). It needs approval before disbursement."
            ),
            "record": {"id": str(voucher.id), "reference": voucher.voucher_no},
            "requires_approval": True,
        }

    # Draft an expense — sensitive, always routed through approval.
    if "expense" in lowered and wants_create:
        amount = _amount(text)
        if amount is None:
            return {
                "intent": "create_expense",
                "status": "needs_information",
                "answer": "What amount should I record for this expense, and what was it for?",
                "requires_approval": False,
            }
        category = _category(text)
        expense = service.create_expense(
            actor_id,
            organization_id,
            {
                "category": category,
                "amount": str(amount),
                "description": text[:500],
                "paid_on": str(today),
                "currency": _currency(text),
                "payment_method": "bank_transfer",
                "recipient": "",
            },
            require_approval_override=True,
        )
        return {
            "intent": "create_expense",
            "status": "pending_approval",
            "answer": (
                f"I drafted expense {expense.reference} for {_fmt(expense.amount)} "
                f"{expense.currency} ({category}). It is pending human approval and has "
                "not been posted to the ledger."
            ),
            "record": {"id": str(expense.id), "reference": expense.reference},
            "requires_approval": True,
        }

    # Draft a budget — editable and approval-gated.
    if "budget" in lowered and wants_create:
        amount = _amount(text)
        if amount is None:
            return {
                "intent": "create_budget",
                "status": "needs_information",
                "answer": "What total amount should the budget cover, and for which period?",
                "requires_approval": False,
            }
        budget = service.create_budget(
            actor_id,
            organization_id,
            {
                "name": f"AI draft budget — {today.strftime('%B %Y')}",
                "start_date": str(month_start),
                "end_date": str(month_start + timedelta(days=365)),
                "total_amount": str(amount),
                "currency": _currency(text),
            },
            require_approval_override=True,
        )
        return {
            "intent": "create_budget",
            "status": "pending_approval",
            "answer": (
                f"I drafted budget “{budget.name}” for {_fmt(budget.total_planned)} "
                f"{budget.currency}. It is editable and requires approval before it "
                "becomes an official budget."
            ),
            "record": {"id": str(budget.id), "name": budget.name},
            "requires_approval": True,
        }

    # Draft an invoice — not posted until explicitly sent.
    if "invoice" in lowered and wants_create:
        amount = _amount(text)
        if amount is None:
            return {
                "intent": "create_invoice",
                "status": "needs_information",
                "answer": "Who is the client and what amount should the invoice be for?",
                "requires_approval": False,
            }
        client = "Client"
        match = re.search(
            r"invoice\s+(?:for|to)?\s*([A-Za-z0-9&.\- ]{2,60}?)\s+(?:for|amount|of)\b", text, re.I
        )
        if match:
            client = match.group(1).strip()
        invoice = service.create_invoice(
            actor_id,
            organization_id,
            {
                "client_name": client,
                "issue_date": str(today),
                "due_date": str(today + timedelta(days=30)),
                "currency": _currency(text),
                "items": [
                    {
                        "description": text[:200],
                        "quantity": "1",
                        "unit_price": str(amount),
                        "tax_rate": "0",
                    }
                ],
            },
        )
        return {
            "intent": "create_invoice",
            "status": "draft",
            "answer": (
                f"I drafted invoice {invoice.number} for {invoice.client_name or 'the client'} "
                f"totalling {_fmt(invoice.total)} {invoice.currency}. Review and send it when "
                "the details are correct — it is not posted yet."
            ),
            "record": {"id": str(invoice.id), "number": invoice.number},
            "requires_approval": False,
        }

    # Collections
    if any(word in lowered for word in ("overdue", "unpaid", "receivable", "owes", "owed")):
        invoices = [
            inv for inv in service.list_invoices(actor_id, organization_id) if inv.balance_due > 0
        ]
        overdue = [inv for inv in invoices if inv.due_date < today]
        total = sum((inv.balance_due for inv in invoices), Decimal("0.00"))
        lines = [
            f"• {inv.number} — {inv.client_name or 'Client'} — {_fmt(inv.balance_due)} "
            f"{inv.currency} due {inv.due_date}{' (overdue)' if inv in overdue else ''}"
            for inv in invoices[:10]
        ]
        return {
            "intent": "receivables",
            "status": "ok",
            "answer": (
                f"Clients owe {_fmt(total)} across {len(invoices)} invoice(s); "
                f"{len(overdue)} are overdue.\n"
                + ("\n".join(lines) if lines else "No open invoices.")
            ),
            "data": {
                "total_outstanding": str(total),
                "overdue_count": len(overdue),
                "invoices": [
                    {
                        "id": str(inv.id),
                        "number": inv.number,
                        "client": inv.client_name,
                        "balance_due": str(inv.balance_due),
                        "due_date": str(inv.due_date),
                        "status": inv.status,
                    }
                    for inv in invoices[:50]
                ],
            },
        }

    if any(word in lowered for word in ("vendor", "payable", "we owe", "supplier")):
        bills = [
            bill for bill in service.list_bills(actor_id, organization_id) if bill.balance_due > 0
        ]
        total = sum((bill.balance_due for bill in bills), Decimal("0.00"))
        lines = [
            f"• {bill.number} — {bill.vendor.name} — {_fmt(bill.balance_due)} {bill.currency} "
            f"due {bill.due_date}"
            for bill in bills[:10]
        ]
        return {
            "intent": "payables",
            "status": "ok",
            "answer": (
                f"Vendor obligations total {_fmt(total)} across {len(bills)} bill(s).\n"
                + ("\n".join(lines) if lines else "No open vendor bills.")
            ),
            "data": {
                "total_outstanding": str(total),
                "bills": [
                    {
                        "id": str(bill.id),
                        "number": bill.number,
                        "vendor": bill.vendor.name,
                        "balance_due": str(bill.balance_due),
                        "due_date": str(bill.due_date),
                    }
                    for bill in bills[:50]
                ],
            },
        }

    if "budget" in lowered:
        budgets = service.list_budgets(actor_id, organization_id)
        reports = [service.budget_report(actor_id, organization_id, b.id) for b in budgets]
        lines = [
            f"• {r['name']}: {_fmt(r['total_actual'])} of {_fmt(r['total_planned'])} used "
            f"({r['utilization']}%)"
            for r in reports
        ]
        return {
            "intent": "budgets",
            "status": "ok",
            "answer": (
                "Budget performance:\n"
                + ("\n".join(lines) if lines else "No budgets configured yet.")
            ),
            "data": {"budgets": reports},
        }

    if wants_report or not wants_create:
        summary = service.summary(actor_id, organization_id, str(month_start), str(today))
        alerts = summary.get("alerts") or []
        answer = (
            f"Financial summary for {summary['period']['start']} to {summary['period']['end']}:\n"
            f"• Income: {_fmt(summary['total_income'])} {summary['currency']}\n"
            f"• Expenses: {_fmt(summary['total_expenses'])} {summary['currency']}\n"
            f"• Net profit: {_fmt(summary['net_profit'])} {summary['currency']}\n"
            f"• Cash position: {_fmt(summary['cash_balance'])} {summary['currency']}\n"
            f"• Receivables: {_fmt(summary['receivables'])} {summary['currency']}\n"
            f"• Payables: {_fmt(summary['payables'])} {summary['currency']}\n"
            f"• Budget utilisation: {summary['budget_utilization']}%"
        )
        if alerts:
            answer += "\n\nRisks:\n" + "\n".join(
                f"• {alert['title']}: {alert['message']}" for alert in alerts
            )
        return {"intent": "financial_summary", "status": "ok", "answer": answer, "data": summary}

    return {
        "intent": "unrecognized",
        "status": "needs_information",
        "answer": (
            'Tell me what you want to review or do - for example: "review this month\'s finances", '
            '"show overdue invoices", "prepare a budget", or "record a 500 rent expense".'
        ),
    }
