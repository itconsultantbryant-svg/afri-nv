"""Renewal reminder job tests."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.billing.infrastructure.models import Subscription
from apps.dashboard.infrastructure.models import Notification
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


@pytest.mark.django_db
@pytest.mark.unit
def test_renewal_reminders_sent_once_per_bucket() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="reminder@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Reminder Org", slug="reminder-org")
    )
    service = get_billing_service()
    service.checkout(user.id, org.id, "solo")
    sub = Subscription.objects.get(organization_id=org.id, status=Subscription.Status.TRIALING)

    # ~3 days left -> 3-day bucket.
    sub.trial_end = timezone.now() + timedelta(days=3) - timedelta(minutes=5)
    sub.save(update_fields=["trial_end", "updated_at"])

    first = service.send_renewal_reminders()
    assert first["subscriptions"] == 1
    assert first["notifications"] == 1
    note = Notification.objects.get(user_id=user.id, organization_id=org.id)
    assert "trial ends in 3 days" in note.title
    assert note.link == "/billing"

    again = service.send_renewal_reminders()
    assert again["subscriptions"] == 0
    assert Notification.objects.filter(user_id=user.id, organization_id=org.id).count() == 1

    # ~1 day left -> new bucket.
    sub.trial_end = timezone.now() + timedelta(days=1) - timedelta(minutes=5)
    sub.save(update_fields=["trial_end", "updated_at"])
    third = service.send_renewal_reminders()
    assert third["subscriptions"] == 1
    assert Notification.objects.filter(user_id=user.id, organization_id=org.id).count() == 2


@pytest.mark.django_db
@pytest.mark.unit
def test_renewal_reminder_for_active_subscription_period_end() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="renew-active@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Renew Active", slug="renew-active")
    )
    service = get_billing_service()
    service.checkout(user.id, org.id, "business")
    sub = Subscription.objects.get(organization_id=org.id)
    sub.status = Subscription.Status.ACTIVE
    sub.trial_end = None
    sub.current_period_end = timezone.now() + timedelta(days=7) - timedelta(minutes=5)
    sub.save(update_fields=["status", "trial_end", "current_period_end", "updated_at"])

    result = service.send_renewal_reminders()
    assert result["subscriptions"] == 1
    note = Notification.objects.get(user_id=user.id, organization_id=org.id)
    assert "plan renews in 7 days" in note.title
