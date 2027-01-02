"""Organization API views."""

from __future__ import annotations

from uuid import UUID

from django.conf import settings
from django.http import HttpResponse, HttpResponseNotFound
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import NotFoundError, ValidationError
from apps.core.permissions import OrgRolePermission
from apps.organizations.application.dto import (
    AddMemberDTO,
    CreateOrganizationDTO,
    UpdateOrganizationDTO,
)
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.interfaces.serializers.serializers import (
    AcceptInvitationSerializer,
    InvitationCreateSerializer,
    InvitationSerializer,
    MembershipSerializer,
    OrganizationSerializer,
    OrganizationUpdateSerializer,
    OrganizationWriteSerializer,
    UpdateMemberRoleSerializer,
)


def _bootstrap_payload(user_id: UUID, org_id: UUID | None = None) -> dict:
    service = get_organization_service()
    organizations = service.list_for_user(user_id)
    org = service.get(user_id, org_id) if org_id else (organizations[0] if organizations else None)
    if org is None:
        return {
            "organization": None,
            "subscription_status": "none",
            "trial_end": None,
            "payment_method_ready": False,
            "profile_complete": False,
            "next_step": "organization",
        }

    from apps.billing.infrastructure.models import Subscription

    subscription = (
        Subscription.objects.filter(organization_id=org.id)
        .exclude(status=Subscription.Status.CANCELLED)
        .select_related("plan")
        .order_by("-created_at")
        .first()
    )
    now = timezone.now()
    trial_active = bool(
        subscription
        and subscription.status == Subscription.Status.TRIALING
        and subscription.trial_end
        and subscription.trial_end > now
    )
    grace_active = bool(
        subscription
        and subscription.status == Subscription.Status.PAST_DUE
        and subscription.grace_period_ends_at
        and subscription.grace_period_ends_at > now
    )
    entitlement_active = bool(
        subscription
        and (subscription.status == Subscription.Status.ACTIVE or trial_active or grace_active)
    )
    cardless_trial_ready = bool(
        trial_active and not getattr(settings, "TRIAL_REQUIRES_CARD", False)
    )
    payment_ready = bool(
        cardless_trial_ready
        or (
            subscription
            and subscription.payment_method_ref
            and (
                (subscription.payment_method == "card" and subscription.auto_charge)
                or (
                    (subscription.status == Subscription.Status.ACTIVE or grace_active)
                    and subscription.payment_method in {"mtn_momo", "orange_money"}
                )
                or (grace_active and subscription.payment_method)
            )
        )
    )
    required_profile = bool(org.name and org.industry and org.description and org.logo_url)
    profile_complete = bool(org.onboarding_completed_at or required_profile)
    if (
        profile_complete
        and not org.onboarding_completed_at
        and entitlement_active
        and payment_ready
    ):
        service.update(user_id, org.id, UpdateOrganizationDTO(onboarding_completed=True))
        org = service.get(user_id, org.id)

    next_step = "dashboard"
    if not entitlement_active or not payment_ready:
        next_step = "trial"
    elif not profile_complete:
        next_step = "profile"
    return {
        "organization": OrganizationSerializer(org).data,
        "subscription_status": subscription.status if subscription else "none",
        "trial_end": subscription.trial_end if subscription else None,
        "grace_period_ends_at": subscription.grace_period_ends_at if subscription else None,
        "payment_method_ready": payment_ready,
        "entitlement_active": entitlement_active,
        "profile_complete": profile_complete,
        "next_step": next_step,
    }


class OrganizationBootstrapView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["organizations"])
    def get(self, request: Request) -> Response:
        raw_org_id = request.query_params.get("organization_id")
        try:
            org_id = UUID(raw_org_id) if raw_org_id else None
        except ValueError as exc:
            raise ValidationError("organization_id must be a valid UUID.") from exc
        return Response(_bootstrap_payload(request.user.id, org_id))


class CompleteOnboardingView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["organizations"])
    def post(self, request: Request, org_id: UUID) -> Response:
        state = _bootstrap_payload(request.user.id, org_id)
        if not state.get("entitlement_active") or not state.get("payment_method_ready"):
            raise ValidationError("Complete card or mobile-money payment before continuing.")
        org = get_organization_service().get(request.user.id, org_id)
        missing = [
            label
            for label, value in (
                ("organization name", org.name),
                ("industry", org.industry),
                ("business description", org.description),
                ("logo", org.logo_url),
            )
            if not value
        ]
        if missing:
            raise ValidationError(f"Complete required business fields: {', '.join(missing)}.")
        updated = get_organization_service().update(
            request.user.id,
            org_id,
            UpdateOrganizationDTO(onboarding_completed=True),
        )
        return Response(
            {
                "organization": OrganizationSerializer(updated).data,
                "profile_complete": True,
                "next_step": "dashboard",
            }
        )


class OrganizationListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(responses={200: OrganizationSerializer(many=True)}, tags=["organizations"])
    def get(self, request: Request) -> Response:
        service = get_organization_service()
        orgs = service.list_for_user(request.user.id)
        return Response(OrganizationSerializer(orgs, many=True).data)

    @extend_schema(
        request=OrganizationWriteSerializer,
        responses={201: OrganizationSerializer},
        tags=["organizations"],
    )
    def post(self, request: Request) -> Response:
        serializer = OrganizationWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_organization_service()
        org = service.create(
            request.user.id,
            CreateOrganizationDTO(
                name=data["name"],
                slug=data["slug"],
                plan=data.get("plan", "free"),
                description=data.get("description", ""),
                industry=data.get("industry", ""),
                website=data.get("website", ""),
                phone=data.get("phone", ""),
                address=data.get("address", ""),
                country=data.get("country") or "Liberia",
                base_currency=data.get("base_currency") or "USD",
                timezone=data.get("timezone") or "Africa/Monrovia",
                financial_year_start_month=data.get("financial_year_start_month") or 1,
            ),
        )
        return Response(OrganizationSerializer(org).data, status=status.HTTP_201_CREATED)


class OrganizationDetailView(APIView):
    permission_classes = [OrgRolePermission]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(responses={200: OrganizationSerializer}, tags=["organizations"])
    def get(self, request: Request, org_id: UUID) -> Response:
        service = get_organization_service()
        org = service.get(request.user.id, org_id)
        return Response(OrganizationSerializer(org).data)

    @extend_schema(
        request=OrganizationUpdateSerializer,
        responses={200: OrganizationSerializer},
        tags=["organizations"],
    )
    def patch(self, request: Request, org_id: UUID) -> Response:
        service = get_organization_service()
        if request.FILES.get("logo"):
            org = service.update_logo(request.user.id, org_id, request.FILES["logo"])
            # Also apply any accompanying text fields.
            text = {k: v for k, v in request.data.items() if k != "logo"}
            if text:
                serializer = OrganizationUpdateSerializer(data=text, partial=True)
                serializer.is_valid(raise_exception=True)
                org = service.update(
                    request.user.id,
                    org_id,
                    UpdateOrganizationDTO(**serializer.validated_data),
                )
            return Response(OrganizationSerializer(org).data)

        serializer = OrganizationUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        org = service.update(
            request.user.id,
            org_id,
            UpdateOrganizationDTO(**serializer.validated_data),
        )
        return Response(OrganizationSerializer(org).data)

    @extend_schema(responses={204: None}, tags=["organizations"])
    def delete(self, request: Request, org_id: UUID) -> Response:
        service = get_organization_service()
        service.delete(request.user.id, org_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrganizationLogoView(APIView):
    """Serve the durable DB-backed organization logo (public brand asset)."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(tags=["organizations"])
    def get(self, request: Request, org_id: UUID) -> HttpResponse:
        from apps.organizations.infrastructure.models import Organization

        org = Organization.objects.filter(pk=org_id).first()
        if org is None:
            return HttpResponseNotFound("Organization not found.")
        if org.logo_data:
            response = HttpResponse(
                bytes(org.logo_data),
                content_type=org.logo_content_type or "application/octet-stream",
            )
            response["Cache-Control"] = "public, max-age=86400"
            return response
        if org.logo:
            try:
                with org.logo.open("rb") as handle:
                    data = handle.read()
            except Exception:
                return HttpResponseNotFound("Logo not found.")
            response = HttpResponse(data, content_type="application/octet-stream")
            response["Cache-Control"] = "public, max-age=86400"
            return response
        return HttpResponseNotFound("Logo not found.")


class MembershipListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(responses={200: MembershipSerializer(many=True)}, tags=["organizations"])
    def get(self, request: Request, org_id: UUID) -> Response:
        service = get_organization_service()
        members = service.list_members(request.user.id, org_id)
        return Response(MembershipSerializer(members, many=True).data)

    @extend_schema(
        request=InvitationCreateSerializer,
        responses={201: InvitationSerializer},
        tags=["organizations"],
    )
    def post(self, request: Request, org_id: UUID) -> Response:
        serializer = InvitationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_organization_service()
        invitation = service.create_invitation(
            request.user.id,
            org_id,
            AddMemberDTO(
                email=data["email"],
                role=data.get("role", "member"),
                full_name=data.get("full_name", ""),
            ),
        )
        return Response(
            InvitationSerializer(invitation).data,
            status=status.HTTP_201_CREATED,
        )


class InvitationListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(
        responses={200: InvitationSerializer(many=True)},
        tags=["organizations"],
    )
    def get(self, request: Request, org_id: UUID) -> Response:
        invitations = get_organization_service().list_invitations(request.user.id, org_id)
        return Response(InvitationSerializer(invitations, many=True).data)

    @extend_schema(
        request=InvitationCreateSerializer,
        responses={201: InvitationSerializer},
        tags=["organizations"],
    )
    def post(self, request: Request, org_id: UUID) -> Response:
        serializer = InvitationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        invitation = get_organization_service().create_invitation(
            request.user.id,
            org_id,
            AddMemberDTO(
                email=data["email"],
                role=data.get("role", "member"),
                full_name=data.get("full_name", ""),
            ),
        )
        return Response(
            InvitationSerializer(invitation).data,
            status=status.HTTP_201_CREATED,
        )


class InvitationDetailView(APIView):
    """Public preview of an invite token (no token or org secrets leaked)."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(responses={200: InvitationSerializer}, tags=["organizations"])
    def get(self, request: Request, token: str) -> Response:
        invitation = get_organization_service().get_invitation(token)
        return Response(InvitationSerializer(invitation).data)


class AcceptInvitationView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(
        request=AcceptInvitationSerializer,
        responses={200: OrganizationSerializer},
        tags=["organizations"],
    )
    def post(self, request: Request) -> Response:
        serializer = AcceptInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        org = get_organization_service().accept_invitation(
            request.user.id, serializer.validated_data["token"]
        )
        return Response(OrganizationSerializer(org).data)


class InvitationRevokeView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(responses={204: None}, tags=["organizations"])
    def delete(self, request: Request, org_id: UUID, invitation_id: UUID) -> Response:
        get_organization_service().revoke_invitation(request.user.id, org_id, invitation_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MembershipDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(
        request=UpdateMemberRoleSerializer,
        responses={200: MembershipSerializer},
        tags=["organizations"],
    )
    def patch(self, request: Request, org_id: UUID, membership_id: UUID) -> Response:
        serializer = UpdateMemberRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_organization_service()
        # legacy role update
        if data.get("role"):
            membership = service.update_member_role(
                request.user.id, org_id, membership_id, data["role"]
            )
        else:
            # no-op fetch to validate access
            membership = (
                service.update_member_role(
                    request.user.id,
                    org_id,
                    membership_id,
                    service._memberships.get(request.user.id, org_id).role,
                )
                if False
                else None
            )
        # custom role assignment (additive)
        if "custom_role_id" in data:
            from apps.organizations.infrastructure.models import (
                Membership as MembershipModel,
                OrganizationRole,
            )

            actor = service._memberships.get(request.user.id, org_id)
            if actor is None:
                from apps.organizations.domain.exceptions import NotOrganizationMemberError

                raise NotOrganizationMemberError()
            if actor.role not in {"owner", "admin"}:
                from apps.core.domain.exceptions import PermissionDeniedError

                raise PermissionDeniedError("Only owners/admins can assign roles.")
            target = MembershipModel.objects.filter(
                pk=membership_id, organization_id=org_id
            ).first()
            if target is None:
                raise NotFoundError("Membership not found.")
            custom_role_id = data.get("custom_role_id")
            if custom_role_id:
                role_obj = OrganizationRole.objects.filter(
                    pk=custom_role_id, organization_id=org_id
                ).first()
                if role_obj is None:
                    raise NotFoundError("Custom role not found.")
                target.custom_role = role_obj
            else:
                target.custom_role = None
            if data.get("role"):
                target.role = data["role"]
            target.save(update_fields=["custom_role", "role", "updated_at"])
            return Response(
                {
                    "id": str(target.id),
                    "user_id": str(target.user_id),
                    "organization_id": str(target.organization_id),
                    "role": target.role,
                    "custom_role_id": str(target.custom_role_id) if target.custom_role_id else None,
                }
            )
        if membership is None:
            raise ValidationError("role or custom_role_id is required.")
        return Response(MembershipSerializer(membership).data)

    @extend_schema(responses={204: None}, tags=["organizations"])
    def delete(self, request: Request, org_id: UUID, membership_id: UUID) -> Response:
        service = get_organization_service()
        service.remove_member(request.user.id, org_id, membership_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrganizationRoleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, org_id: UUID) -> Response:
        from apps.organizations.domain.permissions import PERMISSIONS
        from apps.organizations.infrastructure.models import OrganizationRole

        membership = get_organization_service()._memberships.get(request.user.id, org_id)
        if membership is None:
            from apps.organizations.domain.exceptions import NotOrganizationMemberError

            raise NotOrganizationMemberError()
        roles = OrganizationRole.objects.filter(organization_id=org_id)
        return Response(
            {
                "roles": [
                    {
                        "id": str(r.id),
                        "organization_id": str(r.organization_id),
                        "name": r.name,
                        "key": r.key,
                        "description": r.description,
                        "permissions": r.permissions or [],
                        "is_system": r.is_system,
                        "created_at": r.created_at,
                        "updated_at": r.updated_at,
                    }
                    for r in roles
                ],
                "available_permissions": sorted(PERMISSIONS.keys()),
            }
        )

    def post(self, request: Request, org_id: UUID) -> Response:
        from django.utils.text import slugify

        from apps.core.domain.exceptions import PermissionDeniedError
        from apps.organizations.domain.permissions import PERMISSIONS
        from apps.organizations.infrastructure.models import OrganizationRole
        from apps.organizations.interfaces.serializers.serializers import (
            OrganizationRoleWriteSerializer,
        )

        membership = get_organization_service()._memberships.get(request.user.id, org_id)
        if membership is None:
            from apps.organizations.domain.exceptions import NotOrganizationMemberError

            raise NotOrganizationMemberError()
        if membership.role not in {"owner", "admin"}:
            raise PermissionDeniedError("Only owners/admins can manage custom roles.")
        serializer = OrganizationRoleWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        key = (data.get("key") or slugify(data["name"]))[:64]
        if not key:
            raise ValidationError("Role key is required.")
        unknown = [p for p in (data.get("permissions") or []) if p != "*" and p not in PERMISSIONS]
        if unknown:
            raise ValidationError(f"Unknown permissions: {', '.join(unknown[:10])}")
        if OrganizationRole.objects.filter(organization_id=org_id, key=key).exists():
            raise ValidationError("A role with this key already exists.")
        role = OrganizationRole.objects.create(
            organization_id=org_id,
            name=data["name"],
            key=key,
            description=data.get("description", ""),
            permissions=data.get("permissions") or [],
        )
        return Response(
            {
                "id": str(role.id),
                "name": role.name,
                "key": role.key,
                "permissions": role.permissions,
                "description": role.description,
            },
            status=status.HTTP_201_CREATED,
        )


class OrganizationRoleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request: Request, org_id: UUID, role_id: UUID) -> Response:
        from apps.core.domain.exceptions import PermissionDeniedError
        from apps.organizations.domain.permissions import PERMISSIONS
        from apps.organizations.infrastructure.models import OrganizationRole
        from apps.organizations.interfaces.serializers.serializers import (
            OrganizationRoleWriteSerializer,
        )

        membership = get_organization_service()._memberships.get(request.user.id, org_id)
        if membership is None:
            from apps.organizations.domain.exceptions import NotOrganizationMemberError

            raise NotOrganizationMemberError()
        if membership.role not in {"owner", "admin"}:
            raise PermissionDeniedError("Only owners/admins can manage custom roles.")
        role = OrganizationRole.objects.filter(organization_id=org_id, pk=role_id).first()
        if role is None:
            raise NotFoundError("Role not found.")
        if role.is_system:
            raise ValidationError("System roles cannot be modified.")
        serializer = OrganizationRoleWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if "permissions" in data:
            unknown = [
                p for p in (data.get("permissions") or []) if p != "*" and p not in PERMISSIONS
            ]
            if unknown:
                raise ValidationError(f"Unknown permissions: {', '.join(unknown[:10])}")
            role.permissions = data.get("permissions") or []
        if "name" in data:
            role.name = data["name"]
        if "description" in data:
            role.description = data.get("description", "")
        role.save()
        return Response(
            {
                "id": str(role.id),
                "name": role.name,
                "key": role.key,
                "permissions": role.permissions,
                "description": role.description,
            }
        )

    def delete(self, request: Request, org_id: UUID, role_id: UUID) -> Response:
        from apps.core.domain.exceptions import PermissionDeniedError
        from apps.organizations.infrastructure.models import OrganizationRole

        membership = get_organization_service()._memberships.get(request.user.id, org_id)
        if membership is None:
            from apps.organizations.domain.exceptions import NotOrganizationMemberError

            raise NotOrganizationMemberError()
        if membership.role not in {"owner", "admin"}:
            raise PermissionDeniedError("Only owners/admins can manage custom roles.")
        role = OrganizationRole.objects.filter(organization_id=org_id, pk=role_id).first()
        if role is None:
            raise NotFoundError("Role not found.")
        if role.is_system:
            raise ValidationError("System roles cannot be deleted.")
        role.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
