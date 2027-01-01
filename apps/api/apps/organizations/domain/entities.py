"""Organization domain entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class MembershipRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    ACCOUNTANT = "accountant"
    APPROVER = "approver"
    VIEWER = "viewer"


class Plan(StrEnum):
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


@dataclass(slots=True)
class OrganizationEntity:
    id: UUID
    name: str
    slug: str
    plan: str
    created_at: datetime
    updated_at: datetime
    description: str = ""
    industry: str = ""
    website: str = ""
    phone: str = ""
    address: str = ""
    business_context: dict = field(default_factory=dict)
    logo_url: str | None = None
    onboarding_completed_at: datetime | None = None
    country: str = "Liberia"
    base_currency: str = "USD"
    timezone: str = "Africa/Monrovia"
    financial_year_start_month: int = 1


@dataclass(slots=True)
class MembershipEntity:
    id: UUID
    user_id: UUID
    organization_id: UUID
    role: str
    created_at: datetime
    updated_at: datetime
    user_email: str = ""
    full_name: str = ""
