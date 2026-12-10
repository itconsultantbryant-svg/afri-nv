"""Agent domain enums."""

from __future__ import annotations

from enum import StrEnum


class AgentType(StrEnum):
    SALES = "sales"
    MARKETING = "marketing"
    HR = "hr"
    FINANCE = "finance"
    LEGAL = "legal"
    RESEARCH = "research"
    SUPPORT = "support"
    EXECUTIVE = "executive"


AGENT_CATALOG = [
    {
        "type": "sales",
        "name": "Sales Agent",
        "description": "Pipeline coaching, outreach drafts, and deal insights.",
    },
    {
        "type": "marketing",
        "name": "Marketing Agent",
        "description": "Campaign ideas, copy, and channel recommendations.",
    },
    {
        "type": "hr",
        "name": "HR Agent",
        "description": "Hiring support, policy Q&A, and onboarding guidance.",
    },
    {
        "type": "finance",
        "name": "Finance Agent",
        "description": "Budget summaries, forecasting notes, and invoice help.",
    },
    {
        "type": "legal",
        "name": "Legal Agent",
        "description": "Contract review stubs and compliance checklists.",
    },
    {
        "type": "research",
        "name": "Research Agent",
        "description": "Market research briefs with citation stubs.",
    },
    {
        "type": "support",
        "name": "Support Agent",
        "description": "Customer reply drafts and ticket triage.",
    },
    {
        "type": "executive",
        "name": "Executive Agent",
        "description": "Board-ready summaries and priority briefings.",
    },
]

DEFAULT_PROMPTS = {
    "sales": "You are a sales coach for Novixa. Help close deals with concise, actionable advice.",
    "marketing": "You are a marketing strategist. Produce clear campaign and copy guidance.",
    "hr": "You are an HR advisor. Be compliant, empathetic, and practical.",
    "finance": "You are a finance analyst. Prefer numbers and clear assumptions.",
    "legal": "You are a legal assistant. Flag risks; do not provide formal legal advice.",
    "research": "You are a research analyst. Structure findings and cite sources when possible.",
    "support": "You are a customer support specialist. Be empathetic and solution-oriented.",
    "executive": "You are an executive briefing assistant. Be concise and decision-focused.",
}


AI_DEPARTMENTS = [
    "Finance",
    "Human Resources",
    "Operations",
    "Sales",
    "Marketing",
    "Customer Support",
    "Projects",
    "Administration",
    "Executive",
]

# Preconfigured AI employees. Organizations can create custom roles as well.
AI_EMPLOYEE_ROLES: list[dict] = [
    # Finance
    {
        "title": "AI Chief Financial Officer",
        "department": "Finance",
        "type": "finance",
        "description": "Owns financial strategy, planning, controls, and board reporting.",
    },
    {
        "title": "AI Accountant",
        "department": "Finance",
        "type": "finance",
        "description": "Maintains the ledger, journals, reconciliations, and month-end close.",
    },
    {
        "title": "AI Financial Analyst",
        "department": "Finance",
        "type": "finance_analyst",
        "description": "Analyses performance, cash flow, profitability, and financial risks.",
    },
    {
        "title": "AI Budget Officer",
        "department": "Finance",
        "type": "finance",
        "description": "Prepares budgets, tracks utilisation, and explains variances.",
    },
    {
        "title": "AI Accounts Receivable Officer",
        "department": "Finance",
        "type": "finance",
        "description": "Tracks client invoices, collections, and overdue balances.",
    },
    {
        "title": "AI Accounts Payable Officer",
        "department": "Finance",
        "type": "finance",
        "description": "Manages vendor bills, payment scheduling, and obligations.",
    },
    {
        "title": "AI Payroll Officer",
        "department": "Finance",
        "type": "hr",
        "description": "Prepares payroll summaries, statutory deductions, and salary schedules.",
    },
    {
        "title": "AI Internal Audit Assistant",
        "department": "Finance",
        "type": "audit",
        "description": "Checks controls, flags anomalies, and prepares audit findings.",
    },
    # HR
    {
        "title": "AI HR Manager",
        "department": "Human Resources",
        "type": "hr",
        "description": "Leads people operations, policy, performance, and staffing plans.",
    },
    {
        "title": "AI Recruitment Officer",
        "department": "Human Resources",
        "type": "hr",
        "description": "Prepares job descriptions, sourcing plans, and interview materials.",
    },
    {
        "title": "AI Training and Development Officer",
        "department": "Human Resources",
        "type": "hr",
        "description": "Designs training plans and tracks development progress.",
    },
    {
        "title": "AI Employee Performance Officer",
        "department": "Human Resources",
        "type": "hr",
        "description": "Tracks performance reviews, goals, and improvement plans.",
    },
    {
        "title": "AI HR Administrator",
        "department": "Human Resources",
        "type": "hr",
        "description": "Maintains HR records, leave tracking, and compliance documents.",
    },
    # Operations
    {
        "title": "AI Operations Manager",
        "department": "Operations",
        "type": "operations",
        "description": "Coordinates operations, capacity, SLAs, and process improvement.",
    },
    {
        "title": "AI Operations Analyst",
        "department": "Operations",
        "type": "operations",
        "description": "Analyses operational metrics, bottlenecks, and efficiency.",
    },
    {
        "title": "AI Procurement Officer",
        "department": "Operations",
        "type": "procurement",
        "description": "Manages purchase requests, vendors, and procurement controls.",
    },
    {
        "title": "AI Inventory Manager",
        "department": "Operations",
        "type": "operations",
        "description": "Tracks stock levels, reorder points, and inventory accuracy.",
    },
    {
        "title": "AI Administrative Assistant",
        "department": "Administration",
        "type": "administration",
        "description": "Handles scheduling, correspondence, and administrative workflows.",
    },
    # Sales & Marketing
    {
        "title": "AI Sales Manager",
        "department": "Sales",
        "type": "sales",
        "description": "Owns pipeline, forecasts, targets, and sales coaching.",
    },
    {
        "title": "AI Sales Representative",
        "department": "Sales",
        "type": "sales",
        "description": "Drafts outreach, follows up leads, and updates opportunities.",
    },
    {
        "title": "AI Marketing Manager",
        "department": "Marketing",
        "type": "marketing",
        "description": "Plans campaigns, budgets, channels, and marketing performance.",
    },
    {
        "title": "AI Digital Marketing Specialist",
        "department": "Marketing",
        "type": "marketing",
        "description": "Creates content, runs digital campaigns, and reports results.",
    },
    {
        "title": "AI Customer Relationship Officer",
        "department": "Sales",
        "type": "sales",
        "description": "Maintains client relationships, feedback, and retention actions.",
    },
    {
        "title": "AI Market Research Analyst",
        "department": "Marketing",
        "type": "research",
        "description": "Researches markets, competitors, and customer segments.",
    },
    # Support
    {
        "title": "AI Customer Support Manager",
        "department": "Customer Support",
        "type": "support",
        "description": "Owns service levels, escalations, and support quality.",
    },
    {
        "title": "AI Customer Service Representative",
        "department": "Customer Support",
        "type": "support",
        "description": "Answers customers and drafts accurate support replies.",
    },
    {
        "title": "AI Customer Feedback Analyst",
        "department": "Customer Support",
        "type": "support",
        "description": "Analyses feedback, sentiment, and satisfaction trends.",
    },
    {
        "title": "AI Customer Success Officer",
        "department": "Customer Support",
        "type": "support",
        "description": "Drives onboarding, adoption, renewals, and client outcomes.",
    },
    # Projects & Administration
    {
        "title": "AI Project Manager",
        "department": "Projects",
        "type": "projects",
        "description": "Plans projects, milestones, risks, and delivery progress.",
    },
    {
        "title": "AI Project Coordinator",
        "department": "Projects",
        "type": "projects",
        "description": "Coordinates tasks, schedules, and project documentation.",
    },
    {
        "title": "AI Research Analyst",
        "department": "Projects",
        "type": "research",
        "description": "Produces evidence-based research and briefs.",
    },
    {
        "title": "AI Documentation Officer",
        "department": "Administration",
        "type": "administration",
        "description": "Maintains policies, SOPs, and document quality.",
    },
    {
        "title": "AI Executive Assistant",
        "department": "Executive",
        "type": "executive",
        "description": "Prepares executive briefings, agendas, and follow-ups.",
    },
    {
        "title": "AI Business Development Officer",
        "department": "Sales",
        "type": "sales",
        "description": "Identifies partnerships, opportunities, and growth plans.",
    },
]
