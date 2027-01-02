"""Financial management ORM models.

All records are organization-scoped. Monetary values use ``Decimal`` fields
(18, 2) — never floats — and every posted transaction is backed by a balanced
journal entry.
"""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel

MONEY = {"max_digits": 18, "decimal_places": 2, "default": Decimal("0.00")}


class FinancialPeriod(BaseModel):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_periods"
    )
    name = models.CharField(max_length=128)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="closed_financial_periods",
    )

    class Meta:
        db_table = "finance_period"
        ordering = ("-start_date",)
        unique_together = ("organization", "name")
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return f"{self.name} ({self.start_date} → {self.end_date})"


class Account(BaseModel):
    class Type(models.TextChoices):
        ASSET = "asset", "Asset"
        LIABILITY = "liability", "Liability"
        EQUITY = "equity", "Equity"
        REVENUE = "revenue", "Revenue"
        EXPENSE = "expense", "Expense"

    class NormalBalance(models.TextChoices):
        DEBIT = "debit", "Debit"
        CREDIT = "credit", "Credit"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_accounts"
    )
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=16, choices=Type.choices, db_index=True)
    subtype = models.CharField(max_length=64, blank=True, default="")
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children"
    )
    currency = models.CharField(max_length=8, blank=True, default="")
    description = models.TextField(blank=True, default="")
    is_cash = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "finance_account"
        ordering = ("code",)
        unique_together = ("organization", "code")
        indexes = [models.Index(fields=["organization", "type", "is_active"])]

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"

    @property
    def normal_balance(self) -> str:
        if self.type in {self.Type.ASSET, self.Type.EXPENSE}:
            return self.NormalBalance.DEBIT
        return self.NormalBalance.CREDIT


class JournalEntry(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        POSTED = "posted", "Posted"
        REVERSED = "reversed", "Reversed"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="journal_entries"
    )
    period = models.ForeignKey(
        FinancialPeriod,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="journal_entries",
    )
    entry_no = models.CharField(max_length=32)
    date = models.DateField(db_index=True)
    memo = models.CharField(max_length=255, blank=True, default="")
    reference = models.CharField(max_length=128, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    source_type = models.CharField(max_length=48, blank=True, default="")
    source_id = models.UUIDField(null=True, blank=True)
    reversal_of = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="reversals"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_journal_entries",
    )
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posted_journal_entries",
    )
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_journal_entry"
        ordering = ("-date", "-created_at")
        unique_together = ("organization", "entry_no")
        indexes = [
            models.Index(fields=["organization", "status", "date"]),
            models.Index(fields=["organization", "source_type", "source_id"]),
        ]

    def __str__(self) -> str:
        return f"{self.entry_no} ({self.date})"

    @property
    def total_debit(self) -> Decimal:
        return sum((line.debit for line in self.lines.all()), Decimal("0.00"))

    @property
    def total_credit(self) -> Decimal:
        return sum((line.credit for line in self.lines.all()), Decimal("0.00"))

    @property
    def is_balanced(self) -> bool:
        return self.total_debit == self.total_credit


class JournalLine(BaseModel):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="journal_lines")
    description = models.CharField(max_length=255, blank=True, default="")
    debit = models.DecimalField(**MONEY)
    credit = models.DecimalField(**MONEY)
    department = models.CharField(max_length=128, blank=True, default="")
    project = models.CharField(max_length=128, blank=True, default="")

    class Meta:
        db_table = "finance_journal_line"
        ordering = ("created_at",)
        indexes = [models.Index(fields=["account", "entry"])]

    def __str__(self) -> str:
        return f"{self.account.code} D={self.debit} C={self.credit}"


class Income(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        VOID = "void", "Void"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_income"
    )
    reference = models.CharField(max_length=64)
    category = models.CharField(max_length=64, db_index=True)
    contact = models.ForeignKey(
        "crm.Contact",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_income",
    )
    payer_name = models.CharField(max_length=255, blank=True, default="")
    description = models.TextField(blank=True, default="")
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    payment_method = models.CharField(max_length=32, blank=True, default="bank_transfer")
    received_on = models.DateField(db_index=True)
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="income_records",
    )
    invoice = models.ForeignKey(
        "finance.Invoice",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="income_records",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    support_document = models.FileField(upload_to="finance/income/", null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    is_recurring = models.BooleanField(default=False)
    recurrence = models.CharField(max_length=32, blank=True, default="")
    next_due_date = models.DateField(null=True, blank=True)
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="income_records",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_income_records",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_income_records",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "finance_income"
        ordering = ("-received_on", "-created_at")
        unique_together = ("organization", "reference")
        indexes = [
            models.Index(fields=["organization", "status", "received_on"]),
            models.Index(fields=["organization", "category"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference} {self.amount} {self.currency}"


class Expense(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        VOID = "void", "Void"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_expenses"
    )
    reference = models.CharField(max_length=64)
    category = models.CharField(max_length=64, db_index=True)
    description = models.TextField(blank=True, default="")
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    payment_method = models.CharField(max_length=32, blank=True, default="bank_transfer")
    paid_on = models.DateField(db_index=True)
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="expense_records",
    )
    vendor = models.ForeignKey(
        "finance.Vendor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    recipient = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    support_document = models.FileField(upload_to="finance/expenses/", null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    is_recurring = models.BooleanField(default=False)
    recurrence = models.CharField(max_length=32, blank=True, default="")
    next_due_date = models.DateField(null=True, blank=True)
    reimbursable = models.BooleanField(default=False)
    reimbursed_at = models.DateTimeField(null=True, blank=True)
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expense_records",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_expense_records",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_expense_records",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "finance_expense"
        ordering = ("-paid_on", "-created_at")
        unique_together = ("organization", "reference")
        indexes = [
            models.Index(fields=["organization", "status", "paid_on"]),
            models.Index(fields=["organization", "category"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference} {self.amount} {self.currency}"


class Budget(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        ACTIVE = "active", "Active"
        CLOSED = "closed", "Closed"

    class Scope(models.TextChoices):
        ORGANIZATION = "organization", "Organization"
        DEPARTMENT = "department", "Department"
        PROJECT = "project", "Project"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_budgets"
    )
    name = models.CharField(max_length=255)
    fiscal_year = models.PositiveIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()
    scope = models.CharField(max_length=16, choices=Scope.choices, default=Scope.ORGANIZATION)
    department = models.CharField(max_length=128, blank=True, default="")
    project = models.CharField(max_length=128, blank=True, default="")
    currency = models.CharField(max_length=8, default="USD")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_budgets",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_budgets",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_budget"
        ordering = ("-start_date", "name")
        unique_together = ("organization", "name", "fiscal_year")
        indexes = [models.Index(fields=["organization", "status", "fiscal_year"])]

    def __str__(self) -> str:
        return f"{self.name} ({self.fiscal_year})"

    @property
    def total_planned(self) -> Decimal:
        return sum((line.planned_amount for line in self.lines.all()), Decimal("0.00"))


class BudgetLine(BaseModel):
    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(
        Account,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="budget_lines",
    )
    category = models.CharField(max_length=64, blank=True, default="")
    label = models.CharField(max_length=255)
    planned_amount = models.DecimalField(**MONEY)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "finance_budget_line"
        ordering = ("created_at",)

    def __str__(self) -> str:
        return f"{self.label}: {self.planned_amount}"


class Invoice(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SENT = "sent", "Sent"
        PARTIAL = "partial", "Partially paid"
        PAID = "paid", "Paid"
        OVERDUE = "overdue", "Overdue"
        VOID = "void", "Void"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_invoices"
    )
    number = models.CharField(max_length=64)
    contact = models.ForeignKey(
        "crm.Contact",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_invoices",
    )
    client_name = models.CharField(max_length=255, blank=True, default="")
    issue_date = models.DateField(db_index=True)
    due_date = models.DateField(db_index=True)
    currency = models.CharField(max_length=8, default="USD")
    subtotal = models.DecimalField(**MONEY)
    tax_amount = models.DecimalField(**MONEY)
    total = models.DecimalField(**MONEY)
    amount_paid = models.DecimalField(**MONEY)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_invoices",
    )
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issued_invoices",
    )
    is_deleted = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "finance_invoice"
        ordering = ("-issue_date", "-created_at")
        unique_together = ("organization", "number")
        indexes = [models.Index(fields=["organization", "status", "due_date"])]

    def __str__(self) -> str:
        return f"{self.number} {self.total} {self.currency}"

    @property
    def balance_due(self) -> Decimal:
        return (self.total or Decimal("0.00")) - (self.amount_paid or Decimal("0.00"))


class InvoiceItem(BaseModel):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal("1.000"))
    unit_price = models.DecimalField(**MONEY)
    tax_rate = models.DecimalField(max_digits=6, decimal_places=3, default=Decimal("0.000"))
    line_total = models.DecimalField(**MONEY)

    class Meta:
        db_table = "finance_invoice_item"
        ordering = ("created_at",)

    def __str__(self) -> str:
        return self.description


class Payment(BaseModel):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        BANK_TRANSFER = "bank_transfer", "Bank transfer"
        CARD = "card", "Card"
        MOBILE_MONEY = "mobile_money", "Mobile money"
        CHEQUE = "cheque", "Cheque"
        OTHER = "other", "Other"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_payments"
    )
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    method = models.CharField(max_length=32, choices=Method.choices, default=Method.BANK_TRANSFER)
    reference = models.CharField(max_length=128, blank=True, default="")
    received_on = models.DateField(db_index=True)
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoice_payments",
    )
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoice_payments",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_invoice_payments",
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "finance_payment"
        ordering = ("-received_on", "-created_at")

    def __str__(self) -> str:
        return f"{self.invoice_id}: {self.amount}"


class ExchangeRate(BaseModel):
    """Manual FX rate used for reporting conversions (explicit assumption)."""

    class Source(models.TextChoices):
        MANUAL = "manual", "Manual"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="exchange_rates",
    )
    base_currency = models.CharField(max_length=8)
    quote_currency = models.CharField(max_length=8)
    rate = models.DecimalField(max_digits=18, decimal_places=8)  # 1 quote = rate base
    effective_date = models.DateField(db_index=True)
    source = models.CharField(max_length=16, choices=Source.choices, default=Source.MANUAL)
    notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "finance_exchange_rate"
        ordering = ("-effective_date", "-created_at")
        indexes = [
            models.Index(
                fields=["organization", "base_currency", "quote_currency", "effective_date"]
            ),
        ]
        unique_together = (
            "organization",
            "base_currency",
            "quote_currency",
            "effective_date",
            "source",
        )

    def __str__(self) -> str:
        return f"{self.quote_currency}/{self.base_currency}={self.rate} ({self.effective_date})"


class Vendor(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_vendors"
    )
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=64, blank=True, default="")
    address = models.TextField(blank=True, default="")
    tax_id = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "finance_vendor"
        ordering = ("name",)
        indexes = [models.Index(fields=["organization", "name"])]

    def __str__(self) -> str:
        return self.name


class Bill(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        PARTIAL = "partial", "Partially paid"
        PAID = "paid", "Paid"
        OVERDUE = "overdue", "Overdue"
        VOID = "void", "Void"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_bills"
    )
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="bills")
    number = models.CharField(max_length=64)
    issue_date = models.DateField(db_index=True)
    due_date = models.DateField(db_index=True)
    currency = models.CharField(max_length=8, default="USD")
    subtotal = models.DecimalField(**MONEY)
    tax_amount = models.DecimalField(**MONEY)
    total = models.DecimalField(**MONEY)
    amount_paid = models.DecimalField(**MONEY)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_bills",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_bills",
    )
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="vendor_bills",
    )
    is_deleted = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "finance_bill"
        ordering = ("-due_date", "-created_at")
        unique_together = ("organization", "number")
        indexes = [models.Index(fields=["organization", "status", "due_date"])]

    def __str__(self) -> str:
        return f"{self.number} {self.total} {self.currency}"

    @property
    def balance_due(self) -> Decimal:
        return (self.total or Decimal("0.00")) - (self.amount_paid or Decimal("0.00"))


class BillPayment(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_bill_payments"
    )
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    method = models.CharField(
        max_length=32, choices=Payment.Method.choices, default=Payment.Method.BANK_TRANSFER
    )
    reference = models.CharField(max_length=128, blank=True, default="")
    paid_on = models.DateField(db_index=True)
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="bill_payments",
    )
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bill_payments",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_bill_payments",
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "finance_bill_payment"
        ordering = ("-paid_on", "-created_at")

    def __str__(self) -> str:
        return f"{self.bill_id}: {self.amount}"


class PettyCashAccount(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        CLOSED = "closed", "Closed"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="petty_cash_accounts"
    )
    name = models.CharField(max_length=255)
    custodian_name = models.CharField(max_length=255, blank=True, default="")
    custodian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="custodied_petty_cash",
    )
    float_amount = models.DecimalField(**MONEY)
    balance = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        db_table = "finance_petty_cash_account"
        ordering = ("name",)
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return self.name


class PettyCashVoucher(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        DISBURSED = "disbursed", "Disbursed"
        REJECTED = "rejected", "Rejected"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="petty_cash_vouchers"
    )
    account = models.ForeignKey(PettyCashAccount, on_delete=models.CASCADE, related_name="vouchers")
    voucher_no = models.CharField(max_length=32)
    payee = models.CharField(max_length=255)
    purpose = models.TextField(blank=True, default="")
    amount = models.DecimalField(**MONEY)
    issued_on = models.DateField(db_index=True)
    receipt = models.FileField(upload_to="finance/petty-cash/", null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_petty_cash_vouchers",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_petty_cash_vouchers",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="petty_cash_vouchers",
    )

    class Meta:
        db_table = "finance_petty_cash_voucher"
        ordering = ("-issued_on", "-created_at")
        unique_together = ("organization", "voucher_no")
        indexes = [models.Index(fields=["organization", "status", "issued_on"])]

    def __str__(self) -> str:
        return f"{self.voucher_no} {self.amount}"


class BankAccount(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="bank_accounts"
    )
    name = models.CharField(max_length=255)
    bank_name = models.CharField(max_length=255, blank=True, default="")
    account_number = models.CharField(max_length=64, blank=True, default="")
    currency = models.CharField(max_length=8, default="USD")
    opening_balance = models.DecimalField(**MONEY)
    current_balance = models.DecimalField(**MONEY)
    gl_account = models.ForeignKey(
        Account,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bank_accounts",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "finance_bank_account"
        ordering = ("name",)
        indexes = [models.Index(fields=["organization", "is_active"])]

    def __str__(self) -> str:
        return self.name


class Reconciliation(BaseModel):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        COMPLETED = "completed", "Completed"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="reconciliations"
    )
    bank_account = models.ForeignKey(
        BankAccount, on_delete=models.CASCADE, related_name="reconciliations"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    statement_balance = models.DecimalField(**MONEY)
    book_balance = models.DecimalField(**MONEY)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    notes = models.TextField(blank=True, default="")
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_reconciliations",
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_reconciliation"
        ordering = ("-end_date",)
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return f"{self.bank_account_id} {self.start_date} → {self.end_date}"


class BankTransaction(BaseModel):
    class Status(models.TextChoices):
        UNMATCHED = "unmatched", "Unmatched"
        MATCHED = "matched", "Matched"
        IGNORED = "ignored", "Ignored"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="bank_transactions"
    )
    bank_account = models.ForeignKey(
        BankAccount, on_delete=models.CASCADE, related_name="transactions"
    )
    reconciliation = models.ForeignKey(
        Reconciliation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    date = models.DateField(db_index=True)
    description = models.CharField(max_length=255)
    amount = models.DecimalField(**MONEY)
    reference = models.CharField(max_length=128, blank=True, default="")
    source = models.CharField(max_length=16, default="import")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.UNMATCHED)
    journal_line = models.ForeignKey(
        JournalLine,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bank_transactions",
    )

    class Meta:
        db_table = "finance_bank_transaction"
        ordering = ("-date", "-created_at")
        indexes = [models.Index(fields=["organization", "status", "date"])]

    def __str__(self) -> str:
        return f"{self.date} {self.description} {self.amount}"


class TaxRate(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="tax_rates"
    )
    name = models.CharField(max_length=128)
    rate = models.DecimalField(max_digits=6, decimal_places=3, default=Decimal("0.000"))
    country = models.CharField(max_length=64, blank=True, default="")
    account = models.ForeignKey(
        Account,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tax_rates",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "finance_tax_rate"
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name} ({self.rate}%)"


class ApprovalRequest(BaseModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="approval_requests"
    )
    entity_type = models.CharField(max_length=48, db_index=True)
    entity_id = models.UUIDField(db_index=True)
    action = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requested_approvals",
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_approvals",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_notes = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "finance_approval_request"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "entity_type", "entity_id"]),
        ]

    def __str__(self) -> str:
        return f"{self.entity_type}:{self.entity_id} {self.status}"


class FinanceAuditLog(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="finance_audit_logs"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_audit_logs",
    )
    action = models.CharField(max_length=64, db_index=True)
    entity_type = models.CharField(max_length=48, db_index=True)
    entity_id = models.UUIDField(null=True, blank=True, db_index=True)
    before = models.JSONField(default=dict, blank=True)
    after = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "finance_audit_log"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["organization", "action", "created_at"])]

    def __str__(self) -> str:
        return f"{self.action} {self.entity_type}"
