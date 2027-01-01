"""Django organization repositories."""

from __future__ import annotations

from uuid import UUID

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from apps.organizations.domain.entities import MembershipEntity, OrganizationEntity
from apps.organizations.domain.repositories import (
    AbstractMembershipRepository,
    AbstractOrganizationRepository,
)
from apps.organizations.infrastructure.models import Membership, Organization


class DjangoOrganizationRepository(AbstractOrganizationRepository):
    def get_by_id(self, org_id: UUID) -> OrganizationEntity | None:
        try:
            org = Organization.objects.get(pk=org_id)
        except Organization.DoesNotExist:
            return None
        return self._to_entity(org)

    def get_by_slug(self, slug: str) -> OrganizationEntity | None:
        try:
            org = Organization.objects.get(slug=slug)
        except Organization.DoesNotExist:
            return None
        return self._to_entity(org)

    def list_for_user(self, user_id: UUID) -> list[OrganizationEntity]:
        qs = Organization.objects.filter(memberships__user_id=user_id).distinct()
        return [self._to_entity(o) for o in qs]

    def create(self, *, name: str, slug: str, plan: str) -> OrganizationEntity:
        org = Organization.objects.create(name=name, slug=slug, plan=plan)
        return self._to_entity(org)

    def update(self, org: OrganizationEntity) -> OrganizationEntity:
        orm = Organization.objects.get(pk=org.id)
        orm.name = org.name
        orm.plan = org.plan
        orm.description = org.description
        orm.industry = org.industry
        orm.website = org.website
        orm.phone = org.phone
        orm.address = org.address
        orm.business_context = org.business_context or {}
        orm.onboarding_completed_at = org.onboarding_completed_at
        orm.country = org.country or "Liberia"
        orm.base_currency = org.base_currency or "USD"
        orm.timezone = org.timezone or "Africa/Monrovia"
        orm.financial_year_start_month = org.financial_year_start_month or 1
        orm.save(
            update_fields=[
                "name",
                "plan",
                "description",
                "industry",
                "website",
                "phone",
                "address",
                "business_context",
                "onboarding_completed_at",
                "country",
                "base_currency",
                "timezone",
                "financial_year_start_month",
                "updated_at",
            ]
        )
        return self._to_entity(orm)

    def set_logo(self, org_id: UUID, file: UploadedFile) -> OrganizationEntity:
        orm = Organization.objects.get(pk=org_id)
        old_name = orm.logo.name if orm.logo else ""
        storage = orm.logo.storage
        orm.logo = file
        orm.save(update_fields=["logo", "updated_at"])
        if old_name and old_name != orm.logo.name:

            def delete_old_logo() -> None:
                try:
                    storage.delete(old_name)
                except Exception:
                    pass

            transaction.on_commit(delete_old_logo)
        return self._to_entity(orm)

    def set_logo_data(self, org_id: UUID, data: bytes, content_type: str) -> OrganizationEntity:
        orm = Organization.objects.get(pk=org_id)
        orm.logo_data = data
        orm.logo_content_type = content_type
        orm.logo = None
        orm.save(update_fields=["logo_data", "logo_content_type", "logo", "updated_at"])
        return self._to_entity(orm)

    def delete(self, org_id: UUID) -> None:
        Organization.objects.filter(pk=org_id).delete()

    @staticmethod
    def _to_entity(org: Organization) -> OrganizationEntity:
        logo_url = None
        if org.logo_data:
            logo_url = f"/api/v1/organizations/{org.id}/logo/"
        elif org.logo:
            try:
                logo_url = org.logo.url
            except Exception:
                logo_url = None
        return OrganizationEntity(
            id=org.id,
            name=org.name,
            slug=org.slug,
            plan=org.plan,
            created_at=org.created_at,
            updated_at=org.updated_at,
            description=org.description or "",
            industry=org.industry or "",
            website=org.website or "",
            phone=org.phone or "",
            address=org.address or "",
            business_context=org.business_context or {},
            logo_url=logo_url,
            onboarding_completed_at=org.onboarding_completed_at,
            country=org.country or "Liberia",
            base_currency=org.base_currency or "USD",
            timezone=org.timezone or "Africa/Monrovia",
            financial_year_start_month=org.financial_year_start_month or 1,
        )


class DjangoMembershipRepository(AbstractMembershipRepository):
    def get_by_id(self, membership_id: UUID) -> MembershipEntity | None:
        try:
            m = Membership.objects.select_related("user").get(pk=membership_id)
        except Membership.DoesNotExist:
            return None
        return self._to_entity(m)

    def get(self, user_id: UUID, organization_id: UUID) -> MembershipEntity | None:
        try:
            m = Membership.objects.select_related("user").get(
                user_id=user_id, organization_id=organization_id
            )
        except Membership.DoesNotExist:
            return None
        return self._to_entity(m)

    def list_for_organization(self, organization_id: UUID) -> list[MembershipEntity]:
        qs = Membership.objects.filter(organization_id=organization_id).select_related("user")
        return [self._to_entity(m) for m in qs]

    def count_for_organization(self, organization_id: UUID) -> int:
        return Membership.objects.filter(organization_id=organization_id).count()

    def create(self, *, user_id: UUID, organization_id: UUID, role: str) -> MembershipEntity:
        m = Membership.objects.create(
            user_id=user_id,
            organization_id=organization_id,
            role=role,
        )
        return self._to_entity(m)

    def update(self, membership: MembershipEntity) -> MembershipEntity:
        orm = Membership.objects.get(pk=membership.id)
        orm.role = membership.role
        orm.save(update_fields=["role", "updated_at"])
        return self._to_entity(orm)

    def delete(self, membership_id: UUID) -> None:
        Membership.objects.filter(pk=membership_id).delete()

    @staticmethod
    def _to_entity(m: Membership) -> MembershipEntity:
        user = m.user
        full_name = f"{user.first_name} {user.last_name}".strip()
        return MembershipEntity(
            id=m.id,
            user_id=m.user_id,
            organization_id=m.organization_id,
            role=m.role,
            created_at=m.created_at,
            updated_at=m.updated_at,
            user_email=user.email,
            full_name=full_name or user.email,
        )
