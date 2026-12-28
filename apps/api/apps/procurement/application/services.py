"""Procurement & inventory application service."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.procurement.infrastructure.models import (
    InventoryItem,
    PurchaseRequest,
    StockMovement,
)

_WRITER_ROLES = frozenset({"owner", "admin", "member"})
_APPROVER_ROLES = frozenset({"owner", "admin", "approver"})
_REQUEST_FIELDS = {
    "title",
    "description",
    "category",
    "quantity",
    "estimated_unit_cost",
    "currency",
    "vendor_name",
    "required_by",
}
_ITEM_FIELDS = {
    "sku",
    "name",
    "description",
    "category",
    "quantity",
    "reorder_level",
    "unit_cost",
    "currency",
    "location",
    "is_active",
}


class ProcurementService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    def _role(self, user_id: UUID, organization_id: UUID) -> str:
        membership = self._memberships.get(user_id, organization_id)
        if membership is None:
            from apps.organizations.domain.exceptions import NotOrganizationMemberError

            raise NotOrganizationMemberError()
        return membership.role

    def _require_member(self, user_id: UUID, organization_id: UUID) -> str:
        return self._role(user_id, organization_id)

    def _require_writer(self, user_id: UUID, organization_id: UUID) -> str:
        role = self._role(user_id, organization_id)
        if role not in _WRITER_ROLES:
            raise PermissionDeniedError("Your role cannot modify procurement records.")
        return role

    def _require_approver(self, user_id: UUID, organization_id: UUID) -> str:
        role = self._role(user_id, organization_id)
        if role not in _APPROVER_ROLES:
            raise PermissionDeniedError("Only owners, admins, or approvers can decide requests.")
        return role

    # ── Purchase requests ───────────────────────────────────
    def list_requests(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[PurchaseRequest]:
        self._require_member(actor_id, organization_id)
        qs = PurchaseRequest.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("category"):
            qs = qs.filter(category=filters["category"])
        return list(qs[:300])

    def create_request(self, actor_id: UUID, organization_id: UUID, data: dict) -> PurchaseRequest:
        self._require_writer(actor_id, organization_id)
        title = str(data.get("title", "")).strip()
        if not title:
            raise ValidationError("Purchase request title is required.")
        if Decimal(str(data.get("quantity", 1))) <= 0:
            raise ValidationError("Quantity must be greater than zero.")
        if Decimal(str(data.get("estimated_unit_cost", 0))) < 0:
            raise ValidationError("Estimated unit cost cannot be negative.")
        count = PurchaseRequest.objects.filter(organization_id=organization_id).count()
        request_no = f"PR-{count + 1:05d}"
        while PurchaseRequest.objects.filter(
            organization_id=organization_id, request_no=request_no
        ).exists():
            count += 1
            request_no = f"PR-{count + 1:05d}"
        payload = {k: data[k] for k in _REQUEST_FIELDS if k in data and data[k] is not None}
        return PurchaseRequest.objects.create(
            organization_id=organization_id,
            request_no=request_no,
            requested_by_id=actor_id,
            **payload,
        )

    def decide_request(
        self,
        actor_id: UUID,
        organization_id: UUID,
        request_id: UUID,
        decision: str,
        notes: str = "",
    ) -> PurchaseRequest:
        self._require_approver(actor_id, organization_id)
        request = PurchaseRequest.objects.filter(
            pk=request_id, organization_id=organization_id
        ).first()
        if request is None:
            raise NotFoundError("Purchase request not found.")
        valid = {"approve", "reject", "order", "receive", "cancel"}
        if decision not in valid:
            raise ValidationError("Unsupported procurement decision.")
        transitions = {
            "approve": (
                PurchaseRequest.Status.PENDING,
                PurchaseRequest.Status.APPROVED,
            ),
            "reject": (
                PurchaseRequest.Status.PENDING,
                PurchaseRequest.Status.REJECTED,
            ),
            "order": (
                PurchaseRequest.Status.APPROVED,
                PurchaseRequest.Status.ORDERED,
            ),
            "receive": (
                PurchaseRequest.Status.ORDERED,
                PurchaseRequest.Status.RECEIVED,
            ),
            "cancel": (
                PurchaseRequest.Status.PENDING,
                PurchaseRequest.Status.CANCELLED,
            ),
        }
        required, target = transitions[decision]
        if request.status != required:
            raise ValidationError(f"Cannot {decision} a request in status {request.status}.")
        request.status = target
        request.decided_by_id = actor_id
        request.decided_at = timezone.now()
        request.decision_notes = notes
        request.save()
        return request

    # ── Inventory ───────────────────────────────────────────
    def list_inventory(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[InventoryItem]:
        self._require_member(actor_id, organization_id)
        qs = InventoryItem.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("category"):
            qs = qs.filter(category=filters["category"])
        if filters.get("low_stock"):
            qs = qs.filter(quantity__lte=F("reorder_level"))
        return list(qs[:500])

    def create_item(self, actor_id: UUID, organization_id: UUID, data: dict) -> InventoryItem:
        self._require_writer(actor_id, organization_id)
        sku = str(data.get("sku", "")).strip()
        name = str(data.get("name", "")).strip()
        if not sku or not name:
            raise ValidationError("SKU and item name are required.")
        if InventoryItem.objects.filter(organization_id=organization_id, sku=sku).exists():
            raise ValidationError("An inventory item with this SKU already exists.")
        payload = {k: data[k] for k in _ITEM_FIELDS if k in data and data[k] is not None}
        item = InventoryItem.objects.create(organization_id=organization_id, **payload)
        quantity = Decimal(str(data.get("quantity", 0)))
        if quantity > 0:
            StockMovement.objects.create(
                organization_id=organization_id,
                item=item,
                movement_type=StockMovement.Type.IN,
                quantity=quantity,
                reference="Opening balance",
                created_by_id=actor_id,
            )
        return item

    def update_item(
        self, actor_id: UUID, organization_id: UUID, item_id: UUID, data: dict
    ) -> InventoryItem:
        self._require_writer(actor_id, organization_id)
        item = InventoryItem.objects.filter(pk=item_id, organization_id=organization_id).first()
        if item is None:
            raise NotFoundError("Inventory item not found.")
        for key in _ITEM_FIELDS:
            if key in data and key != "quantity":
                setattr(item, key, data[key])
        item.save()
        return item

    @transaction.atomic
    def record_movement(self, actor_id: UUID, organization_id: UUID, data: dict) -> StockMovement:
        self._require_writer(actor_id, organization_id)
        item = (
            InventoryItem.objects.select_for_update()
            .filter(pk=data.get("item_id"), organization_id=organization_id)
            .first()
        )
        if item is None:
            raise ValidationError("Select a valid inventory item.")
        movement_type = data.get("movement_type")
        if movement_type not in StockMovement.Type.values:
            raise ValidationError("Movement type must be in, out, or adjustment.")
        quantity = Decimal(str(data.get("quantity", 0)))
        if quantity <= 0:
            raise ValidationError("Movement quantity must be greater than zero.")
        if movement_type == StockMovement.Type.IN:
            item.quantity = item.quantity + quantity
        elif movement_type == StockMovement.Type.OUT:
            if quantity > item.quantity:
                raise ValidationError("Insufficient stock for this movement.")
            item.quantity = item.quantity - quantity
        else:
            item.quantity = quantity
        item.save(update_fields=["quantity", "updated_at"])
        return StockMovement.objects.create(
            organization_id=organization_id,
            item=item,
            movement_type=movement_type,
            quantity=quantity,
            reference=data.get("reference", ""),
            note=data.get("note", ""),
            created_by_id=actor_id,
        )

    def summary(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        requests = PurchaseRequest.objects.filter(organization_id=organization_id)
        items = InventoryItem.objects.filter(organization_id=organization_id, is_active=True)
        pending = requests.filter(status=PurchaseRequest.Status.PENDING)
        value = sum(
            ((item.quantity or Decimal("0")) * (item.unit_cost or Decimal("0")) for item in items),
            Decimal("0.00"),
        )
        return {
            "purchase_requests": requests.count(),
            "pending_requests": pending.count(),
            "approved_requests": requests.filter(status=PurchaseRequest.Status.APPROVED).count(),
            "inventory_items": items.count(),
            "low_stock_items": items.filter(quantity__lte=F("reorder_level")).count(),
            "inventory_value": str(value.quantize(Decimal("0.01"))),
        }
