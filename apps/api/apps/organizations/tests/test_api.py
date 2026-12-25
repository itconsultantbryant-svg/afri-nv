"""Organization API tests."""

from __future__ import annotations

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.infrastructure.models import User
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.organizations.infrastructure.models import Membership, Organization


@pytest.mark.django_db
@pytest.mark.integration
def test_organization_crud() -> None:
    user = User.objects.create_user(email="orgapi@novixa.ai", password="securepass123")
    client = APIClient()
    client.force_authenticate(user=user)

    create_resp = client.post(
        reverse("organizations:list-create"),
        {"name": "Nova Co", "slug": "nova-co", "plan": "free"},
        format="json",
    )
    assert create_resp.status_code == status.HTTP_201_CREATED
    org_id = create_resp.data["id"]

    list_resp = client.get(reverse("organizations:list-create"))
    assert list_resp.status_code == status.HTTP_200_OK
    assert len(list_resp.data) == 1

    detail_resp = client.get(reverse("organizations:detail", kwargs={"org_id": org_id}))
    assert detail_resp.status_code == status.HTTP_200_OK
    assert detail_resp.data["slug"] == "nova-co"


@pytest.mark.django_db
@pytest.mark.integration
def test_bootstrap_requires_trial_profile_and_logo() -> None:
    user = User.objects.create_user(email="onboarding@novixa.ai", password="securepass123")
    client = APIClient()
    client.force_authenticate(user=user)
    create = client.post(
        reverse("organizations:list-create"),
        {"name": "Onboard Co", "slug": "onboard-co"},
        format="json",
    )
    org_id = create.data["id"]

    initial = client.get(reverse("organizations:bootstrap"), {"organization_id": org_id})
    assert initial.data["next_step"] == "trial"

    get_billing_service().attach_card(
        user.id,
        org_id,
        payment_method_ref="pm_test_4242",
        card_last4="4242",
        card_brand="visa",
        plan_code="starter",
    )
    after_card = client.get(reverse("organizations:bootstrap"), {"organization_id": org_id})
    assert after_card.data["next_step"] == "profile"

    client.patch(
        reverse("organizations:detail", kwargs={"org_id": org_id}),
        {"industry": "Technology", "description": "Business automation software."},
        format="json",
    )
    image_bytes = io.BytesIO()
    Image.new("RGB", (64, 64), color="blue").save(image_bytes, format="PNG")
    logo = SimpleUploadedFile("logo.png", image_bytes.getvalue(), content_type="image/png")
    upload = client.patch(
        reverse("organizations:detail", kwargs={"org_id": org_id}),
        {"logo": logo},
        format="multipart",
    )
    assert upload.status_code == status.HTTP_200_OK
    assert upload.data["logo_url"]

    logo_resp = client.get(reverse("organizations:logo", kwargs={"org_id": org_id}))
    assert logo_resp.status_code == status.HTTP_200_OK
    assert logo_resp["Content-Type"].startswith("image/png")

    complete = client.post(
        reverse("organizations:complete-onboarding", kwargs={"org_id": org_id}),
        {},
        format="json",
    )
    assert complete.status_code == status.HTTP_200_OK
    assert complete.data["next_step"] == "dashboard"


@pytest.mark.django_db
@pytest.mark.integration
def test_product_api_rejects_incomplete_onboarding() -> None:
    user = User.objects.create_user(email="gate@novixa.ai", password="securepass123")
    client = APIClient()
    client.force_authenticate(user=user)
    create = client.post(
        reverse("organizations:list-create"),
        {"name": "Gate Co", "slug": "gate-co"},
        format="json",
    )
    org_id = create.data["id"]
    client.force_authenticate(user=None)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")

    response = client.get(reverse("dashboard:overview"), {"organization_id": org_id})

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.data["error"]["code"] == "onboarding_trial_required"

    get_billing_service().attach_card(
        user.id,
        org_id,
        payment_method_ref="pm_test_gate",
        plan_code="starter",
    )
    Organization.objects.filter(pk=org_id).update(onboarding_completed_at=timezone.now())

    allowed = client.get(reverse("dashboard:overview"), {"organization_id": org_id})
    assert allowed.status_code == status.HTTP_200_OK


@pytest.mark.django_db
@pytest.mark.integration
def test_organization_payloads_include_requesting_user_role() -> None:
    owner = User.objects.create_user(email="role-owner-api@novixa.ai", password="securepass123")
    finance_user = User.objects.create_user(
        email="role-finance-api@novixa.ai", password="securepass123"
    )
    client = APIClient()
    client.force_authenticate(user=owner)

    create = client.post(
        reverse("organizations:list-create"),
        {"name": "Role Co", "slug": "role-co"},
        format="json",
    )
    assert create.status_code == status.HTTP_201_CREATED
    assert create.data["role"] == "owner"
    org_id = create.data["id"]
    membership = Membership.objects.create(
        organization_id=org_id, user_id=finance_user.id, role="accountant"
    )

    # Owner list, detail, and bootstrap payloads carry the owner role.
    listed = client.get(reverse("organizations:list-create"))
    assert listed.data[0]["role"] == "owner"
    detail = client.get(reverse("organizations:detail", kwargs={"org_id": org_id}))
    assert detail.data["role"] == "owner"
    owner_bootstrap = client.get(reverse("organizations:bootstrap"), {"organization_id": org_id})
    assert owner_bootstrap.data["organization"]["role"] == "owner"

    # Every finance role is returned on bootstrap for that member.
    finance_client = APIClient()
    finance_client.force_authenticate(user=finance_user)
    for role in ("accountant", "approver", "viewer", "admin"):
        Membership.objects.filter(pk=membership.pk).update(role=role)
        response = finance_client.get(
            reverse("organizations:bootstrap"), {"organization_id": org_id}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["organization"]["role"] == role


@pytest.mark.django_db
@pytest.mark.integration
def test_login_response_includes_organization_role() -> None:
    owner = User.objects.create_user(email="login-role-owner@novixa.ai", password="securepass123")
    accountant = User.objects.create_user(
        email="login-role-accountant@novixa.ai", password="securepass123"
    )
    from apps.organizations.application.dto import CreateOrganizationDTO
    from apps.organizations.infrastructure.dependencies import get_organization_service

    org = get_organization_service().create(
        owner.id, CreateOrganizationDTO(name="Login Role Co", slug="login-role-co")
    )
    Membership.objects.create(organization_id=org.id, user_id=accountant.id, role="accountant")

    client = APIClient()
    response = client.post(
        "/api/v1/auth/login/",
        {"email": "login-role-accountant@novixa.ai", "password": "securepass123"},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.data["organization"]["role"] == "accountant"
