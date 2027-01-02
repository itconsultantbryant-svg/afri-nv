"""Finance API views."""

from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.finance.infrastructure.dependencies import get_finance_service
from apps.finance.interfaces.serializers.serializers import (
    AccountSerializer,
    AccountWriteSerializer,
    ApprovalDecisionSerializer,
    ApprovalRequestSerializer,
    BankAccountSerializer,
    BankAccountWriteSerializer,
    BankImportWriteSerializer,
    BankTransactionSerializer,
    BillPaymentSerializer,
    BillPaymentWriteSerializer,
    BillSerializer,
    BillWriteSerializer,
    BudgetSerializer,
    BudgetWriteSerializer,
    ExpenseSerializer,
    ExpenseWriteSerializer,
    FinanceAuditLogSerializer,
    FinanceSettingsUpdateSerializer,
    FinancialPeriodSerializer,
    IncomeSerializer,
    IncomeWriteSerializer,
    InvoicePaymentWriteSerializer,
    InvoiceSerializer,
    InvoiceWriteSerializer,
    JournalEntrySerializer,
    JournalEntryWriteSerializer,
    MatchWriteSerializer,
    PaymentSerializer,
    PeriodWriteSerializer,
    PettyCashAccountSerializer,
    PettyCashAccountWriteSerializer,
    PettyCashVoucherSerializer,
    PettyCashVoucherWriteSerializer,
    ReconciliationSerializer,
    ReconciliationWriteSerializer,
    TaxRateSerializer,
    TaxRateWriteSerializer,
    VendorSerializer,
    VendorWriteSerializer,
)


def _org(request: Request) -> UUID:
    value = request.query_params.get("organization_id")
    if not value and hasattr(request.data, "get"):
        value = request.data.get("organization_id")
    if not value:
        raise ValidationError("organization_id is required.")
    try:
        return UUID(str(value))
    except (TypeError, ValueError) as exc:
        raise ValidationError("organization_id must be a valid UUID.") from exc


def _filters(request: Request) -> dict:
    return {
        "start": request.query_params.get("start") or request.query_params.get("from"),
        "end": request.query_params.get("end") or request.query_params.get("to"),
        "category": request.query_params.get("category"),
        "status": request.query_params.get("status"),
        "bank_account_id": request.query_params.get("bank_account_id"),
    }


def _without_org(data: dict) -> dict:
    payload = dict(data)
    payload.pop("organization_id", None)
    return payload


class FinanceSummaryView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        data = get_finance_service().summary(
            request.user.id,
            _org(request),
            request.query_params.get("start"),
            request.query_params.get("end"),
        )
        return Response(data)


class FinanceSettingsView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        return Response(get_finance_service().get_finance_settings(request.user.id, _org(request)))

    @extend_schema(request=FinanceSettingsUpdateSerializer, tags=["finance"])
    def patch(self, request: Request) -> Response:
        serializer = FinanceSettingsUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return Response(
            get_finance_service().update_finance_settings(
                request.user.id, _org(request), dict(serializer.validated_data)
            )
        )


class AccountListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_accounts(request.user.id, _org(request))
        return Response(AccountSerializer(items, many=True).data)

    @extend_schema(request=AccountWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = AccountWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        account = get_finance_service().create_account(request.user.id, org_id, data)
        return Response(AccountSerializer(account).data, status=status.HTTP_201_CREATED)


class AccountDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def patch(self, request: Request, account_id: UUID) -> Response:
        account = get_finance_service().update_account(
            request.user.id, _org(request), account_id, _without_org(request.data)
        )
        return Response(AccountSerializer(account).data)


class PeriodListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_periods(request.user.id, _org(request))
        return Response(FinancialPeriodSerializer(items, many=True).data)

    @extend_schema(request=PeriodWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = PeriodWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        period = get_finance_service().create_period(request.user.id, org_id, data)
        return Response(FinancialPeriodSerializer(period).data, status=status.HTTP_201_CREATED)


class PeriodCloseView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def post(self, request: Request, period_id: UUID) -> Response:
        period = get_finance_service().close_period(request.user.id, _org(request), period_id)
        return Response(FinancialPeriodSerializer(period).data)


class JournalEntryListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_journal_entries(
            request.user.id, _org(request), _filters(request)
        )
        return Response(JournalEntrySerializer(items, many=True).data)

    @extend_schema(request=JournalEntryWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = JournalEntryWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        entry = get_finance_service().create_journal_entry(request.user.id, org_id, data)
        return Response(JournalEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class JournalEntryDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request, entry_id: UUID) -> Response:
        entry = get_finance_service().get_journal_entry(request.user.id, _org(request), entry_id)
        return Response(JournalEntrySerializer(entry).data)


class JournalEntryReverseView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def post(self, request: Request, entry_id: UUID) -> Response:
        entry = get_finance_service().reverse_journal_entry(
            request.user.id, _org(request), entry_id, request.data
        )
        return Response(JournalEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class IncomeListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_income(request.user.id, _org(request), _filters(request))
        return Response(IncomeSerializer(items, many=True).data)

    @extend_schema(request=IncomeWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = IncomeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_income(request.user.id, org_id, data)
        return Response(IncomeSerializer(item).data, status=status.HTTP_201_CREATED)


class IncomeDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request, income_id: UUID) -> Response:
        service = get_finance_service()
        items = service.list_income(request.user.id, _org(request))
        item = next((row for row in items if str(row.id) == str(income_id)), None)
        if item is None:
            raise ValidationError("Income record not found.")
        return Response(IncomeSerializer(item).data)

    @extend_schema(tags=["finance"])
    def patch(self, request: Request, income_id: UUID) -> Response:
        item = get_finance_service().update_income(
            request.user.id, _org(request), income_id, _without_org(request.data)
        )
        return Response(IncomeSerializer(item).data)

    @extend_schema(tags=["finance"])
    def delete(self, request: Request, income_id: UUID) -> Response:
        get_finance_service().delete_income(request.user.id, _org(request), income_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ExpenseListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_expenses(
            request.user.id, _org(request), _filters(request)
        )
        return Response(ExpenseSerializer(items, many=True).data)

    @extend_schema(request=ExpenseWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = ExpenseWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_expense(request.user.id, org_id, data)
        return Response(ExpenseSerializer(item).data, status=status.HTTP_201_CREATED)


class ExpenseDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request, expense_id: UUID) -> Response:
        items = get_finance_service().list_expenses(request.user.id, _org(request))
        item = next((row for row in items if str(row.id) == str(expense_id)), None)
        if item is None:
            raise ValidationError("Expense record not found.")
        return Response(ExpenseSerializer(item).data)

    @extend_schema(tags=["finance"])
    def patch(self, request: Request, expense_id: UUID) -> Response:
        item = get_finance_service().update_expense(
            request.user.id, _org(request), expense_id, _without_org(request.data)
        )
        return Response(ExpenseSerializer(item).data)

    @extend_schema(tags=["finance"])
    def delete(self, request: Request, expense_id: UUID) -> Response:
        get_finance_service().delete_expense(request.user.id, _org(request), expense_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class BudgetListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_budgets(request.user.id, _org(request))
        return Response(BudgetSerializer(items, many=True).data)

    @extend_schema(request=BudgetWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = BudgetWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_budget(request.user.id, org_id, data)
        return Response(BudgetSerializer(item).data, status=status.HTTP_201_CREATED)


class BudgetDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request, budget_id: UUID) -> Response:
        return Response(
            get_finance_service().budget_report(request.user.id, _org(request), budget_id)
        )

    @extend_schema(tags=["finance"])
    def patch(self, request: Request, budget_id: UUID) -> Response:
        item = get_finance_service().update_budget(
            request.user.id, _org(request), budget_id, _without_org(request.data)
        )
        return Response(BudgetSerializer(item).data)


class InvoiceListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_invoices(request.user.id, _org(request))
        return Response(InvoiceSerializer(items, many=True).data)

    @extend_schema(request=InvoiceWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = InvoiceWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_invoice(request.user.id, org_id, data)
        return Response(InvoiceSerializer(item).data, status=status.HTTP_201_CREATED)


class InvoiceSendView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def post(self, request: Request, invoice_id: UUID) -> Response:
        item = get_finance_service().send_invoice(request.user.id, _org(request), invoice_id)
        return Response(InvoiceSerializer(item).data)


class InvoicePaymentView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=InvoicePaymentWriteSerializer, tags=["finance"])
    def post(self, request: Request, invoice_id: UUID) -> Response:
        serializer = InvoicePaymentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = get_finance_service().add_invoice_payment(
            request.user.id, _org(request), invoice_id, serializer.validated_data
        )
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class VendorListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_vendors(request.user.id, _org(request))
        return Response(VendorSerializer(items, many=True).data)

    @extend_schema(request=VendorWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = VendorWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_vendor(request.user.id, org_id, data)
        return Response(VendorSerializer(item).data, status=status.HTTP_201_CREATED)


class VendorDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def patch(self, request: Request, vendor_id: UUID) -> Response:
        item = get_finance_service().update_vendor(
            request.user.id, _org(request), vendor_id, _without_org(request.data)
        )
        return Response(VendorSerializer(item).data)


class BillListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_bills(request.user.id, _org(request))
        return Response(BillSerializer(items, many=True).data)

    @extend_schema(request=BillWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = BillWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_bill(request.user.id, org_id, data)
        return Response(BillSerializer(item).data, status=status.HTTP_201_CREATED)


class BillApproveView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def post(self, request: Request, bill_id: UUID) -> Response:
        service = get_finance_service()
        org_id = _org(request)
        bills = service.list_bills(request.user.id, org_id)
        bill = next((row for row in bills if str(row.id) == str(bill_id)), None)
        if bill is None:
            raise ValidationError("Vendor bill not found.")
        item = service.approve_bill(request.user.id, org_id, bill)
        return Response(BillSerializer(item).data)


class BillPaymentView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=BillPaymentWriteSerializer, tags=["finance"])
    def post(self, request: Request, bill_id: UUID) -> Response:
        serializer = BillPaymentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = get_finance_service().add_bill_payment(
            request.user.id, _org(request), bill_id, serializer.validated_data
        )
        return Response(BillPaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class PettyCashListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_petty_cash(request.user.id, _org(request))
        return Response(PettyCashAccountSerializer(items, many=True).data)

    @extend_schema(request=PettyCashAccountWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = PettyCashAccountWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_petty_cash(request.user.id, org_id, data)
        return Response(PettyCashAccountSerializer(item).data, status=status.HTTP_201_CREATED)


class PettyCashVoucherListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        accounts = get_finance_service().list_petty_cash(request.user.id, _org(request))
        vouchers = [voucher for account in accounts for voucher in account.vouchers.all()]
        return Response(PettyCashVoucherSerializer(vouchers, many=True).data)

    @extend_schema(request=PettyCashVoucherWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = PettyCashVoucherWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_voucher(request.user.id, org_id, data)
        return Response(PettyCashVoucherSerializer(item).data, status=status.HTTP_201_CREATED)


class PettyCashDisburseView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def post(self, request: Request, voucher_id: UUID) -> Response:
        item = get_finance_service().disburse_voucher(request.user.id, _org(request), voucher_id)
        return Response(PettyCashVoucherSerializer(item).data)


class PettyCashReplenishView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def post(self, request: Request, account_id: UUID) -> Response:
        item = get_finance_service().replenish_petty_cash(
            request.user.id, _org(request), account_id, request.data
        )
        return Response(PettyCashAccountSerializer(item).data)


class BankAccountListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_bank_accounts(request.user.id, _org(request))
        return Response(BankAccountSerializer(items, many=True).data)

    @extend_schema(request=BankAccountWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = BankAccountWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_bank_account(request.user.id, org_id, data)
        return Response(BankAccountSerializer(item).data, status=status.HTTP_201_CREATED)


class BankTransactionListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_bank_transactions(
            request.user.id, _org(request), _filters(request)
        )
        return Response(BankTransactionSerializer(items, many=True).data)

    @extend_schema(request=BankImportWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = BankImportWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        items = get_finance_service().import_bank_transactions(request.user.id, org_id, data)
        return Response(
            BankTransactionSerializer(items, many=True).data, status=status.HTTP_201_CREATED
        )


class ReconciliationListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        org_id = _org(request)
        accounts = get_finance_service().list_bank_accounts(request.user.id, org_id)
        rows = [recon for account in accounts for recon in account.reconciliations.all()]
        return Response(ReconciliationSerializer(rows, many=True).data)

    @extend_schema(request=ReconciliationWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = ReconciliationWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_reconciliation(request.user.id, org_id, data)
        return Response(ReconciliationSerializer(item).data, status=status.HTTP_201_CREATED)


class ReconciliationSuggestView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request, reconciliation_id: UUID) -> Response:
        return Response(
            get_finance_service().suggest_matches(request.user.id, _org(request), reconciliation_id)
        )


class ReconciliationCompleteView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def post(self, request: Request, reconciliation_id: UUID) -> Response:
        item = get_finance_service().complete_reconciliation(
            request.user.id, _org(request), reconciliation_id
        )
        return Response(ReconciliationSerializer(item).data)


class BankTransactionMatchView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=MatchWriteSerializer, tags=["finance"])
    def post(self, request: Request, transaction_id: UUID) -> Response:
        serializer = MatchWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = get_finance_service().match_transaction(
            request.user.id, _org(request), transaction_id, serializer.validated_data
        )
        return Response(BankTransactionSerializer(item).data)


class TaxRateListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_tax_rates(request.user.id, _org(request))
        return Response(TaxRateSerializer(items, many=True).data)

    @extend_schema(request=TaxRateWriteSerializer, tags=["finance"])
    def post(self, request: Request) -> Response:
        serializer = TaxRateWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_finance_service().create_tax_rate(request.user.id, org_id, data)
        return Response(TaxRateSerializer(item).data, status=status.HTTP_201_CREATED)


class ApprovalListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_approvals(
            request.user.id, _org(request), request.query_params.get("status")
        )
        return Response(ApprovalRequestSerializer(items, many=True).data)


class ApprovalDecisionView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=ApprovalDecisionSerializer, tags=["finance"])
    def post(self, request: Request, approval_id: UUID, decision: str) -> Response:
        serializer = ApprovalDecisionSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        item = get_finance_service().decide_approval(
            request.user.id,
            _org(request),
            approval_id,
            approve=decision == "approve",
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(ApprovalRequestSerializer(item).data)


class AuditLogListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        items = get_finance_service().list_audit_logs(request.user.id, _org(request))
        return Response(FinanceAuditLogSerializer(items, many=True).data)


class TrialBalanceView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        rows = get_finance_service().trial_balance(
            request.user.id,
            _org(request),
            request.query_params.get("start"),
            request.query_params.get("end"),
        )
        return Response({"rows": rows})


class IncomeStatementView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        data = get_finance_service().income_statement(
            request.user.id,
            _org(request),
            request.query_params.get("start"),
            request.query_params.get("end"),
        )
        return Response(data)


class BalanceSheetView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        data = get_finance_service().balance_sheet(
            request.user.id, _org(request), request.query_params.get("as_of")
        )
        return Response(data)


class CashFlowView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        data = get_finance_service().cash_flow(
            request.user.id,
            _org(request),
            request.query_params.get("start"),
            request.query_params.get("end"),
        )
        return Response(data)


class FinanceAiSnapshotView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        data = get_finance_service().ai_snapshot(
            request.user.id,
            _org(request),
            request.query_params.get("start"),
            request.query_params.get("end"),
        )
        return Response(data)


class ExchangeRateListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["finance"])
    def get(self, request: Request) -> Response:
        from apps.finance.infrastructure.models import ExchangeRate
        from apps.finance.interfaces.serializers.serializers import ExchangeRateSerializer

        qs = ExchangeRate.objects.filter(organization_id=_org(request))
        base = request.query_params.get("base_currency")
        quote = request.query_params.get("quote_currency")
        if base:
            qs = qs.filter(base_currency=base.upper())
        if quote:
            qs = qs.filter(quote_currency=quote.upper())
        return Response(ExchangeRateSerializer(qs[:200], many=True).data)

    @extend_schema(request=None, tags=["finance"])
    def post(self, request: Request) -> Response:
        from apps.finance.infrastructure.models import ExchangeRate
        from apps.finance.interfaces.serializers.serializers import (
            ExchangeRateSerializer,
            ExchangeRateWriteSerializer,
        )
        from apps.organizations.infrastructure.models import Membership

        serializer = ExchangeRateWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        membership = Membership.objects.filter(
            user_id=request.user.id, organization_id=data["organization_id"]
        ).first()
        if membership is None or membership.role not in {"owner", "admin"}:
            from apps.core.domain.exceptions import PermissionDeniedError

            raise PermissionDeniedError("Only owners/admins can manage exchange rates.")
        if str(data["base_currency"]).upper() == str(data["quote_currency"]).upper():
            raise ValidationError("Base and quote currency must differ.")
        if data["rate"] <= 0:
            raise ValidationError("Exchange rate must be greater than zero.")
        rate = ExchangeRate.objects.create(
            organization_id=data["organization_id"],
            base_currency=data["base_currency"].upper(),
            quote_currency=data["quote_currency"].upper(),
            rate=data["rate"],
            effective_date=data["effective_date"],
            source=(data.get("source") or "manual")[:16],
            notes=(data.get("notes") or "")[:255],
        )
        return Response(ExchangeRateSerializer(rate).data, status=status.HTTP_201_CREATED)
