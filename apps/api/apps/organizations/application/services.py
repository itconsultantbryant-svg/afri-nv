"""Organization application services."""

from __future__ import annotations

from uuid import UUID

from django.utils import timezone
from PIL import Image

from apps.core.domain.exceptions import ValidationError
from apps.organizations.application.dto import (
    AddMemberDTO,
    CreateOrganizationDTO,
    MembershipDTO,
    OrganizationDTO,
    UpdateOrganizationDTO,
)
from apps.organizations.domain.entities import MembershipEntity, MembershipRole, OrganizationEntity
from apps.organizations.domain.exceptions import (
    InsufficientRoleError,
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
        org = self._orgs.create(name=data.name, slug=data.slug, plan=data.plan)
        # Seed business profile fields when provided at create time.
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
        return self._org_dto(org)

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
        return [self._org_dto(o) for o in self._orgs.list_for_user(user_id)]

    def get(self, actor_id: UUID, org_id: UUID) -> OrganizationDTO:
        self._require_member(actor_id, org_id)
        org = self._orgs.get_by_id(org_id)
        if org is None:
            raise OrganizationNotFoundError()
        return self._org_dto(org)

    def update(self, actor_id: UUID, org_id: UUID, data: UpdateOrganizationDTO) -> OrganizationDTO:
        self._require_role(actor_id, org_id, _ADMIN_ROLES)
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
        if data.onboarding_completed is True:
            org.onboarding_completed_at = timezone.now()
        elif data.onboarding_completed is False:
            org.onboarding_completed_at = None
        return self._org_dto(self._orgs.update(org))

    def update_logo(self, actor_id: UUID, org_id: UUID, uploaded) -> OrganizationDTO:
        """Attach a business logo used by marketing and AI agents."""
        self._require_role(actor_id, org_id, _ADMIN_ROLES)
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
            return self._org_dto(self._orgs.set_logo_data(org_id, data, content_type))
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

    def add_member(self, actor_id: UUID, org_id: UUID, data: AddMemberDTO) -> MembershipDTO:
        self._require_role(actor_id, org_id, _ADMIN_ROLES)
        if self._orgs.get_by_id(org_id) is None:
            raise OrganizationNotFoundError()

        email = (data.email or "").strip().lower()
        if not email:
            raise ValidationError("Email is required to add a team member.")
        from apps.accounts.infrastructure.models import User

        user = User.objects.filter(email__iexact=email).first()
        temporary_password = ""
        if user is None:
            temporary_password = self._generate_password()
            first_name, _, last_name = (data.full_name or "").strip().partition(" ")
            user = User.objects.create_user(
                email=email,
                password=temporary_password,
                first_name=first_name[:150],
                last_name=last_name[:150],
            )

        existing = self._memberships.get(user.id, org_id)
        if existing:
            return self._membership_dto(existing)
        membership = self._memberships.create(
            user_id=user.id,
            organization_id=org_id,
            role=data.role,
        )
        result = self._membership_dto(membership)
        result.temporary_password = temporary_password
        return result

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

    @staticmethod
    def _generate_password() -> str:
        import secrets
        import string

        alphabet = string.ascii_letters + string.digits + "!@#$%"
        return "".join(secrets.choice(alphabet) for _ in range(14))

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
    def _org_dto(org: OrganizationEntity) -> OrganizationDTO:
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
