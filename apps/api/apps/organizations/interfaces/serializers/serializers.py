"""Organization serializers."""

from __future__ import annotations

from rest_framework import serializers

from apps.organizations.application.dto import InvitationDTO, MembershipDTO, OrganizationDTO
from apps.organizations.domain.entities import MembershipRole, Plan


class OrganizationWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    slug = serializers.SlugField(max_length=100)
    plan = serializers.ChoiceField(choices=[p.value for p in Plan], default=Plan.FREE.value)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    industry = serializers.CharField(required=False, allow_blank=True, max_length=128, default="")
    website = serializers.URLField(required=False, allow_blank=True, default="")
    phone = serializers.CharField(required=False, allow_blank=True, max_length=64, default="")
    address = serializers.CharField(required=False, allow_blank=True, default="")
    country = serializers.CharField(
        required=False, allow_blank=True, default="Liberia", max_length=64
    )
    base_currency = serializers.ChoiceField(
        choices=["USD", "LRD", "GHS", "NGN", "SLE", "KES", "ZAR"], required=False, default="USD"
    )
    timezone = serializers.CharField(
        required=False, allow_blank=True, default="Africa/Monrovia", max_length=64
    )
    financial_year_start_month = serializers.IntegerField(
        required=False, default=1, min_value=1, max_value=12
    )


class OrganizationUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    plan = serializers.ChoiceField(choices=[p.value for p in Plan], required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    industry = serializers.CharField(required=False, allow_blank=True, max_length=128)
    website = serializers.CharField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=64)
    address = serializers.CharField(required=False, allow_blank=True)
    business_context = serializers.DictField(required=False)
    onboarding_completed = serializers.BooleanField(required=False)
    country = serializers.CharField(required=False, allow_blank=True, max_length=64)
    base_currency = serializers.ChoiceField(
        choices=["USD", "LRD", "GHS", "NGN", "SLE", "KES", "ZAR"], required=False
    )
    timezone = serializers.CharField(required=False, allow_blank=True, max_length=64)
    financial_year_start_month = serializers.IntegerField(required=False, min_value=1, max_value=12)


class OrganizationSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.SlugField()
    plan = serializers.CharField()
    description = serializers.CharField(required=False, allow_blank=True)
    industry = serializers.CharField(required=False, allow_blank=True)
    website = serializers.CharField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    business_context = serializers.DictField(required=False)
    country = serializers.CharField(required=False, allow_blank=True)
    base_currency = serializers.CharField(required=False, allow_blank=True)
    timezone = serializers.CharField(required=False, allow_blank=True)
    financial_year_start_month = serializers.IntegerField(required=False)
    logo_url = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    onboarding_completed_at = serializers.DateTimeField(required=False, allow_null=True)
    onboarding_completed = serializers.BooleanField(required=False)
    role = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()

    def to_representation(self, instance: OrganizationDTO | dict) -> dict:
        if isinstance(instance, OrganizationDTO):
            return {
                "id": str(instance.id),
                "name": instance.name,
                "slug": instance.slug,
                "plan": instance.plan,
                "description": instance.description,
                "industry": instance.industry,
                "website": instance.website,
                "phone": instance.phone,
                "address": instance.address,
                "business_context": instance.business_context or {},
                "country": instance.country,
                "base_currency": instance.base_currency,
                "timezone": instance.timezone,
                "financial_year_start_month": instance.financial_year_start_month,
                "logo_url": instance.logo_url,
                "onboarding_completed_at": instance.onboarding_completed_at,
                "onboarding_completed": instance.onboarding_completed_at is not None,
                "role": instance.role,
                "created_at": instance.created_at,
                "updated_at": instance.updated_at,
            }
        return super().to_representation(instance)


class AddMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    role = serializers.ChoiceField(
        choices=[r.value for r in MembershipRole],
        default=MembershipRole.MEMBER.value,
    )


class UpdateMemberRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=[r.value for r in MembershipRole], required=False)
    custom_role_id = serializers.UUIDField(required=False, allow_null=True)


class MembershipSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    user_id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    role = serializers.CharField()
    custom_role_id = serializers.UUIDField(required=False, allow_null=True)
    custom_role_name = serializers.CharField(required=False, allow_blank=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    user_email = serializers.CharField(required=False, allow_blank=True)
    full_name = serializers.CharField(required=False, allow_blank=True)

    def to_representation(self, instance: MembershipDTO | dict) -> dict:
        if isinstance(instance, MembershipDTO):
            return {
                "id": str(instance.id),
                "user_id": str(instance.user_id),
                "organization_id": str(instance.organization_id),
                "role": instance.role,
                "created_at": instance.created_at,
                "updated_at": instance.updated_at,
                "user_email": instance.user_email,
                "full_name": instance.full_name,
            }
        return super().to_representation(instance)


class InvitationCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    role = serializers.ChoiceField(
        choices=[r.value for r in MembershipRole],
        default=MembershipRole.MEMBER.value,
    )


class InvitationSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    organization_name = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField()
    role = serializers.CharField()
    full_name = serializers.CharField(required=False, allow_blank=True)
    status = serializers.CharField()
    expires_at = serializers.DateTimeField()
    accepted_at = serializers.DateTimeField(required=False, allow_null=True)
    created_at = serializers.DateTimeField()
    invite_url = serializers.CharField(required=False, allow_blank=True)

    def to_representation(self, instance: InvitationDTO | dict) -> dict:
        if isinstance(instance, InvitationDTO):
            return {
                "id": str(instance.id),
                "organization_id": str(instance.organization_id),
                "organization_name": instance.organization_name,
                "email": instance.email,
                "role": instance.role,
                "full_name": instance.full_name,
                "status": instance.status,
                "expires_at": instance.expires_at,
                "accepted_at": instance.accepted_at,
                "created_at": instance.created_at,
                # Raw invite URL is returned only when the invite is created.
                "invite_url": instance.invite_url,
            }
        return super().to_representation(instance)


class AcceptInvitationSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=256)


class OrganizationRoleSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    organization_id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(max_length=64)
    key = serializers.SlugField(max_length=64, required=False, allow_blank=True)
    description = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    permissions = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    is_system = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class OrganizationRoleWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=64)
    key = serializers.SlugField(max_length=64, required=False, allow_blank=True)
    description = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    permissions = serializers.ListField(child=serializers.CharField(), required=False, default=list)
