"""Organization ORM models."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from infrastructure.persistence.base import BaseModel


class Organization(BaseModel):
    class Plan(models.TextChoices):
        FREE = "free", "Free"
        STARTER = "starter", "Starter"
        PRO = "pro", "Pro"
        ENTERPRISE = "enterprise", "Enterprise"

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=100, unique=True)
    plan = models.CharField(
        max_length=32,
        choices=Plan.choices,
        default=Plan.FREE,
    )
    # Business profile used by AI agents, workflows, and automations.
    logo = models.ImageField(upload_to="org_logos/", blank=True, null=True)
    # Durable serverless logo storage: Vercel function filesystems are
    # ephemeral/read-only, so uploaded logo bytes live in Neon and are served
    # by OrganizationLogoView. The file field above remains for non-serverless
    # deployments/back-compat.
    logo_data = models.BinaryField(null=True, blank=True)
    logo_content_type = models.CharField(max_length=64, blank=True, default="")
    description = models.TextField(blank=True, default="")
    industry = models.CharField(max_length=128, blank=True, default="")
    website = models.URLField(blank=True, default="")
    phone = models.CharField(max_length=64, blank=True, default="")
    address = models.TextField(blank=True, default="")
    business_context = models.JSONField(default=dict, blank=True)
    onboarding_completed_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "organizations_organization"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return self.name

    @property
    def onboarding_completed(self) -> bool:
        return self.onboarding_completed_at is not None

    def mark_onboarding_complete(self) -> None:
        if self.onboarding_completed_at is None:
            self.onboarding_completed_at = timezone.now()


class Membership(BaseModel):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        ADMIN = "admin", "Admin"
        MEMBER = "member", "Member"
        ACCOUNTANT = "accountant", "Accountant"
        APPROVER = "approver", "Approver"
        VIEWER = "viewer", "Viewer"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.MEMBER)

    class Meta:
        db_table = "organizations_membership"
        unique_together = ("user", "organization")
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.user_id} @ {self.organization_id} ({self.role})"


class Invitation(BaseModel):
    """Single-use, email-bound team invitation (token stored hashed)."""

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="invitations",
    )
    email = models.EmailField(db_index=True)
    role = models.CharField(
        max_length=16,
        choices=Membership.Role.choices,
        default=Membership.Role.MEMBER,
    )
    full_name = models.CharField(max_length=255, blank=True, default="")
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_invitations",
    )
    expires_at = models.DateTimeField(db_index=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accepted_invitations",
    )

    class Meta:
        db_table = "organizations_invitation"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["organization", "email"])]

    def __str__(self) -> str:
        return f"{self.email} @ {self.organization_id}"
