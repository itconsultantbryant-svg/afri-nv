"""Finance API serializers."""

from __future__ import annotations

from rest_framework import serializers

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


class AccountSerializer(serializers.ModelSerializer):
    normal_balance = serializers.CharField(read_only=True)

    class Meta:
        model = Account
        fields = "__all__"


class JournalLineSerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source="account.code", read_only=True)
    account_name = serializers.CharField(source="account.name", read_only=True)
    account_type = serializers.CharField(source="account.type", read_only=True)

    class Meta:
        model = JournalLine
        fields = (
            "id",
            "entry",
            "account",
            "account_code",
            "account_name",
            "account_type",
            "description",
            "debit",
            "credit",
            "department",
            "project",
        )


class JournalEntrySerializer(serializers.ModelSerializer):
    lines = JournalLineSerializer(many=True, read_only=True)
    total_debit = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    total_credit = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)

    class Meta:
        model = JournalEntry
        fields = "__all__"


class IncomeSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True, default="")
    client_name = serializers.SerializerMethodField()

    class Meta:
        model = Income
        fields = "__all__"

    def get_client_name(self, obj: Income) -> str:
        if obj.payer_name:
            return obj.payer_name
        if obj.contact_id and obj.contact:
            return f"{obj.contact.first_name} {obj.contact.last_name}".strip()
        return ""


class ExpenseSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True, default="")
    vendor_name = serializers.CharField(source="vendor.name", read_only=True, default="")

    class Meta:
        model = Expense
        fields = "__all__"


class BudgetLineSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True, default="")

    class Meta:
        model = BudgetLine
        fields = "__all__"


class BudgetSerializer(serializers.ModelSerializer):
    lines = BudgetLineSerializer(many=True, read_only=True)
    total_planned = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)

    class Meta:
        model = Budget
        fields = "__all__"


class InvoiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = "__all__"


class PaymentSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True, default="")

    class Meta:
        model = Payment
        fields = "__all__"


class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    balance_due = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    contact_name = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = "__all__"

    def get_contact_name(self, obj: Invoice) -> str:
        if obj.client_name:
            return obj.client_name
        if obj.contact_id and obj.contact:
            return f"{obj.contact.first_name} {obj.contact.last_name}".strip()
        return ""


class VendorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = "__all__"


class BillPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillPayment
        fields = "__all__"


class BillSerializer(serializers.ModelSerializer):
    payments = BillPaymentSerializer(many=True, read_only=True)
    balance_due = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    vendor_name = serializers.CharField(source="vendor.name", read_only=True, default="")

    class Meta:
        model = Bill
        fields = "__all__"


class PettyCashVoucherSerializer(serializers.ModelSerializer):
    class Meta:
        model = PettyCashVoucher
        fields = "__all__"


class PettyCashAccountSerializer(serializers.ModelSerializer):
    vouchers = PettyCashVoucherSerializer(many=True, read_only=True)

    class Meta:
        model = PettyCashAccount
        fields = "__all__"


class BankAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankAccount
        fields = "__all__"


class BankTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankTransaction
        fields = "__all__"


class ReconciliationSerializer(serializers.ModelSerializer):
    transactions = BankTransactionSerializer(many=True, read_only=True)

    class Meta:
        model = Reconciliation
        fields = "__all__"


class TaxRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxRate
        fields = "__all__"


class FinancialPeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialPeriod
        fields = "__all__"


class ApprovalRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalRequest
        fields = "__all__"


class FinanceAuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default="")

    class Meta:
        model = FinanceAuditLog
        fields = "__all__"


# ── Write payloads ────────────────────────────────────────────


class AccountWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    code = serializers.CharField(max_length=32)
    name = serializers.CharField(max_length=255)
    type = serializers.ChoiceField(choices=["asset", "liability", "equity", "revenue", "expense"])
    subtype = serializers.CharField(required=False, allow_blank=True, default="")
    description = serializers.CharField(required=False, allow_blank=True, default="")
    is_cash = serializers.BooleanField(required=False, default=False)
    is_active = serializers.BooleanField(required=False, default=True)
    currency = serializers.CharField(required=False, allow_blank=True, default="")


class JournalLineWriteSerializer(serializers.Serializer):
    account_id = serializers.UUIDField()
    debit = serializers.DecimalField(max_digits=18, decimal_places=2, required=False, default=0)
    credit = serializers.DecimalField(max_digits=18, decimal_places=2, required=False, default=0)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    department = serializers.CharField(required=False, allow_blank=True, default="")
    project = serializers.CharField(required=False, allow_blank=True, default="")


class JournalEntryWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    date = serializers.DateField(required=False)
    memo = serializers.CharField(required=False, allow_blank=True, default="")
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    lines = JournalLineWriteSerializer(many=True)


class IncomeWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    category = serializers.CharField()
    contact_id = serializers.UUIDField(required=False, allow_null=True)
    payer_name = serializers.CharField(required=False, allow_blank=True, default="")
    description = serializers.CharField(required=False, allow_blank=True, default="")
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.CharField(required=False, allow_blank=True, default="USD")
    payment_method = serializers.CharField(
        required=False, allow_blank=True, default="bank_transfer"
    )
    received_on = serializers.DateField(required=False)
    account_id = serializers.UUIDField(required=False, allow_null=True)
    invoice_id = serializers.UUIDField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    is_recurring = serializers.BooleanField(required=False, default=False)
    recurrence = serializers.CharField(required=False, allow_blank=True, default="")
    next_due_date = serializers.DateField(required=False, allow_null=True)


class ExpenseWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    category = serializers.CharField()
    description = serializers.CharField(required=False, allow_blank=True, default="")
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.CharField(required=False, allow_blank=True, default="USD")
    payment_method = serializers.CharField(
        required=False, allow_blank=True, default="bank_transfer"
    )
    paid_on = serializers.DateField(required=False)
    account_id = serializers.UUIDField(required=False, allow_null=True)
    vendor_id = serializers.UUIDField(required=False, allow_null=True)
    recipient = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    is_recurring = serializers.BooleanField(required=False, default=False)
    recurrence = serializers.CharField(required=False, allow_blank=True, default="")
    next_due_date = serializers.DateField(required=False, allow_null=True)
    reimbursable = serializers.BooleanField(required=False, default=False)


class BudgetLineWriteSerializer(serializers.Serializer):
    account_id = serializers.UUIDField(required=False, allow_null=True)
    category = serializers.CharField(required=False, allow_blank=True, default="")
    label = serializers.CharField(required=False, allow_blank=True, default="")
    planned_amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class BudgetWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    fiscal_year = serializers.IntegerField(required=False)
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    scope = serializers.ChoiceField(
        choices=["organization", "department", "project"], required=False, default="organization"
    )
    department = serializers.CharField(required=False, allow_blank=True, default="")
    project = serializers.CharField(required=False, allow_blank=True, default="")
    currency = serializers.CharField(required=False, allow_blank=True, default="USD")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    total_amount = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    lines = BudgetLineWriteSerializer(many=True, required=False, default=list)


class InvoiceItemWriteSerializer(serializers.Serializer):
    description = serializers.CharField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, required=False, default=1)
    unit_price = serializers.DecimalField(max_digits=18, decimal_places=2)
    tax_rate = serializers.DecimalField(max_digits=6, decimal_places=3, required=False, default=0)


class InvoiceWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    number = serializers.CharField(required=False, allow_blank=True, default="")
    contact_id = serializers.UUIDField(required=False, allow_null=True)
    client_name = serializers.CharField(required=False, allow_blank=True, default="")
    issue_date = serializers.DateField(required=False)
    due_date = serializers.DateField(required=False)
    currency = serializers.CharField(required=False, allow_blank=True, default="USD")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = InvoiceItemWriteSerializer(many=True, required=False, default=list)


class InvoicePaymentWriteSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    method = serializers.CharField(required=False, allow_blank=True, default="bank_transfer")
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    received_on = serializers.DateField(required=False)
    account_id = serializers.UUIDField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class VendorWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    phone = serializers.CharField(required=False, allow_blank=True, default="")
    address = serializers.CharField(required=False, allow_blank=True, default="")
    tax_id = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class BillWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    vendor_id = serializers.UUIDField()
    number = serializers.CharField(required=False, allow_blank=True, default="")
    issue_date = serializers.DateField(required=False)
    due_date = serializers.DateField(required=False)
    currency = serializers.CharField(required=False, allow_blank=True, default="USD")
    subtotal = serializers.DecimalField(max_digits=18, decimal_places=2, required=False, default=0)
    tax_amount = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    total = serializers.DecimalField(max_digits=18, decimal_places=2, required=False, default=0)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class BillPaymentWriteSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    method = serializers.CharField(required=False, allow_blank=True, default="bank_transfer")
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    paid_on = serializers.DateField(required=False)
    account_id = serializers.UUIDField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class PettyCashAccountWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    custodian_name = serializers.CharField(required=False, allow_blank=True, default="")
    custodian_id = serializers.UUIDField(required=False, allow_null=True)
    float_amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.CharField(required=False, allow_blank=True, default="USD")


class PettyCashVoucherWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    account_id = serializers.UUIDField()
    voucher_no = serializers.CharField(required=False, allow_blank=True, default="")
    payee = serializers.CharField(max_length=255)
    purpose = serializers.CharField(required=False, allow_blank=True, default="")
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    issued_on = serializers.DateField(required=False)


class BankAccountWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    bank_name = serializers.CharField(required=False, allow_blank=True, default="")
    account_number = serializers.CharField(required=False, allow_blank=True, default="")
    currency = serializers.CharField(required=False, allow_blank=True, default="USD")
    opening_balance = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    gl_account_id = serializers.UUIDField(required=False, allow_null=True)


class BankImportWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    bank_account_id = serializers.UUIDField()
    transactions = serializers.ListField(required=False, default=list)
    csv = serializers.CharField(required=False, allow_blank=True, default="")


class ReconciliationWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    bank_account_id = serializers.UUIDField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    statement_balance = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class MatchWriteSerializer(serializers.Serializer):
    journal_line_id = serializers.UUIDField(required=False, allow_null=True)


class TaxRateWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    name = serializers.CharField(max_length=128)
    rate = serializers.DecimalField(max_digits=6, decimal_places=3, required=False, default=0)
    country = serializers.CharField(required=False, allow_blank=True, default="")
    account_id = serializers.UUIDField(required=False, allow_null=True)
    is_active = serializers.BooleanField(required=False, default=True)


class ApprovalDecisionSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class FinanceSettingsUpdateSerializer(serializers.Serializer):
    maker_checker = serializers.BooleanField(required=False)
    admin_auto_approve_limit = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, allow_null=True
    )


class PeriodWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    name = serializers.CharField(max_length=128)
    start_date = serializers.DateField()
    end_date = serializers.DateField()


class ExchangeRateSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    base_currency = serializers.CharField()
    quote_currency = serializers.CharField()
    rate = serializers.DecimalField(max_digits=18, decimal_places=8)
    effective_date = serializers.DateField()
    source = serializers.CharField()
    notes = serializers.CharField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class ExchangeRateWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    base_currency = serializers.CharField(max_length=8)
    quote_currency = serializers.CharField(max_length=8)
    rate = serializers.DecimalField(max_digits=18, decimal_places=8)
    effective_date = serializers.DateField()
    source = serializers.CharField(required=False, default="manual")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
