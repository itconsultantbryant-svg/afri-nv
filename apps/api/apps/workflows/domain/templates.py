"""Preconfigured workflow templates (spec §8).

Each template is an executable graph using only registered node types
(see ``node_types.NODE_TYPE_MAP``). Applying a template creates a *draft*
workflow in the organization — never an active one — so users can review,
edit config values (recipients, thresholds, schedules), test, and publish.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any


def _node(node_id: str, kind: str, subtype: str, label: str, x: int, y: int, config=None):
    return {
        "id": node_id,
        "type": kind,
        "position": {"x": x, "y": y},
        "data": {
            "kind": kind,
            "subtype": subtype,
            "label": label,
            "config": config or {},
        },
    }


def _edge(edge_id: str, source: str, target: str, branch: str | None = None):
    edge: dict[str, Any] = {"id": edge_id, "source": source, "target": target}
    if branch:
        edge["sourceHandle"] = branch
        edge["data"] = {"branch": branch}
    return edge


def _graph(nodes, edges):
    return {"nodes": nodes, "edges": edges}


TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "employee_onboarding",
        "name": "Employee onboarding",
        "category": "HR",
        "description": "When started for a new hire, create the onboarding checklist task and notify them.",
        "definition": _graph(
            [
                _node("trigger-1", "trigger", "manual", "Start onboarding", 60, 120),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "Create onboarding checklist",
                    340,
                    120,
                    {
                        "title": "Complete onboarding for {{input.employee_name}}",
                        "description": "Profile, contracts, accounts, equipment and introductions.",
                        "priority": "normal",
                    },
                ),
                _node(
                    "notify-1",
                    "action",
                    "notify",
                    "Notify HR",
                    620,
                    120,
                    {
                        "title": "Onboarding started",
                        "message": "Onboarding checklist created for {{input.employee_name}}.",
                        "link": "/hr",
                    },
                ),
            ],
            [_edge("e1", "trigger-1", "task-1"), _edge("e2", "task-1", "notify-1")],
        ),
    },
    {
        "id": "invoice_approval",
        "name": "Invoice approval escalation",
        "category": "Finance",
        "description": "Invoices above $500 are escalated to Finance for approval.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "record_created",
                    "Invoice created",
                    60,
                    120,
                    {"model": "invoice"},
                ),
                _node(
                    "filter-1",
                    "condition",
                    "filter",
                    "Amount above $500?",
                    330,
                    120,
                    {"field": "input.amount", "operator": ">", "value": "500"},
                ),
                _node(
                    "notify-1",
                    "action",
                    "notify",
                    "Notify Finance",
                    610,
                    120,
                    {
                        "title": "Invoice needs approval",
                        "message": "Invoice {{input.number}} above $500 is waiting for Finance approval.",
                        "link": "/invoices",
                    },
                ),
            ],
            [_edge("e1", "trigger-1", "filter-1"), _edge("e2", "filter-1", "notify-1", "true")],
        ),
    },
    {
        "id": "expense_management",
        "name": "Expense over $200 → department head",
        "category": "Finance",
        "description": "Expenses above $200 notify the department head for approval.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "record_created",
                    "Expense submitted",
                    60,
                    120,
                    {"model": "expense"},
                ),
                _node(
                    "filter-1",
                    "condition",
                    "filter",
                    "Amount above $200?",
                    330,
                    120,
                    {"field": "input.amount", "operator": ">", "value": "200"},
                ),
                _node(
                    "notify-1",
                    "action",
                    "notify",
                    "Notify department head",
                    610,
                    120,
                    {
                        "title": "Expense approval needed",
                        "message": "Expense {{input.description}} ({{input.amount}}) needs department-head approval.",
                        "link": "/approvals",
                    },
                ),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "Create finance review task",
                    890,
                    120,
                    {
                        "title": "Review expense {{input.description}}",
                        "description": "Verify receipts and budget before release.",
                        "priority": "normal",
                    },
                ),
            ],
            [
                _edge("e1", "trigger-1", "filter-1"),
                _edge("e2", "filter-1", "notify-1", "true"),
                _edge("e3", "notify-1", "task-1"),
            ],
        ),
    },
    {
        "id": "customer_followups",
        "name": "Customer follow-ups (weekly)",
        "category": "CRM",
        "description": "Every Monday, AI drafts the week's customer follow-up actions and creates a task.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "schedule",
                    "Weekly schedule",
                    60,
                    120,
                    {"cron": "0 9 * * 1"},
                ),
                _node(
                    "ai-1",
                    "action",
                    "ai_generate",
                    "Draft follow-up plan",
                    340,
                    120,
                    {
                        "prompt": (
                            "Based on the workflow input, list this week's customer follow-up "
                            "actions using only real records in context. If no records are "
                            "present, say that follow-ups need live CRM data."
                        )
                    },
                ),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "Create follow-up task",
                    620,
                    120,
                    {
                        "title": "Customer follow-ups this week",
                        "description": "{{nodes.ai-1.text}}",
                        "priority": "normal",
                    },
                ),
            ],
            [_edge("e1", "trigger-1", "ai-1"), _edge("e2", "ai-1", "task-1")],
        ),
    },
    {
        "id": "payment_reminders",
        "name": "Payment reminders",
        "category": "Finance",
        "description": "Daily reminder email draft — goes through human approval before anything is sent.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "schedule",
                    "Daily schedule",
                    60,
                    120,
                    {"cron": "0 8 * * *"},
                ),
                _node(
                    "ai-1",
                    "action",
                    "ai_generate",
                    "Draft reminder",
                    340,
                    120,
                    {
                        "prompt": (
                            "Draft a polite payment reminder for overdue invoices using only "
                            "real records in context. Never promise discounts or waive fees."
                        )
                    },
                ),
                _node(
                    "email-1",
                    "action",
                    "send_email",
                    "Queue email for approval",
                    620,
                    120,
                    {
                        "to": "{{input.customer_email}}",
                        "subject": "Payment reminder — please review your outstanding balance",
                        "body": "{{nodes.ai-1.text}}",
                    },
                ),
            ],
            [_edge("e1", "trigger-1", "ai-1"), _edge("e2", "ai-1", "email-1")],
        ),
    },
    {
        "id": "project_reporting",
        "name": "Project reporting",
        "category": "Projects",
        "description": "Monthly on the 1st: AI drafts a project progress summary and files a review task.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "schedule",
                    "Monthly schedule",
                    60,
                    120,
                    {"cron": "0 8 1 * *"},
                ),
                _node(
                    "ai-1",
                    "action",
                    "ai_generate",
                    "Draft progress summary",
                    340,
                    120,
                    {
                        "prompt": (
                            "Summarize project progress from the records in context: milestone "
                            "status, overdue tasks, and risks. State assumptions clearly."
                        )
                    },
                ),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "File review task",
                    620,
                    120,
                    {
                        "title": "Monthly project report — review",
                        "description": "{{nodes.ai-1.text}}",
                        "priority": "normal",
                    },
                ),
            ],
            [_edge("e1", "trigger-1", "ai-1"), _edge("e2", "ai-1", "task-1")],
        ),
    },
    {
        "id": "meeting_preparation",
        "name": "Meeting preparation",
        "category": "Productivity",
        "description": "When started, AI prepares an agenda pack and creates a preparation task.",
        "definition": _graph(
            [
                _node("trigger-1", "trigger", "manual", "Prepare meeting", 60, 120),
                _node(
                    "ai-1",
                    "action",
                    "ai_generate",
                    "Draft agenda",
                    340,
                    120,
                    {
                        "prompt": (
                            "Prepare a meeting agenda pack from the input: objectives, key "
                            "decisions needed, open action items, and pre-reads. Use only "
                            "information in context."
                        )
                    },
                ),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "Create prep task",
                    620,
                    120,
                    {
                        "title": "Meeting pack: {{input.title}}",
                        "description": "{{nodes.ai-1.text}}",
                        "priority": "normal",
                    },
                ),
                _node(
                    "notify-1",
                    "action",
                    "notify",
                    "Notify organizer",
                    890,
                    120,
                    {
                        "title": "Meeting pack ready",
                        "message": "Agenda draft and prep task were created for {{input.title}}.",
                        "link": "/meetings",
                    },
                ),
            ],
            [
                _edge("e1", "trigger-1", "ai-1"),
                _edge("e2", "ai-1", "task-1"),
                _edge("e3", "task-1", "notify-1"),
            ],
        ),
    },
    {
        "id": "procurement",
        "name": "Procurement queue",
        "category": "Procurement",
        "description": "New purchase requests notify the procurement officer and create a review task.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "record_created",
                    "Purchase request created",
                    60,
                    120,
                    {"model": "purchase_request"},
                ),
                _node(
                    "notify-1",
                    "action",
                    "notify",
                    "Notify procurement",
                    340,
                    120,
                    {
                        "title": "Purchase request submitted",
                        "message": "{{input.title}} ({{input.quantity}} x {{input.estimated_unit_cost}}) awaits review.",
                        "link": "/procurement",
                    },
                ),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "Create review task",
                    620,
                    120,
                    {
                        "title": "Review purchase request {{input.title}}",
                        "description": "Compare vendors and budget availability before approval.",
                        "priority": "normal",
                    },
                ),
            ],
            [_edge("e1", "trigger-1", "notify-1"), _edge("e2", "notify-1", "task-1")],
        ),
    },
    {
        "id": "leave_management",
        "name": "Leave request routing",
        "category": "HR",
        "description": "New leave requests notify HR and create a coverage-check task.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "record_created",
                    "Leave requested",
                    60,
                    120,
                    {"model": "leave_request"},
                ),
                _node(
                    "notify-1",
                    "action",
                    "notify",
                    "Notify HR",
                    340,
                    120,
                    {
                        "title": "Leave request to review",
                        "message": "{{input.employee_name}} requested leave — review in Approvals.",
                        "link": "/approvals",
                    },
                ),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "Check leave coverage",
                    620,
                    120,
                    {
                        "title": "Check coverage for {{input.employee_name}} leave",
                        "description": "Confirm handover and project coverage before approval.",
                        "priority": "low",
                    },
                ),
            ],
            [_edge("e1", "trigger-1", "notify-1"), _edge("e2", "notify-1", "task-1")],
        ),
    },
    {
        "id": "monthly_financial_reporting",
        "name": "Monthly financial reporting",
        "category": "Finance",
        "description": "On the 1st: AI drafts the monthly finance summary, files a manager review task, and notifies Finance.",
        "definition": _graph(
            [
                _node(
                    "trigger-1",
                    "trigger",
                    "schedule",
                    "Monthly schedule",
                    60,
                    120,
                    {"cron": "0 7 1 * *"},
                ),
                _node(
                    "ai-1",
                    "action",
                    "ai_generate",
                    "Draft finance summary",
                    340,
                    120,
                    {
                        "prompt": (
                            "Prepare a monthly financial summary from the records in context: "
                            "income, expenditure, budget utilization, and outstanding invoices. "
                            "Cite figures to records and state assumptions."
                        )
                    },
                ),
                _node(
                    "task-1",
                    "action",
                    "create_task",
                    "Manager review task",
                    620,
                    120,
                    {
                        "title": "Review monthly financial report",
                        "description": "{{nodes.ai-1.text}}",
                        "priority": "high",
                    },
                ),
                _node(
                    "notify-1",
                    "action",
                    "notify",
                    "Notify Finance",
                    890,
                    120,
                    {
                        "title": "Monthly finance draft ready",
                        "message": "The monthly financial summary draft and review task were created.",
                        "link": "/finance",
                    },
                ),
            ],
            [
                _edge("e1", "trigger-1", "ai-1"),
                _edge("e2", "ai-1", "task-1"),
                _edge("e3", "task-1", "notify-1"),
            ],
        ),
    },
]


def list_templates() -> list[dict[str, Any]]:
    """Catalog entries without definitions (for listing)."""
    return [
        {
            "id": t["id"],
            "name": t["name"],
            "category": t["category"],
            "description": t["description"],
            "step_count": len(t["definition"]["nodes"]),
        }
        for t in TEMPLATES
    ]


def get_template(template_id: str) -> dict[str, Any] | None:
    for template in TEMPLATES:
        if template["id"] == template_id:
            return deepcopy(template)
    return None
