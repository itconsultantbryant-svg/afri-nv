"""Actionable insights for the proactive AI assistant.

Every item is derived from real records in the workspace (never sample data)
and links to the page where the user can act on it.
"""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from django.utils import timezone

SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}

OPEN_TASK_STATUSES = ("completed", "cancelled")


def _add(
    items: list[dict],
    item_id: str,
    title: str,
    message: str,
    href: str,
    *,
    severity: str = "info",
    action: str = "Open",
) -> None:
    items.append(
        {
            "id": item_id,
            "title": title,
            "message": message,
            "href": href,
            "section": href.strip("/").split("/")[0] or "dashboard",
            "severity": severity,
            "action": action,
        }
    )


def build_action_insights(organization_id: UUID | str) -> dict:
    from apps.organizations.infrastructure.models import Organization

    now = timezone.now()
    org = Organization.objects.filter(pk=organization_id).first()
    items: list[dict] = []
    if org is None:
        return {"generated_at": now.isoformat(), "items": []}

    # 1. Business profile completeness
    missing = [
        label
        for label, value in (
            ("description", org.description),
            ("industry", org.industry),
            ("website", org.website),
        )
        if not (value or "").strip()
    ]
    if missing or not (org.business_context or {}):
        _add(
            items,
            "profile",
            "Finish your business profile",
            "Add your industry, services, and target customers so every AI answer fits your business.",
            "/settings",
            severity="warning",
            action="Complete profile",
        )

    # 2. Company knowledge
    from apps.knowledge.infrastructure.models import KnowledgeDocument

    if not KnowledgeDocument.objects.filter(
        organization_id=organization_id, status=KnowledgeDocument.Status.READY
    ).exists():
        _add(
            items,
            "knowledge",
            "Give the AI your company knowledge",
            "Upload policies, price lists, or SOPs so answers are grounded in your real process.",
            "/knowledge",
            severity="warning",
            action="Upload documents",
        )

    # 3. AI workforce and tasks
    from apps.agents.infrastructure.models import Agent, AgentTask, Goal

    if not Agent.objects.filter(organization_id=organization_id, is_active=True).exists():
        _add(
            items,
            "employees",
            "Hire your first AI employee",
            "Delegate finance, sales, or support work to a role-based AI teammate.",
            "/ai-employees",
            action="Hire an employee",
        )
    overdue = (
        AgentTask.objects.filter(organization_id=organization_id, deadline__lt=now)
        .exclude(status__in=OPEN_TASK_STATUSES)
        .count()
    )
    if overdue:
        _add(
            items,
            "tasks-overdue",
            f"{overdue} overdue AI task{'s' if overdue != 1 else ''}",
            "Review what slipped and reassign or reschedule it before it blocks a goal.",
            "/ai-employees",
            severity="critical",
            action="Review tasks",
        )
    unassigned = (
        AgentTask.objects.filter(organization_id=organization_id, agent__isnull=True)
        .exclude(status__in=OPEN_TASK_STATUSES)
        .count()
    )
    if unassigned:
        _add(
            items,
            "tasks-unassigned",
            f"{unassigned} task{'s' if unassigned != 1 else ''} without an owner",
            "Assign them to an AI employee or a staff member so they actually get done.",
            "/ai-employees",
            severity="warning",
            action="Assign tasks",
        )

    # 4. Goals at risk
    at_risk = Goal.objects.filter(
        organization_id=organization_id,
        status__in=[Goal.Status.AT_RISK, Goal.Status.BEHIND],
    ).count()
    if at_risk:
        _add(
            items,
            "goals-at-risk",
            f"{at_risk} goal{'s' if at_risk != 1 else ''} at risk",
            "Check the blockers and ask an AI employee to propose the next step.",
            "/goals",
            severity="warning",
            action="Review goals",
        )

    # 5. Finance approvals and overdue invoices
    from apps.finance.infrastructure.models import ApprovalRequest, Invoice as FinanceInvoice

    pending = ApprovalRequest.objects.filter(
        organization_id=organization_id, status=ApprovalRequest.Status.PENDING
    ).count()
    if pending:
        _add(
            items,
            "approvals",
            f"{pending} payment approval{'s' if pending != 1 else ''} waiting",
            "Sensitive finance actions need your sign-off before they can proceed.",
            "/approvals",
            severity="critical",
            action="Review approvals",
        )
    overdue_invoices = FinanceInvoice.objects.filter(
        organization_id=organization_id,
        due_date__lt=now.date(),
        status__in=[
            FinanceInvoice.Status.SENT,
            FinanceInvoice.Status.OVERDUE,
            FinanceInvoice.Status.PARTIAL,
        ],
    ).count()
    if overdue_invoices:
        _add(
            items,
            "invoices-overdue",
            f"{overdue_invoices} overdue invoice{'s' if overdue_invoices != 1 else ''}",
            "Send a reminder or follow up so the cash actually arrives.",
            "/invoices",
            severity="warning",
            action="Open invoices",
        )

    # 6. Clients and revenue
    from apps.crm.infrastructure.models import Contact

    if not Contact.objects.filter(organization_id=organization_id).exists():
        _add(
            items,
            "crm",
            "Add your first client",
            "Clients unlock calls, feedback, deals, and AI follow-up suggestions.",
            "/crm",
            action="Add a client",
        )
    from apps.finance.infrastructure.models import Income

    month_start = now.date().replace(day=1)
    if not Income.objects.filter(
        organization_id=organization_id, received_on__gte=month_start
    ).exists():
        _add(
            items,
            "finance-income",
            "No income recorded this month",
            "Record payments as they arrive so your P&L, budgets, and goals stay accurate.",
            "/finance",
            action="Record income",
        )

    # 7. Subscription / trial
    from apps.billing.infrastructure.models import Subscription

    sub = (
        Subscription.objects.filter(organization_id=organization_id)
        .exclude(status=Subscription.Status.CANCELLED)
        .order_by("-created_at")
        .first()
    )
    if sub is not None and sub.status == Subscription.Status.PAST_DUE:
        _add(
            items,
            "payment-due",
            "Your subscription payment needs attention",
            "Update your payment so AI employees, finance, and workflows keep running.",
            "/billing",
            severity="critical",
            action="Fix payment",
        )
    elif sub is not None and sub.trial_end and now < sub.trial_end <= now + timedelta(days=7):
        days = max(1, (sub.trial_end - now).days + 1)
        _add(
            items,
            "trial-ending",
            f"Your trial ends in {days} day{'s' if days != 1 else ''}",
            "Choose a plan to keep AI employees and your finance workspace running.",
            "/billing",
            severity="warning",
            action="Choose a plan",
        )

    items.sort(key=lambda item: SEVERITY_ORDER.get(item["severity"], 3))
    return {"generated_at": now.isoformat(), "items": items}
