"""Organization application DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class CreateOrganizationDTO:
    name: str
    slug: str
    plan: str = "free"
    description: str = ""
    industry: str = ""
    website: str = ""
    phone: str = ""
    address: str = ""
    country: str = "Liberia"
    base_currency: str = "USD"
    timezone: str = "Africa/Monrovia"
    financial_year_start_month: int = 1


@dataclass(slots=True)
class UpdateOrganizationDTO:
    name: str | None = None
    plan: str | None = None
    description: str | None = None
    industry: str | None = None
    website: str | None = None
    phone: str | None = None
    address: str | None = None
    business_context: dict | None = None
    onboarding_completed: bool | None = None
    country: str | None = None
    base_currency: str | None = None
    timezone: str | None = None
    financial_year_start_month: int | None = None


@dataclass(slots=True)
class OrganizationDTO:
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
    role: str | None = None
    country: str = "Liberia"
    base_currency: str = "USD"
    timezone: str = "Africa/Monrovia"
    financial_year_start_month: int = 1


@dataclass(slots=True)
class MembershipDTO:
    id: UUID
    user_id: UUID
    organization_id: UUID
    role: str
    created_at: datetime
    updated_at: datetime
    user_email: str = ""
    full_name: str = ""


@dataclass(slots=True)
class AddMemberDTO:
    email: str
    role: str = "member"
    full_name: str = ""
    user_id: UUID | None = None


@dataclass(slots=True)
class InvitationDTO:
    id: UUID
    organization_id: UUID
    email: str
    role: str
    full_name: str
    status: str
    expires_at: datetime
    created_at: datetime
    invited_by_id: UUID | None = None
    accepted_at: datetime | None = None
    accepted_by_id: UUID | None = None
    organization_name: str = ""
    invite_url: str = ""
