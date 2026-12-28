"""Marketing API views."""

from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.marketing.application.setup_service import SetupRequestService
from apps.marketing.infrastructure.dependencies import get_marketing_service
from apps.marketing.interfaces.serializers.serializers import (
    AssetSerializer,
    AssetUpdateSerializer,
    AssetWriteSerializer,
    CampaignSerializer,
    CampaignUpdateSerializer,
    CampaignWriteSerializer,
    GenerateSerializer,
    MetaOAuthCallbackSerializer,
    MetaOAuthConnectSerializer,
    SetupRequestCreateSerializer,
    SetupRequestSerializer,
    SocialConnectionWriteSerializer,
    SocialPostWriteSerializer,
)


def _org(request: Request) -> UUID:
    org_id = request.query_params.get("organization_id") or request.data.get("organization_id")
    if not org_id:
        raise ValidationError("organization_id is required.")
    try:
        return UUID(str(org_id))
    except (TypeError, ValueError) as exc:
        raise ValidationError("organization_id must be a valid UUID.") from exc


class AssetListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request) -> Response:
        items = get_marketing_service().list_assets(request.user.id, _org(request))
        return Response(AssetSerializer(items, many=True).data)

    @extend_schema(request=AssetWriteSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = AssetWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        org_id = data.pop("organization_id")
        item = get_marketing_service().create_asset(request.user.id, org_id, data)
        return Response(AssetSerializer(item).data, status=status.HTTP_201_CREATED)


class AssetDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request, asset_id: UUID) -> Response:
        return Response(
            AssetSerializer(get_marketing_service().get_asset(request.user.id, asset_id)).data
        )

    @extend_schema(request=AssetUpdateSerializer, tags=["marketing"])
    def patch(self, request: Request, asset_id: UUID) -> Response:
        serializer = AssetUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_marketing_service().update_asset(
            request.user.id, asset_id, serializer.validated_data
        )
        return Response(AssetSerializer(item).data)

    @extend_schema(tags=["marketing"])
    def delete(self, request: Request, asset_id: UUID) -> Response:
        get_marketing_service().delete_asset(request.user.id, asset_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AssetImproveView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def post(self, request: Request, asset_id: UUID) -> Response:
        item = get_marketing_service().improve_asset(request.user.id, asset_id)
        return Response(AssetSerializer(item).data)


class GenerateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=GenerateSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = GenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        item = get_marketing_service().generate(
            request.user.id,
            data["organization_id"],
            asset_type=data["type"],
            prompt=data["prompt"],
            tone=data.get("tone") or "professional",
            product_name=data.get("product_name") or "",
        )
        return Response(AssetSerializer(item).data, status=status.HTTP_201_CREATED)


class CampaignListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request) -> Response:
        items = get_marketing_service().list_campaigns(request.user.id, _org(request))
        return Response(CampaignSerializer(items, many=True).data)

    @extend_schema(request=CampaignWriteSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = CampaignWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        org_id = data.pop("organization_id")
        item = get_marketing_service().create_campaign(request.user.id, org_id, data)
        return Response(CampaignSerializer(item).data, status=status.HTTP_201_CREATED)


class CampaignDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request, campaign_id: UUID) -> Response:
        return Response(
            CampaignSerializer(
                get_marketing_service().get_campaign(request.user.id, campaign_id)
            ).data
        )

    @extend_schema(request=CampaignUpdateSerializer, tags=["marketing"])
    def patch(self, request: Request, campaign_id: UUID) -> Response:
        serializer = CampaignUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_marketing_service().update_campaign(
            request.user.id, campaign_id, serializer.validated_data
        )
        return Response(CampaignSerializer(item).data)

    @extend_schema(tags=["marketing"])
    def delete(self, request: Request, campaign_id: UUID) -> Response:
        get_marketing_service().delete_campaign(request.user.id, campaign_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SocialConnectionListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request) -> Response:
        return Response(
            get_marketing_service().list_social_connections(request.user.id, _org(request))
        )

    @extend_schema(request=SocialConnectionWriteSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = SocialConnectionWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_marketing_service().connect_social(request.user.id, org_id, data)
        return Response(item, status=status.HTTP_201_CREATED)


class MetaOAuthStatusView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request) -> Response:
        return Response(get_marketing_service().meta_oauth_status(request.user.id, _org(request)))


class MetaOAuthConnectView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=MetaOAuthConnectSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = MetaOAuthConnectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = get_marketing_service().meta_oauth_start(
            request.user.id, serializer.validated_data["organization_id"]
        )
        return Response(result)


class MetaOAuthCallbackView(APIView):
    """Complete Meta sign-in; the signed state binds the org and initiating user."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=MetaOAuthCallbackSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = MetaOAuthCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = get_marketing_service().meta_oauth_callback(
            request.user.id, dict(serializer.validated_data)
        )
        return Response(result, status=status.HTTP_201_CREATED)


class SocialConnectionDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def delete(self, request: Request, connection_id: UUID) -> Response:
        get_marketing_service().disconnect_social(request.user.id, connection_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FacebookAdListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request) -> Response:
        return Response(get_marketing_service().list_facebook_ads(request.user.id, _org(request)))

    @extend_schema(tags=["marketing"])
    def post(self, request: Request) -> Response:
        data = dict(request.data)
        org_id = UUID(str(data.pop("organization_id")))
        item = get_marketing_service().create_facebook_ad(request.user.id, org_id, data)
        return Response(item, status=status.HTTP_201_CREATED)


class FacebookAdDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def patch(self, request: Request, ad_id: UUID) -> Response:
        data = dict(request.data)
        data.pop("organization_id", None)
        return Response(get_marketing_service().update_facebook_ad(request.user.id, ad_id, data))


class FacebookAdMetricsView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def post(self, request: Request, ad_id: UUID) -> Response:
        return Response(get_marketing_service().refresh_facebook_ad_metrics(request.user.id, ad_id))


class SocialPostListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["marketing"])
    def get(self, request: Request) -> Response:
        return Response(get_marketing_service().list_social_posts(request.user.id, _org(request)))

    @extend_schema(request=SocialPostWriteSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = SocialPostWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_marketing_service().publish_social_post(request.user.id, org_id, data)
        return Response(item, status=status.HTTP_201_CREATED)


class SetupRequestCreateView(APIView):
    """Public assisted-setup form. Stores the enquiry, never analytics PII."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(request=SetupRequestCreateSerializer, tags=["marketing"])
    def post(self, request: Request) -> Response:
        serializer = SetupRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = SetupRequestService().create(dict(serializer.validated_data))
        return Response(
            {
                "request": SetupRequestSerializer(item).data,
                "detail": "Thanks — we received your request and will be in touch shortly.",
            },
            status=status.HTTP_201_CREATED,
        )
