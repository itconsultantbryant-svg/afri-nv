"""Default chart of accounts and category → account mappings."""

from __future__ import annotations

from decimal import Decimal

DEFAULT_ACCOUNTS: list[dict] = [
    # Assets
    {
        "code": "1000",
        "name": "Cash on Hand",
        "type": "asset",
        "subtype": "current",
        "is_cash": True,
    },
    {"code": "1010", "name": "Bank", "type": "asset", "subtype": "current", "is_cash": True},
    {"code": "1100", "name": "Accounts Receivable", "type": "asset", "subtype": "current"},
    {"code": "1200", "name": "Prepaid Expenses", "type": "asset", "subtype": "current"},
    {"code": "1500", "name": "Fixed Assets", "type": "asset", "subtype": "non_current"},
    # Liabilities
    {"code": "2000", "name": "Accounts Payable", "type": "liability", "subtype": "current"},
    {"code": "2100", "name": "Accrued Liabilities", "type": "liability", "subtype": "current"},
    {"code": "2200", "name": "Tax Payable", "type": "liability", "subtype": "current"},
    # Equity
    {"code": "3000", "name": "Owner's Equity", "type": "equity", "subtype": "equity"},
    {"code": "3100", "name": "Retained Earnings", "type": "equity", "subtype": "equity"},
    # Revenue
    {"code": "4000", "name": "Sales Revenue", "type": "revenue", "subtype": "operating"},
    {"code": "4100", "name": "Service Revenue", "type": "revenue", "subtype": "operating"},
    {"code": "4200", "name": "Grants and Donations", "type": "revenue", "subtype": "other"},
    {"code": "4300", "name": "Other Income", "type": "revenue", "subtype": "other"},
    # Expenses
    {"code": "5000", "name": "Salaries and Wages", "type": "expense", "subtype": "operating"},
    {"code": "5010", "name": "Office Rent", "type": "expense", "subtype": "operating"},
    {"code": "5020", "name": "Utilities", "type": "expense", "subtype": "operating"},
    {
        "code": "5030",
        "name": "Internet and Communication",
        "type": "expense",
        "subtype": "operating",
    },
    {"code": "5040", "name": "Transportation", "type": "expense", "subtype": "operating"},
    {"code": "5050", "name": "Fuel", "type": "expense", "subtype": "operating"},
    {
        "code": "5060",
        "name": "Marketing and Advertising",
        "type": "expense",
        "subtype": "operating",
    },
    {"code": "5070", "name": "Software Subscriptions", "type": "expense", "subtype": "operating"},
    {"code": "5080", "name": "Equipment", "type": "expense", "subtype": "capital"},
    {"code": "5090", "name": "Office Supplies", "type": "expense", "subtype": "operating"},
    {
        "code": "5100",
        "name": "Travel and Accommodation",
        "type": "expense",
        "subtype": "operating",
    },
    {"code": "5110", "name": "Professional Services", "type": "expense", "subtype": "operating"},
    {"code": "5120", "name": "Maintenance", "type": "expense", "subtype": "operating"},
    {
        "code": "5130",
        "name": "Taxes and Statutory Payments",
        "type": "expense",
        "subtype": "operating",
    },
    {"code": "5140", "name": "Project Expenses", "type": "expense", "subtype": "project"},
    {"code": "5150", "name": "Operational Expenses", "type": "expense", "subtype": "operating"},
    {"code": "5900", "name": "Miscellaneous Expenses", "type": "expense", "subtype": "other"},
]

INCOME_CATEGORY_ACCOUNTS: dict[str, str] = {
    "client_payment": "4000",
    "product_sales": "4000",
    "service_revenue": "4100",
    "subscription_revenue": "4000",
    "contract_payment": "4000",
    "project_payment": "4100",
    "grant_donation": "4200",
    "investment_income": "4300",
    "interest_income": "4300",
    "other_income": "4300",
}

EXPENSE_CATEGORY_ACCOUNTS: dict[str, str] = {
    "salaries": "5000",
    "rent": "5010",
    "utilities": "5020",
    "internet": "5030",
    "transportation": "5040",
    "fuel": "5050",
    "marketing": "5060",
    "software": "5070",
    "equipment": "5080",
    "office_supplies": "5090",
    "travel": "5100",
    "professional_services": "5110",
    "maintenance": "5120",
    "taxes": "5130",
    "project": "5140",
    "operational": "5150",
    "miscellaneous": "5900",
}

INCOME_CATEGORIES = [
    "client_payment",
    "product_sales",
    "service_revenue",
    "subscription_revenue",
    "contract_payment",
    "project_payment",
    "grant_donation",
    "investment_income",
    "interest_income",
    "other_income",
]

EXPENSE_CATEGORIES = list(EXPENSE_CATEGORY_ACCOUNTS.keys())

PAYMENT_METHODS = ["cash", "bank_transfer", "card", "mobile_money", "cheque", "other"]

ZERO = Decimal("0.00")
