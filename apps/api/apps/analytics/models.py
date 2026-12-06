"""Analytics models.

Authenticated business metrics are computed on demand. The only persisted
analytics rows are first-party, PII-free product events from the public website
and verified billing conversions.
"""

from __future__ import annotations

from django.db import models

from infrastructure.persistence.base import BaseModel


class PublicEvent(BaseModel):
    """Anonymous product-analytics event from the marketing site.

    Never store email addresses, names, phone numbers, payment references, or
    free-text form content here. ``session_id`` is a random browser value.
    """

    class Name(models.TextChoices):
        PAGE_VIEW = "page_view", "Page view"
        DEMO_STARTED = "demo_started", "Demo started"
        DEMO_STEP_COMPLETED = "demo_step_completed", "Demo step completed"
        DEMO_COMPLETED = "demo_completed", "Demo completed"
        PLAN_SELECTED = "plan_selected", "Plan selected"
        REGISTRATION_STARTED = "registration_started", "Registration started"
        REGISTRATION_COMPLETED = "registration_completed", "Registration completed"
        SETUP_REQUESTED = "setup_requested", "Setup requested"
        UPGRADE_STARTED = "upgrade_started", "Upgrade started"
        PAID_UPGRADE = "paid_upgrade", "Paid upgrade"

    name = models.CharField(max_length=64, choices=Name.choices, db_index=True)
    path = models.CharField(max_length=255, blank=True, default="")
    plan_code = models.CharField(max_length=64, blank=True, default="", db_index=True)
    session_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    referrer_host = models.CharField(max_length=255, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "analytics_public_event"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["name", "created_at"])]

    def __str__(self) -> str:
        return f"{self.name}:{self.created_at:%Y-%m-%d}"
