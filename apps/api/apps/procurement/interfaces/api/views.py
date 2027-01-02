from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.procurement.infrastructure.dependencies import get_procurement_service
from apps.procurement.infrastructure.models import StockMovement
from apps.procurement.interfaces.serializers.serializers import (
    GoodsReceiptSerializer,
    GoodsReceiptWriteSerializer,
    InventoryItemSerializer,
    InventoryItemUpdateSerializer,
    InventoryItemWriteSerializer,
    PurchaseDecisionSerializer,
    PurchaseOrderSerializer,
    PurchaseOrderWriteSerializer,
    PurchaseRequestSerializer,
    PurchaseRequestWriteSerializer,
    StockMovementSerializer,
    StockMovementWriteSerializer,
)


def _org(request: Request) -> UUID:
    value = request.query_params.get("organization_id")
    if not value and hasattr(request.data, "get"):
        value = request.data.get("organization_id")
    if not value:
        raise ValidationError("organization_id is required.")
    try:
        return UUID(str(value))
    except (TypeError, ValueError) as exc:
        raise ValidationError("organization_id must be a valid UUID.") from exc


class PurchaseRequestListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request) -> Response:
        items = get_procurement_service().list_requests(
            request.user.id,
            _org(request),
            {
                "status": request.query_params.get("status"),
                "category": request.query_params.get("category"),
            },
        )
        return Response(PurchaseRequestSerializer(items, many=True).data)

    @extend_schema(request=PurchaseRequestWriteSerializer, tags=["procurement"])
    def post(self, request: Request) -> Response:
        serializer = PurchaseRequestWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        item = get_procurement_service().create_request(request.user.id, org_id, data)
        return Response(PurchaseRequestSerializer(item).data, status=status.HTTP_201_CREATED)


class PurchaseRequestDecisionView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=PurchaseDecisionSerializer, tags=["procurement"])
    def post(self, request: Request, request_id: UUID, decision: str) -> Response:
        serializer = PurchaseDecisionSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        item = get_procurement_service().decide_request(
            request.user.id,
            _org(request),
            request_id,
            decision,
            serializer.validated_data.get("notes", ""),
        )
        return Response(PurchaseRequestSerializer(item).data)


class PurchaseOrderListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request) -> Response:
        items = get_procurement_service().list_orders(
            request.user.id,
            _org(request),
            {"status": request.query_params.get("status")},
        )
        return Response(PurchaseOrderSerializer(items, many=True).data)

    @extend_schema(request=PurchaseOrderWriteSerializer, tags=["procurement"])
    def post(self, request: Request) -> Response:
        serializer = PurchaseOrderWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        item = get_procurement_service().create_order(request.user.id, org_id, data)
        return Response(PurchaseOrderSerializer(item).data, status=status.HTTP_201_CREATED)


class PurchaseOrderReceiveView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=GoodsReceiptWriteSerializer, tags=["procurement"])
    def post(self, request: Request, order_id: UUID) -> Response:
        serializer = GoodsReceiptWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        receipt = get_procurement_service().receive_order(
            request.user.id, _org(request), order_id, dict(serializer.validated_data)
        )
        return Response(GoodsReceiptSerializer(receipt).data, status=status.HTTP_201_CREATED)


class PurchaseOrderCancelView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=PurchaseDecisionSerializer, tags=["procurement"])
    def post(self, request: Request, order_id: UUID) -> Response:
        serializer = PurchaseDecisionSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        item = get_procurement_service().cancel_order(
            request.user.id,
            _org(request),
            order_id,
            serializer.validated_data.get("notes", ""),
        )
        return Response(PurchaseOrderSerializer(item).data)


class GoodsReceiptListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request) -> Response:
        items = get_procurement_service().list_receipts(
            request.user.id,
            _org(request),
            {"purchase_order_id": request.query_params.get("purchase_order_id")},
        )
        return Response(GoodsReceiptSerializer(items, many=True).data)


class InventoryListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request) -> Response:
        items = get_procurement_service().list_inventory(
            request.user.id,
            _org(request),
            {
                "category": request.query_params.get("category"),
                "low_stock": request.query_params.get("low_stock") == "true",
            },
        )
        return Response(InventoryItemSerializer(items, many=True).data)

    @extend_schema(request=InventoryItemWriteSerializer, tags=["procurement"])
    def post(self, request: Request) -> Response:
        serializer = InventoryItemWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        item = get_procurement_service().create_item(request.user.id, org_id, data)
        return Response(InventoryItemSerializer(item).data, status=status.HTTP_201_CREATED)


class InventoryDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=InventoryItemUpdateSerializer, tags=["procurement"])
    def patch(self, request: Request, item_id: UUID) -> Response:
        serializer = InventoryItemUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_procurement_service().update_item(
            request.user.id, _org(request), item_id, dict(serializer.validated_data)
        )
        return Response(InventoryItemSerializer(item).data)


class StockMovementListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request) -> Response:
        org_id = _org(request)
        # Membership check is enforced through the service list call.
        get_procurement_service().list_inventory(request.user.id, org_id)
        qs = StockMovement.objects.filter(organization_id=org_id).select_related("item")
        item_id = request.query_params.get("item_id")
        if item_id:
            qs = qs.filter(item_id=item_id)
        return Response(StockMovementSerializer(qs[:300], many=True).data)

    @extend_schema(request=StockMovementWriteSerializer, tags=["procurement"])
    def post(self, request: Request) -> Response:
        serializer = StockMovementWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        movement = get_procurement_service().record_movement(request.user.id, org_id, data)
        return Response(StockMovementSerializer(movement).data, status=status.HTTP_201_CREATED)


class ProcurementSummaryView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request) -> Response:
        return Response(get_procurement_service().summary(request.user.id, _org(request)))


def _rfq_payload(rfq):
    return {
        "id": str(rfq.id),
        "organization_id": str(rfq.organization_id),
        "purchase_request_id": str(rfq.purchase_request_id),
        "rfq_no": rfq.rfq_no,
        "title": rfq.title,
        "status": rfq.status,
        "due_date": rfq.due_date,
        "notes": rfq.notes,
        "awarded_quote_id": str(rfq.awarded_quote_id) if rfq.awarded_quote_id else None,
        "created_at": rfq.created_at,
        "updated_at": rfq.updated_at,
        "quotes": [
            {
                "id": str(q.id),
                "vendor_id": str(q.vendor_id) if q.vendor_id else None,
                "vendor_name": q.vendor_name,
                "amount": str(q.amount),
                "currency": q.currency,
                "lead_days": q.lead_days,
                "status": q.status,
                "notes": q.notes,
            }
            for q in rfq.quotes.all()
        ],
    }


class RFQListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request) -> Response:
        items = get_procurement_service().list_rfqs(request.user.id, _org(request))
        return Response([_rfq_payload(r) for r in items])

    @extend_schema(tags=["procurement"])
    def post(self, request: Request) -> Response:
        if not isinstance(request.data, dict):
            raise ValidationError("Invalid payload.")
        org_id = _org(request)
        rfq = get_procurement_service().create_rfq(request.user.id, org_id, request.data)
        # refetch with quotes relation
        rfqs = get_procurement_service().list_rfqs(request.user.id, org_id)
        created = next((r for r in rfqs if r.id == rfq.id), rfq)
        return Response(_rfq_payload(created), status=status.HTTP_201_CREATED)


class RFQQuoteCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def post(self, request: Request, rfq_id: UUID) -> Response:
        if not isinstance(request.data, dict):
            raise ValidationError("Invalid payload.")
        org_id = _org(request)
        get_procurement_service().add_rfq_quote(request.user.id, org_id, rfq_id, request.data)
        comparison = get_procurement_service().compare_rfq_quotes(request.user.id, org_id, rfq_id)
        return Response(comparison, status=status.HTTP_201_CREATED)


class RFQQuoteSelectView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def post(self, request: Request, rfq_id: UUID, quote_id: UUID) -> Response:
        org_id = _org(request)
        get_procurement_service().select_rfq_quote(request.user.id, org_id, rfq_id, quote_id)
        comparison = get_procurement_service().compare_rfq_quotes(request.user.id, org_id, rfq_id)
        return Response(comparison)


class RFQCompareView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["procurement"])
    def get(self, request: Request, rfq_id: UUID) -> Response:
        comparison = get_procurement_service().compare_rfq_quotes(
            request.user.id, _org(request), rfq_id
        )
        return Response(comparison)
