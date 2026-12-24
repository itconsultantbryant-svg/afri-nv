"""Cross-tenant isolation tests for finance records."""

from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.finance.infrastructure.dependencies import get_finance_service
from apps.finance.infrastructure.models import Account, Expense, Income, JournalEntry, Payment
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.infrastructure.dependencies import get_organization_service


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


@pytest.fixture
def tenants():
    user_a, org_a = _tenant("tenant-a@novixa.ai", "tenant-a")
    user_b, org_b = _tenant("tenant-b@novixa.ai", "tenant-b")
    service = get_finance_service()
    income_a = service.create_income(
        user_a.id,
        org_a.id,
        {"category": "sales", "amount": "1200.00", "description": "Alpha sale"},
    )
    income_b = service.create_income(
        user_b.id,
        org_b.id,
        {"category": "sales", "amount": "9900.00", "description": "Beta secret sale"},
    )
    expense_a = service.create_expense(
        user_a.id,
        org_a.id,
        {"category": "rent", "amount": "300.00", "description": "Alpha rent"},
    )
    expense_b = service.create_expense(
        user_b.id,
        org_b.id,
        {"category": "rent", "amount": "777.00", "description": "Beta secret rent"},
    )
    invoice_b = service.create_invoice(
        user_b.id,
        org_b.id,
        {
            "client_name": "Beta Client",
            "items": [{"description": "Retainer", "quantity": 1, "unit_price": "500.00"}],
        },
    )
    return {
        "user_a": user_a,
        "org_a": org_a,
        "user_b": user_b,
        "org_b": org_b,
        "income_a": income_a,
        "income_b": income_b,
        "expense_a": expense_a,
        "expense_b": expense_b,
        "invoice_b": invoice_b,
    }


@pytest.mark.django_db
@pytest.mark.integration
def test_cross_tenant_finance_access_is_denied(tenants) -> None:
    user_a = tenants["user_a"]
    org_a = tenants["org_a"]
    org_b = tenants["org_b"]
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user_a.id))

    # A member of org A cannot read org B's finance data at all.
    for path in (
        "/api/v1/finance/income/",
        "/api/v1/finance/expenses/",
        "/api/v1/finance/invoices/",
        "/api/v1/finance/accounts/",
        "/api/v1/finance/journal-entries/",
        "/api/v1/finance/statements/trial-balance/",
        "/api/v1/finance/summary/",
    ):
        response = client.get(path, {"organization_id": str(org_b.id)})
        assert response.status_code == status.HTTP_403_FORBIDDEN, path
        assert response.data["error"]["code"] == "not_organization_member"

    # A member of org A cannot create records in org B.
    create_income = client.post(
        "/api/v1/finance/income/",
        {
            "organization_id": str(org_b.id),
            "category": "sales",
            "amount": "50.00",
            "description": "Injected income",
        },
        format="json",
    )
    assert create_income.status_code == status.HTTP_403_FORBIDDEN
    assert not Income.objects.filter(description="Injected income").exists()

    # Passing another tenant's record id under org A must look non-existent,
    # not leak or mutate it.
    patch_income = client.patch(
        f"/api/v1/finance/income/{tenants['income_b'].id}/?organization_id={org_a.id}",
        {"description": "Hacked"},
        format="json",
    )
    assert patch_income.status_code == status.HTTP_404_NOT_FOUND
    tenants["income_b"].refresh_from_db()
    assert tenants["income_b"].description == "Beta secret sale"

    delete_expense = client.delete(
        f"/api/v1/finance/expenses/{tenants['expense_b'].id}/?organization_id={org_a.id}",
    )
    assert delete_expense.status_code == status.HTTP_404_NOT_FOUND
    assert Expense.objects.get(pk=tenants["expense_b"].id).is_deleted is False

    account_b = Account.objects.filter(organization_id=org_b.id).first()
    assert account_b is not None
    patch_account = client.patch(
        f"/api/v1/finance/accounts/{account_b.id}/?organization_id={org_a.id}",
        {"name": "Hacked account"},
        format="json",
    )
    assert patch_account.status_code == status.HTTP_404_NOT_FOUND
    account_b.refresh_from_db()
    assert account_b.name != "Hacked account"

    journal_b = JournalEntry.objects.filter(organization_id=org_b.id).first()
    assert journal_b is not None
    get_journal = client.get(
        f"/api/v1/finance/journal-entries/{journal_b.id}/",
        {"organization_id": str(org_a.id)},
    )
    assert get_journal.status_code == status.HTTP_404_NOT_FOUND

    pay_invoice = client.post(
        f"/api/v1/finance/invoices/{tenants['invoice_b'].id}/payments/?organization_id={org_a.id}",
        {"amount": "10.00"},
        format="json",
    )
    assert pay_invoice.status_code == status.HTTP_404_NOT_FOUND
    assert not Payment.objects.filter(invoice_id=tenants["invoice_b"].id).exists()


@pytest.mark.django_db
@pytest.mark.integration
def test_finance_lists_only_return_own_tenant_records(tenants) -> None:
    user_a = tenants["user_a"]
    org_a = tenants["org_a"]
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user_a.id))

    income = client.get("/api/v1/finance/income/", {"organization_id": str(org_a.id)})
    assert income.status_code == status.HTTP_200_OK
    descriptions = [row["description"] for row in income.data]
    assert descriptions == ["Alpha sale"]

    expenses = client.get("/api/v1/finance/expenses/", {"organization_id": str(org_a.id)})
    assert expenses.status_code == status.HTTP_200_OK
    assert [row["description"] for row in expenses.data] == ["Alpha rent"]

    invoices = client.get("/api/v1/finance/invoices/", {"organization_id": str(org_a.id)})
    assert invoices.status_code == status.HTTP_200_OK
    assert invoices.data == []


@pytest.mark.django_db
@pytest.mark.unit
def test_finance_service_blocks_foreign_tenant(tenants) -> None:
    service = get_finance_service()
    user_a = tenants["user_a"]
    org_b = tenants["org_b"]

    with pytest.raises(NotOrganizationMemberError):
        service.list_income(user_a.id, org_b.id)
    with pytest.raises(NotOrganizationMemberError):
        service.list_expenses(user_a.id, org_b.id)
    with pytest.raises(NotOrganizationMemberError):
        service.create_income(
            user_a.id,
            org_b.id,
            {"category": "sales", "amount": "10.00"},
        )
    with pytest.raises(NotOrganizationMemberError):
        service.add_invoice_payment(
            user_a.id,
            org_b.id,
            tenants["invoice_b"].id,
            {"amount": "10.00"},
        )
