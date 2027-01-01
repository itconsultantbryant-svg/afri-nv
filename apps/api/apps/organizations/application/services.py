"""Organization application services."""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from PIL import Image

from apps.core.domain.exceptions import ValidationError
from apps.organizations.application.dto import (
    AddMemberDTO,
    CreateOrganizationDTO,
    InvitationDTO,
    MembershipDTO,
    OrganizationDTO,
    UpdateOrganizationDTO,
)
from apps.organizations.domain.entities import MembershipEntity, MembershipRole, OrganizationEntity
from apps.organizations.domain.exceptions import (
    AlreadyOrganizationMemberError,
    InsufficientRoleError,
    InvitationAlreadyAcceptedError,
    InvitationEmailMismatchError,
    InvitationExpiredError,
    InvitationNotFoundError,
    MembershipNotFoundError,
    NotOrganizationMemberError,
    OrganizationNotFoundError,
    OrganizationSlugExistsError,
)
from apps.organizations.domain.repositories import (
    AbstractMembershipRepository,
    AbstractOrganizationRepository,
)

_ADMIN_ROLES = {MembershipRole.OWNER, MembershipRole.ADMIN}

# Localization preferences (spec §23). Billing stays USD-only; base_currency
# is the organization's own reporting/transaction preference.
SUPPORTED_BASE_CURRENCIES = {"USD", "LRD", "GHS", "NGN", "SLE", "KES", "ZAR"}


def _validate_localization(country=None, base_currency=None, tz_name=None, fy_month=None) -> None:
    if country is not None and not (0 < len(str(country).strip()) <= 64):
        raise ValidationError("Country must be between 1 and 64 characters.")
    if base_currency is not None and str(base_currency).upper() not in SUPPORTED_BASE_CURRENCIES:
        raise ValidationError("Base currency must be one of: USD, LRD, GHS, NGN, SLE, KES, ZAR.")
    if tz_name is not None:
        from zoneinfo import available_timezones

        if str(tz_name) not in available_timezones():
            raise ValidationError("Timezone must be a valid IANA timezone (e.g. Africa/Monrovia).")
    if fy_month is not None and not (1 <= int(fy_month) <= 12):
        raise ValidationError("Financial year start month must be between 1 and 12.")


class OrganizationService:
    def __init__(
        self,
        org_repository: AbstractOrganizationRepository,
        membership_repository: AbstractMembershipRepository,
    ) -> None:
        self._orgs = org_repository
        self._memberships = membership_repository

    def create(self, actor_id: UUID, data: CreateOrganizationDTO) -> OrganizationDTO:
        if self._orgs.get_by_slug(data.slug):
            raise OrganizationSlugExistsError()
        _validate_localization(
            data.country, data.base_currency, data.timezone, data.financial_year_start_month
        )
        org = self._orgs.create(name=data.name, slug=data.slug, plan=data.plan)
        # Seed business profile + localization fields when provided at create time.
        org.country = data.country or "Liberia"
        org.base_currency = (data.base_currency or "USD").upper()
        org.timezone = data.timezone or "Africa/Monrovia"
        org.financial_year_start_month = int(data.financial_year_start_month or 1)
        if any([data.description, data.industry, data.website, data.phone, data.address]):
            org.description = data.description or ""
            org.industry = data.industry or ""
            org.website = data.website or ""
            org.phone = data.phone or ""
            org.address = data.address or ""
        org = self._orgs.update(org)
        self._memberships.create(
            user_id=actor_id,
            organization_id=org.id,
            role=MembershipRole.OWNER.value,
        )
        return self._org_dto(org, role=MembershipRole.OWNER.value)

    def ensure_default(
        self, user_id: UUID, *, display_name: str = "", workspace_name: str = ""
    ) -> OrganizationDTO:
        """Return the user's first org, creating a personal workspace if needed."""
        existing = self.list_for_user(user_id)
        if existing:
            return existing[0]

        base = (display_name or "Personal").strip() or "Personal"
        name = (workspace_name or "").strip()
        if not name:
            name = f"{base}'s Workspace" if base.lower() != "personal" else "Personal Workspace"
        slug_source = name if workspace_name else base
        slug_base = (
            "".join(ch.lower() if ch.isalnum() else "-" for ch in slug_source).strip("-")
            or "workspace"
        )
        slug = f"{slug_base}-{str(user_id).split('-')[0]}"
        # Collision-safe slug attempts
        for attempt in range(5):
            candidate = slug if attempt == 0 else f"{slug}-{attempt}"
            if self._orgs.get_by_slug(candidate) is None:
                return self.create(
                    user_id,
                    CreateOrganizationDTO(name=name, slug=candidate, plan="free"),
                )
        return self.create(
            user_id,
            CreateOrganizationDTO(name=name, slug=f"{slug}-{user_id.hex[:8]}", plan="free"),
        )

    def list_for_user(self, user_id: UUID) -> list[OrganizationDTO]:
        organizations: list[OrganizationDTO] = []
        for org in self._orgs.list_for_user(user_id):
            membership = self._memberships.get(user_id, org.id)
            organizations.append(self._org_dto(org, role=membership.role if membership else None))
        return organizations

    def get(self, actor_id: UUID, org_id: UUID) -> OrganizationDTO:
        membership = self._require_member(actor_id, org_id)
        org = self._orgs.get_by_id(org_id)
        if org is None:
            raise OrganizationNotFoundError()
        return self._org_dto(org, role=membership.role)

    def update(self, actor_id: UUID, org_id: UUID, data: UpdateOrganizationDTO) -> OrganizationDTO:
        membership = self._require_role(actor_id, org_id, _ADMIN_ROLES)
        org = self._orgs.get_by_id(org_id)
        if org is None:
            raise OrganizationNotFoundError()
        if data.name is not None:
            org.name = data.name
        if data.plan is not None:
            org.plan = data.plan
        if data.description is not None:
            org.description = data.description
        if data.industry is not None:
            org.industry = data.industry
        if data.website is not None:
            org.website = data.website
        if data.phone is not None:
            org.phone = data.phone
        if data.address is not None:
            org.address = data.address
        if data.business_context is not None:
            org.business_context = data.business_context
        _validate_localization(
            data.country, data.base_currency, data.timezone, data.financial_year_start_month
        )
        if data.country is not None:
            org.country = str(data.country).strip()
        if data.base_currency is not None:
            org.base_currency = str(data.base_currency).upper()
        if data.timezone is not None:
            org.timezone = str(data.timezone)
        if data.financial_year_start_month is not None:
            org.financial_year_start_month = int(data.financial_year_start_month)
        if data.onboarding_completed is True:
            org.onboarding_completed_at = timezone.now()
        elif data.onboarding_completed is False:
            org.onboarding_completed_at = None
        return self._org_dto(self._orgs.update(org), role=membership.role)

    def update_logo(self, actor_id: UUID, org_id: UUID, uploaded) -> OrganizationDTO:
        """Attach a business logo used by marketing and AI agents."""
        membership = self._require_role(actor_id, org_id, _ADMIN_ROLES)
        if int(getattr(uploaded, "size", 0) or 0) > 5 * 1024 * 1024:
            raise ValidationError("Logo must be 5 MB or smaller.")
        try:
            image = Image.open(uploaded)
            # Trust the decoded image format, not the client-supplied
            # Content-Type (browsers/file pickers often send octet-stream).
            if image.format not in {"PNG", "JPEG", "WEBP"}:
                raise ValidationError("Logo must be a PNG, JPEG, or WebP image.")
            width, height = image.size
            if width < 32 or height < 32 or width > 4096 or height > 4096:
                raise ValidationError("Logo dimensions must be between 32x32 and 4096x4096 pixels.")
            image.verify()
            uploaded.seek(0)
        except ValidationError:
            raise
        except Exception as exc:
            raise ValidationError("Logo is not a valid image.") from exc
        try:
            uploaded.seek(0)
            data = uploaded.read()
            content_type = {
                "PNG": "image/png",
                "JPEG": "image/jpeg",
                "WEBP": "image/webp",
            }.get(str(image.format or "").upper(), "application/octet-stream")
            return self._org_dto(
                self._orgs.set_logo_data(org_id, data, content_type),
                role=membership.role,
            )
        except Exception as exc:
            raise ValidationError("Logo could not be stored. Try again.") from exc

    def delete(self, actor_id: UUID, org_id: UUID) -> None:
        self._require_role(actor_id, org_id, {MembershipRole.OWNER})
        if self._orgs.get_by_id(org_id) is None:
            raise OrganizationNotFoundError()
        self._orgs.delete(org_id)

    def list_members(self, actor_id: UUID, org_id: UUID) -> list[MembershipDTO]:
        self._require_member(actor_id, org_id)
        return [self._membership_dto(m) for m in self._memberships.list_for_organization(org_id)]

    # Invitations -----------------------------------------------------------
    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def _invite_url(token: str) -> str:
        base = (getattr(settings, "FRONTEND_URL", "") or "").rstrip("/")
        return f"{base}/invite?token={token}"

    @staticmethod
    def _invitation_status(invitation, now) -> str:
        if invitation.accepted_at is not None:
            return "accepted"
        if invitation.expires_at <= now:
            return "expired"
        return "pending"

    def create_invitation(self, actor_id: UUID, org_id: UUID, data: AddMemberDTO) -> InvitationDTO:
        """Create a single-use invite link instead of a temporary password."""
        from apps.accounts.application.mailers import send_organization_invite
        from apps.accounts.infrastructure.models import User
        from apps.organizations.infrastructure.models import Invitation

        self._require_role(actor_id, org_id, _ADMIN_ROLES)
        org = self._orgs.get_by_id(org_id)
        if org is None:
            raise OrganizationNotFoundError()

        email = (data.email or "").strip().lower()
        if not email:
            raise ValidationError("Email is required to invite a team member.")
        role = data.role or MembershipRole.MEMBER.value
        if role not in {item.value for item in MembershipRole}:
            raise ValidationError("Unknown role.")

        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user and self._memberships.get(existing_user.id, org_id):
            raise AlreadyOrganizationMemberError()

        now = timezone.now()
        expiry_days = max(1, int(getattr(settings, "INVITATION_EXPIRY_DAYS", 7) or 7))
        raw_token = secrets.token_urlsafe(32)

        with transaction.atomic():
            # Replace any earlier pending invite for the same address.
            Invitation.objects.filter(
                organization_id=org_id,
                email__iexact=email,
                accepted_at__isnull=True,
            ).delete()
            invitation = Invitation.objects.create(
                organization_id=org_id,
                email=email,
                role=role,
                full_name=(data.full_name or "").strip()[:255],
                token_hash=self._hash_token(raw_token),
                invited_by_id=actor_id,
                expires_at=now + timedelta(days=expiry_days),
            )

        invite_url = self._invite_url(raw_token)
        send_organization_invite(
            to_email=email,
            org_name=org.name,
            invite_url=invite_url,
            expires_days=expiry_days,
        )
        return self._invitation_dto(
            invitation,
            organization_name=org.name,
            invite_url=invite_url,
        )

    def list_invitations(self, actor_id: UUID, org_id: UUID) -> list[InvitationDTO]:
        from apps.organizations.infrastructure.models import Invitation

        self._require_role(actor_id, org_id, _ADMIN_ROLES)
        invitations = Invitation.objects.filter(organization_id=org_id).select_related(
            "organization"
        )[:200]
        return [
            self._invitation_dto(inv, organization_name=inv.organization.name)
            for inv in invitations
        ]

    def get_invitation(self, token: str) -> InvitationDTO:
        from apps.organizations.infrastructure.models import Invitation

        if not token:
            raise InvitationNotFoundError()
        invitation = (
            Invitation.objects.filter(token_hash=self._hash_token(token))
            .select_related("organization")
            .first()
        )
        if invitation is None:
            raise InvitationNotFoundError()
        return self._invitation_dto(invitation, organization_name=invitation.organization.name)

    def revoke_invitation(self, actor_id: UUID, org_id: UUID, invitation_id: UUID) -> None:
        from apps.organizations.infrastructure.models import Invitation

        self._require_role(actor_id, org_id, _ADMIN_ROLES)
        invitation = Invitation.objects.filter(pk=invitation_id, organization_id=org_id).first()
        if invitation is None:
            raise InvitationNotFoundError()
        if invitation.accepted_at is not None:
            raise ValidationError("Accepted invitations cannot be revoked.")
        invitation.delete()

    def accept_invitation(self, user_id: UUID, token: str) -> OrganizationDTO:
        from apps.accounts.infrastructure.models import User
        from apps.organizations.infrastructure.models import Invitation

        if not token:
            raise InvitationNotFoundError()
        invitation = (
            Invitation.objects.filter(token_hash=self._hash_token(token))
            .select_related("organization")
            .first()
        )
        if invitation is None:
            raise InvitationNotFoundError()
        now = timezone.now()
        if invitation.accepted_at is not None:
            raise InvitationAlreadyAcceptedError()
        if invitation.expires_at <= now:
            raise InvitationExpiredError()

        user = User.objects.filter(pk=user_id).first()
        if user is None:
            raise NotOrganizationMemberError()
        if (user.email or "").lower() != invitation.email.lower():
            raise InvitationEmailMismatchError()

        with transaction.atomic():
            existing = self._memberships.get(user_id, invitation.organization_id)
            if existing is None:
                self._memberships.create(
                    user_id=user_id,
                    organization_id=invitation.organization_id,
                    role=invitation.role,
                )
            invitation.accepted_at = now
            invitation.accepted_by_id = user_id
            invitation.save(update_fields=["accepted_at", "accepted_by", "updated_at"])

        org = self._orgs.get_by_id(invitation.organization_id)
        if org is None:
            raise OrganizationNotFoundError()
        membership = self._memberships.get(user_id, invitation.organization_id)
        return self._org_dto(org, role=membership.role if membership else invitation.role)

    def update_member_role(
        self, actor_id: UUID, org_id: UUID, membership_id: UUID, role: str
    ) -> MembershipDTO:
        self._require_role(actor_id, org_id, _ADMIN_ROLES)
        if role not in {item.value for item in MembershipRole}:
            raise ValidationError("Unknown role.")
        membership = self._memberships.get_by_id(membership_id)
        if membership is None or membership.organization_id != org_id:
            raise MembershipNotFoundError()
        if membership.role == MembershipRole.OWNER.value and role != membership.role:
            owners = [
                member
                for member in self._memberships.list_for_organization(org_id)
                if member.role == MembershipRole.OWNER.value
            ]
            if len(owners) <= 1:
                raise ValidationError("Keep at least one owner in the workspace.")
        membership.role = role
        return self._membership_dto(self._memberships.update(membership))

    def remove_member(self, actor_id: UUID, org_id: UUID, membership_id: UUID) -> None:
        self._require_role(actor_id, org_id, _ADMIN_ROLES)
        membership = self._memberships.get_by_id(membership_id)
        if membership is None or membership.organization_id != org_id:
            raise MembershipNotFoundError()
        if membership.role == MembershipRole.OWNER.value:
            owners = [
                member
                for member in self._memberships.list_for_organization(org_id)
                if member.role == MembershipRole.OWNER.value
            ]
            if len(owners) <= 1:
                raise ValidationError("Keep at least one owner in the workspace.")
        self._memberships.delete(membership_id)

    def _require_member(self, user_id: UUID, org_id: UUID) -> MembershipEntity:
        membership = self._memberships.get(user_id, org_id)
        if membership is None:
            raise NotOrganizationMemberError()
        return membership

    def _require_role(
        self, user_id: UUID, org_id: UUID, roles: set[MembershipRole]
    ) -> MembershipEntity:
        membership = self._require_member(user_id, org_id)
        if membership.role not in {r.value for r in roles}:
            raise InsufficientRoleError()
        return membership

    @staticmethod
    def _org_dto(org: OrganizationEntity, role: str | None = None) -> OrganizationDTO:
        return OrganizationDTO(
            id=org.id,
            name=org.name,
            slug=org.slug,
            plan=org.plan,
            created_at=org.created_at,
            updated_at=org.updated_at,
            description=org.description,
            industry=org.industry,
            website=org.website,
            phone=org.phone,
            address=org.address,
            business_context=org.business_context or {},
            logo_url=org.logo_url,
            onboarding_completed_at=org.onboarding_completed_at,
            role=role,
            country=org.country or "Liberia",
            base_currency=org.base_currency or "USD",
            timezone=org.timezone or "Africa/Monrovia",
            financial_year_start_month=org.financial_year_start_month or 1,
        )

    @staticmethod
    def _membership_dto(m: MembershipEntity) -> MembershipDTO:
        return MembershipDTO(
            id=m.id,
            user_id=m.user_id,
            organization_id=m.organization_id,
            role=m.role,
            created_at=m.created_at,
            updated_at=m.updated_at,
            user_email=m.user_email,
            full_name=m.full_name,
        )

    @staticmethod
    def _invitation_dto(
        invitation,
        *,
        organization_name: str = "",
        invite_url: str = "",
    ) -> InvitationDTO:
        return InvitationDTO(
            id=invitation.id,
            organization_id=invitation.organization_id,
            email=invitation.email,
            role=invitation.role,
            full_name=invitation.full_name,
            status=OrganizationService._invitation_status(invitation, timezone.now()),
            expires_at=invitation.expires_at,
            created_at=invitation.created_at,
            invited_by_id=invitation.invited_by_id,
            accepted_at=invitation.accepted_at,
            accepted_by_id=invitation.accepted_by_id,
            organization_name=organization_name,
            invite_url=invite_url,
        )
