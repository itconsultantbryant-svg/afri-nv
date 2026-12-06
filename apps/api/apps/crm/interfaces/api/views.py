"""CRM API views."""

from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.crm.infrastructure.dependencies import get_crm_service
from apps.crm.interfaces.serializers.serializers import (
    ActivitySerializer,
    ActivityUpdateSerializer,
    ActivityWriteSerializer,
    CompanySerializer,
    CompanyUpdateSerializer,
    CompanyWriteSerializer,
    ContactSerializer,
    ContactUpdateSerializer,
    ContactWriteSerializer,
    FeedbackSerializer,
    FeedbackUpdateSerializer,
    FeedbackWriteSerializer,
    LeadSerializer,
    LeadUpdateSerializer,
    LeadWriteSerializer,
    NoteSerializer,
    NoteUpdateSerializer,
    NoteWriteSerializer,
    OpportunitySerializer,
    OpportunityUpdateSerializer,
    OpportunityWriteSerializer,
)


def _require_org(request: Request) -> UUID:
    org_id = request.query_params.get("organization_id") or request.data.get("organization_id")
    if not org_id:
        raise ValidationError("organization_id is required.")
    try:
        return UUID(str(org_id))
    except (TypeError, ValueError) as exc:
        raise ValidationError("organization_id must be a valid UUID.") from exc


def _optional_uuid_param(request: Request, name: str) -> UUID | None:
    value = request.query_params.get(name)
    if not value:
        return None
    try:
        return UUID(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{name} must be a valid UUID.") from exc


def _with_org_from_query(request: Request) -> dict:
    data = dict(request.data)
    if "organization_id" not in data and request.query_params.get("organization_id"):
        data["organization_id"] = request.query_params.get("organization_id")
    return data


class CompanyListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_companies(request.user.id, _require_org(request))
        return Response(CompanySerializer(items, many=True).data)

    @extend_schema(request=CompanyWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = CompanyWriteSerializer(data=_with_org_from_query(request))
        serializer.is_valid(raise_exception=True)
        payload = dict(serializer.validated_data)
        org_id = payload.pop("organization_id")
        item = get_crm_service().create_company(request.user.id, org_id, payload)
        return Response(CompanySerializer(item).data, status=status.HTTP_201_CREATED)


class CompanyDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, company_id: UUID) -> Response:
        item = get_crm_service().get_company(request.user.id, company_id)
        return Response(CompanySerializer(item).data)

    @extend_schema(request=CompanyUpdateSerializer, tags=["crm"])
    def patch(self, request: Request, company_id: UUID) -> Response:
        serializer = CompanyUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_crm_service().update_company(
            request.user.id, company_id, serializer.validated_data
        )
        return Response(CompanySerializer(item).data)

    @extend_schema(tags=["crm"])
    def delete(self, request: Request, company_id: UUID) -> Response:
        get_crm_service().delete_company(request.user.id, company_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContactListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_contacts(request.user.id, _require_org(request))
        return Response(ContactSerializer(items, many=True).data)

    @extend_schema(request=ContactWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = ContactWriteSerializer(data=_with_org_from_query(request))
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_crm_service().create_contact(request.user.id, org_id, data)
        return Response(ContactSerializer(item).data, status=status.HTTP_201_CREATED)


class ContactDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, contact_id: UUID) -> Response:
        return Response(
            ContactSerializer(get_crm_service().get_contact(request.user.id, contact_id)).data
        )

    @extend_schema(request=ContactUpdateSerializer, tags=["crm"])
    def patch(self, request: Request, contact_id: UUID) -> Response:
        serializer = ContactUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_crm_service().update_contact(
            request.user.id, contact_id, serializer.validated_data
        )
        return Response(ContactSerializer(item).data)

    @extend_schema(tags=["crm"])
    def delete(self, request: Request, contact_id: UUID) -> Response:
        get_crm_service().delete_contact(request.user.id, contact_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LeadListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_leads(request.user.id, _require_org(request))
        return Response(LeadSerializer(items, many=True).data)

    @extend_schema(request=LeadWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = LeadWriteSerializer(data=_with_org_from_query(request))
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_crm_service().create_lead(request.user.id, org_id, data)
        return Response(LeadSerializer(item).data, status=status.HTTP_201_CREATED)


class LeadDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, lead_id: UUID) -> Response:
        return Response(LeadSerializer(get_crm_service().get_lead(request.user.id, lead_id)).data)

    @extend_schema(request=LeadUpdateSerializer, tags=["crm"])
    def patch(self, request: Request, lead_id: UUID) -> Response:
        serializer = LeadUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_crm_service().update_lead(request.user.id, lead_id, serializer.validated_data)
        return Response(LeadSerializer(item).data)

    @extend_schema(tags=["crm"])
    def delete(self, request: Request, lead_id: UUID) -> Response:
        get_crm_service().delete_lead(request.user.id, lead_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LeadConvertView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def post(self, request: Request, lead_id: UUID) -> Response:
        opp = get_crm_service().convert_lead(request.user.id, lead_id)
        return Response(OpportunitySerializer(opp).data, status=status.HTTP_201_CREATED)


class OpportunityListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_opportunities(request.user.id, _require_org(request))
        return Response(OpportunitySerializer(items, many=True).data)

    @extend_schema(request=OpportunityWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = OpportunityWriteSerializer(data=_with_org_from_query(request))
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_crm_service().create_opportunity(request.user.id, org_id, data)
        return Response(OpportunitySerializer(item).data, status=status.HTTP_201_CREATED)


class OpportunityDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, opportunity_id: UUID) -> Response:
        return Response(
            OpportunitySerializer(
                get_crm_service().get_opportunity(request.user.id, opportunity_id)
            ).data
        )

    @extend_schema(request=OpportunityUpdateSerializer, tags=["crm"])
    def patch(self, request: Request, opportunity_id: UUID) -> Response:
        serializer = OpportunityUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_crm_service().update_opportunity(
            request.user.id, opportunity_id, serializer.validated_data
        )
        return Response(OpportunitySerializer(item).data)

    @extend_schema(tags=["crm"])
    def delete(self, request: Request, opportunity_id: UUID) -> Response:
        get_crm_service().delete_opportunity(request.user.id, opportunity_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PipelineView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        pipeline = get_crm_service().pipeline(request.user.id, _require_org(request))
        return Response(
            {
                stage: OpportunitySerializer(items, many=True).data
                for stage, items in pipeline.stages.items()
            }
        )


class NoteListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_notes(request.user.id, _require_org(request))
        return Response(NoteSerializer(items, many=True).data)

    @extend_schema(request=NoteWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = NoteWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        org_id = data.pop("organization_id")
        item = get_crm_service().create_note(request.user.id, org_id, data)
        return Response(NoteSerializer(item).data, status=status.HTTP_201_CREATED)


class NoteDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, note_id: UUID) -> Response:
        return Response(NoteSerializer(get_crm_service().get_note(request.user.id, note_id)).data)

    @extend_schema(request=NoteUpdateSerializer, tags=["crm"])
    def patch(self, request: Request, note_id: UUID) -> Response:
        serializer = NoteUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_crm_service().update_note(request.user.id, note_id, serializer.validated_data)
        return Response(NoteSerializer(item).data)

    @extend_schema(tags=["crm"])
    def delete(self, request: Request, note_id: UUID) -> Response:
        get_crm_service().delete_note(request.user.id, note_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ActivityListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_activities(request.user.id, _require_org(request))
        return Response(ActivitySerializer(items, many=True).data)

    @extend_schema(request=ActivityWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = ActivityWriteSerializer(data=_with_org_from_query(request))
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        org_id = data.pop("organization_id")
        item = get_crm_service().create_activity(request.user.id, org_id, data)
        return Response(ActivitySerializer(item).data, status=status.HTTP_201_CREATED)


class ActivityDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, activity_id: UUID) -> Response:
        return Response(
            ActivitySerializer(get_crm_service().get_activity(request.user.id, activity_id)).data
        )

    @extend_schema(request=ActivityUpdateSerializer, tags=["crm"])
    def patch(self, request: Request, activity_id: UUID) -> Response:
        serializer = ActivityUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_crm_service().update_activity(
            request.user.id, activity_id, serializer.validated_data
        )
        return Response(ActivitySerializer(item).data)

    @extend_schema(tags=["crm"])
    def delete(self, request: Request, activity_id: UUID) -> Response:
        get_crm_service().delete_activity(request.user.id, activity_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ActivityAiFollowUpView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def post(self, request: Request, activity_id: UUID) -> Response:
        result = get_crm_service().ai_follow_up(request.user.id, activity_id)
        return Response(
            {
                "content": result["content"],
                "note": NoteSerializer(result["note"]).data,
                "activity": ActivitySerializer(result["activity"]).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CallListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_calls(request.user.id, _require_org(request))
        return Response(ActivitySerializer(items, many=True).data)

    @extend_schema(request=ActivityWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = ActivityWriteSerializer(data=_with_org_from_query(request))
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_crm_service().create_call(request.user.id, org_id, data)
        return Response(ActivitySerializer(item).data, status=status.HTTP_201_CREATED)


class FeedbackListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        items = get_crm_service().list_feedback(
            request.user.id,
            _require_org(request),
            contact_id=_optional_uuid_param(request, "contact_id"),
            company_id=_optional_uuid_param(request, "company_id"),
        )
        return Response(FeedbackSerializer(items, many=True).data)

    @extend_schema(request=FeedbackWriteSerializer, tags=["crm"])
    def post(self, request: Request) -> Response:
        serializer = FeedbackWriteSerializer(data=_with_org_from_query(request))
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_crm_service().create_feedback(request.user.id, org_id, data)
        return Response(FeedbackSerializer(item).data, status=status.HTTP_201_CREATED)


class FeedbackDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, feedback_id: UUID) -> Response:
        item = get_crm_service().get_feedback(request.user.id, feedback_id)
        return Response(FeedbackSerializer(item).data)

    @extend_schema(request=FeedbackUpdateSerializer, tags=["crm"])
    def patch(self, request: Request, feedback_id: UUID) -> Response:
        serializer = FeedbackUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_crm_service().update_feedback(
            request.user.id, feedback_id, serializer.validated_data
        )
        return Response(FeedbackSerializer(item).data)

    @extend_schema(tags=["crm"])
    def delete(self, request: Request, feedback_id: UUID) -> Response:
        get_crm_service().delete_feedback(request.user.id, feedback_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ClientInsightsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request, contact_id: UUID) -> Response:
        insights = get_crm_service().client_insights(request.user.id, contact_id)
        return Response(
            {
                **insights,
                "contact": ContactSerializer(insights["contact"]).data,
                "company": (
                    CompanySerializer(insights["company"]).data if insights["company"] else None
                ),
                "recent_activities": ActivitySerializer(
                    insights["recent_activities"], many=True
                ).data,
                "recent_feedback": FeedbackSerializer(
                    insights["recent_feedback"], many=True
                ).data,
                "open_opportunities": OpportunitySerializer(
                    insights["open_opportunities"], many=True
                ).data,
            }
        )


class RecommendationsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["crm"])
    def get(self, request: Request) -> Response:
        return Response(
            get_crm_service().recommendations(request.user.id, _require_org(request))
        )
