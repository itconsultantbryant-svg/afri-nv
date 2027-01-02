"""Procurement & inventory application service."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.procurement.infrastructure.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    InventoryItem,
    ProcurementRFQ,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseRequest,
    PurchaseRequestLine,
    RFQQuote,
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
    "vendor_id",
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

    def _resolve_vendor(self, organization_id: UUID, vendor_id):
        if not vendor_id:
            return None
        from apps.finance.infrastructure.models import Vendor

        vendor = Vendor.objects.filter(pk=vendor_id, organization_id=organization_id).first()
        if vendor is None:
            raise NotFoundError("Vendor not found.")
        return vendor

    @staticmethod
    def _resolve_item(organization_id: UUID, item_id):
        if not item_id:
            return None
        item = InventoryItem.objects.filter(pk=item_id, organization_id=organization_id).first()
        if item is None:
            raise ValidationError("Select a valid inventory item.")
        return item

    @staticmethod
    def _decimal(value, field: str, *, min_value: Decimal | None = None) -> Decimal:
        try:
            number = Decimal(str(value if value is not None and value != "" else 0))
        except Exception as exc:
            raise ValidationError(f"{field} must be a valid number.") from exc
        if min_value is not None and number < min_value:
            label = "greater than zero" if min_value > 0 else "non-negative"
            raise ValidationError(f"{field} must be {label}.")
        return number

    @classmethod
    def _parse_lines(
        cls, raw_lines, organization_id: UUID, *, cost_field: str, default_currency: str
    ) -> list[dict]:
        if not isinstance(raw_lines, list) or not raw_lines:
            raise ValidationError("lines must be a non-empty list.")
        if len(raw_lines) > 100:
            raise ValidationError("A document can contain at most 100 lines.")
        parsed: list[dict] = []
        for index, raw in enumerate(raw_lines, start=1):
            if not isinstance(raw, dict):
                raise ValidationError(f"Line {index} must be an object.")
            quantity = cls._decimal(
                raw.get("quantity"), f"Line {index} quantity", min_value=Decimal("0.01")
            )
            unit_cost = cls._decimal(
                raw.get(cost_field), f"Line {index} unit cost", min_value=Decimal("0")
            )
            description = str(raw.get("description") or "").strip()[:255]
            item = cls._resolve_item(organization_id, raw.get("item_id"))
            if not description and item is not None:
                description = item.name[:255]
            if not description:
                raise ValidationError(f"Line {index} requires a description or an inventory item.")
            parsed.append(
                {
                    "line_no": index,
                    "item": item,
                    "description": description,
                    "quantity": quantity,
                    "cost": unit_cost,
                    "currency": str(raw.get("currency") or default_currency).upper().strip()[:8]
                    or default_currency,
                    "request_line_id": raw.get("request_line_id"),
                }
            )
        return parsed

    @staticmethod
    def _header_totals(lines: list[dict]) -> tuple[Decimal, Decimal]:
        total_quantity = sum((line["quantity"] for line in lines), Decimal("0.00"))
        total_amount = sum((line["quantity"] * line["cost"] for line in lines), Decimal("0.00"))
        unit_cost = (
            (total_amount / total_quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if total_quantity > 0
            else Decimal("0.00")
        )
        return total_quantity, unit_cost

    @transaction.atomic
    def create_request(self, actor_id: UUID, organization_id: UUID, data: dict) -> PurchaseRequest:
        self._require_writer(actor_id, organization_id)
        title = str(data.get("title", "")).strip()
        if not title:
            raise ValidationError("Purchase request title is required.")
        count = PurchaseRequest.objects.filter(organization_id=organization_id).count()
        request_no = f"PR-{count + 1:05d}"
        while PurchaseRequest.objects.filter(
            organization_id=organization_id, request_no=request_no
        ).exists():
            count += 1
            request_no = f"PR-{count + 1:05d}"
        payload = {k: data[k] for k in _REQUEST_FIELDS if k in data and data[k] is not None}
        vendor = self._resolve_vendor(organization_id, payload.pop("vendor_id", None))
        if vendor is not None:
            payload["vendor"] = vendor
            payload.setdefault("vendor_name", vendor.name)
        if not payload.get("currency"):
            # Default to the organization's base currency (billing stays USD).
            from apps.organizations.infrastructure.models import Organization

            org = Organization.objects.filter(pk=organization_id).first()
            payload["currency"] = (org.base_currency if org else "") or "USD"

        raw_lines = data.get("lines")
        lines = None
        if raw_lines is not None:
            lines = self._parse_lines(
                raw_lines,
                organization_id,
                cost_field="estimated_unit_cost",
                default_currency=payload.get("currency", "USD"),
            )
            total_quantity, unit_cost = self._header_totals(lines)
            payload["quantity"] = total_quantity
            payload["estimated_unit_cost"] = unit_cost
        else:
            if (
                self._decimal(payload.get("quantity", 1), "Quantity", min_value=Decimal("0.01"))
                <= 0
            ):
                raise ValidationError("Quantity must be greater than zero.")
            if (
                self._decimal(
                    payload.get("estimated_unit_cost", 0),
                    "Estimated unit cost",
                    min_value=Decimal("0"),
                )
                < 0
            ):
                raise ValidationError("Estimated unit cost cannot be negative.")

        request = PurchaseRequest.objects.create(
            organization_id=organization_id,
            request_no=request_no,
            requested_by_id=actor_id,
            **payload,
        )
        if lines:
            PurchaseRequestLine.objects.bulk_create(
                [
                    PurchaseRequestLine(
                        organization_id=organization_id,
                        purchase_request=request,
                        line_no=line["line_no"],
                        item=line["item"],
                        description=line["description"],
                        quantity=line["quantity"],
                        estimated_unit_cost=line["cost"],
                        currency=line["currency"],
                    )
                    for line in lines
                ]
            )
        return request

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

    # ── Purchase orders & goods receipts ────────────────────
    @staticmethod
    def _next_number(model, organization_id: UUID, field: str, prefix: str) -> str:
        count = model.objects.filter(organization_id=organization_id).count()
        number = f"{prefix}-{count + 1:05d}"
        while model.objects.filter(organization_id=organization_id, **{field: number}).exists():
            count += 1
            number = f"{prefix}-{count + 1:05d}"
        return number

    def list_orders(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[PurchaseOrder]:
        self._require_member(actor_id, organization_id)
        qs = PurchaseOrder.objects.filter(organization_id=organization_id).select_related(
            "purchase_request", "item"
        )
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        return list(qs[:300])

    @transaction.atomic
    def create_order(self, actor_id: UUID, organization_id: UUID, data: dict) -> PurchaseOrder:
        self._require_writer(actor_id, organization_id)
        request_id = data.get("purchase_request_id")
        purchase_request = PurchaseRequest.objects.filter(
            pk=request_id, organization_id=organization_id
        ).first()
        if purchase_request is None:
            raise ValidationError("Select a valid purchase request.")
        if purchase_request.status != PurchaseRequest.Status.APPROVED:
            raise ValidationError("Only an approved purchase request can become a purchase order.")
        item = None
        item_id = data.get("item_id")
        if item_id:
            item = InventoryItem.objects.filter(pk=item_id, organization_id=organization_id).first()
            if item is None:
                raise ValidationError("Select a valid inventory item.")
        quantity = self._decimal(
            data.get("quantity", purchase_request.quantity),
            "Order quantity",
            min_value=Decimal("0.01"),
        )
        unit_cost = self._decimal(
            data.get("unit_cost", purchase_request.estimated_unit_cost),
            "Unit cost",
            min_value=Decimal("0"),
        )
        vendor = (
            self._resolve_vendor(organization_id, data.get("vendor_id")) or purchase_request.vendor
        )
        vendor_name = str(
            data.get("vendor_name")
            or purchase_request.vendor_name
            or (vendor.name if vendor else "")
        )[:255]

        lines = None
        raw_lines = data.get("lines")
        if raw_lines is not None:
            lines = self._parse_lines(
                raw_lines,
                organization_id,
                cost_field="unit_cost",
                default_currency=purchase_request.currency or "USD",
            )
        elif purchase_request.lines.exists():
            # Carry approved PR lines forward into the PO automatically.
            lines = [
                {
                    "line_no": index,
                    "request_line": pr_line,
                    "item": pr_line.item,
                    "description": pr_line.description,
                    "quantity": pr_line.quantity,
                    "cost": unit_cost if "unit_cost" in data else pr_line.estimated_unit_cost,
                    "currency": pr_line.currency or purchase_request.currency or "USD",
                }
                for index, pr_line in enumerate(purchase_request.lines.all(), start=1)
            ]
        if lines:
            total_quantity, unit_cost = self._header_totals(lines)
            quantity = total_quantity

        order = PurchaseOrder.objects.create(
            organization_id=organization_id,
            purchase_request=purchase_request,
            item=item,
            order_no=self._next_number(PurchaseOrder, organization_id, "order_no", "PO"),
            vendor=vendor,
            vendor_name=vendor_name,
            quantity=quantity,
            unit_cost=unit_cost,
            currency=purchase_request.currency or "USD",
            expected_date=data.get("expected_date"),
            notes=str(data.get("notes", "") or ""),
            created_by_id=actor_id,
        )
        if lines:
            for line in lines:
                request_line = None
                if line.get("request_line") is not None:
                    request_line = line["request_line"]
                elif line.get("request_line_id"):
                    request_line = purchase_request.lines.filter(pk=line["request_line_id"]).first()
                    if request_line is None:
                        raise ValidationError(
                            "request_line_id does not belong to this purchase request."
                        )
                PurchaseOrderLine.objects.create(
                    organization_id=organization_id,
                    purchase_order=order,
                    request_line=request_line,
                    line_no=line["line_no"],
                    item=line["item"],
                    description=line["description"],
                    quantity=line["quantity"],
                    unit_cost=line["cost"],
                    currency=line["currency"],
                )
        purchase_request.status = PurchaseRequest.Status.ORDERED
        purchase_request.save(update_fields=["status", "updated_at"])
        return order

    def cancel_order(
        self, actor_id: UUID, organization_id: UUID, order_id: UUID, notes: str = ""
    ) -> PurchaseOrder:
        self._require_writer(actor_id, organization_id)
        with transaction.atomic():
            order = (
                PurchaseOrder.objects.select_related("purchase_request")
                .filter(pk=order_id, organization_id=organization_id)
                .first()
            )
            if order is None:
                raise NotFoundError("Purchase order not found.")
            if order.status == PurchaseOrder.Status.CANCELLED:
                raise ValidationError("This purchase order is already cancelled.")
            if order.receipts.exists():
                raise ValidationError(
                    "Goods have already been received against this order; it cannot be cancelled."
                )
            order.status = PurchaseOrder.Status.CANCELLED
            if notes:
                order.notes = notes
            order.save(update_fields=["status", "notes", "updated_at"])
            # Reopen the request so it can be ordered again.
            purchase_request = order.purchase_request
            if purchase_request.status == PurchaseRequest.Status.ORDERED:
                purchase_request.status = PurchaseRequest.Status.APPROVED
                purchase_request.save(update_fields=["status", "updated_at"])
            return order

    @transaction.atomic
    def receive_order(
        self, actor_id: UUID, organization_id: UUID, order_id: UUID, data: dict
    ) -> GoodsReceipt:
        self._require_writer(actor_id, organization_id)
        order = (
            PurchaseOrder.objects.select_related("purchase_request", "item")
            .filter(pk=order_id, organization_id=organization_id)
            .first()
        )
        if order is None:
            raise NotFoundError("Purchase order not found.")
        if order.status not in {
            PurchaseOrder.Status.ISSUED,
            PurchaseOrder.Status.PARTIALLY_RECEIVED,
        }:
            raise ValidationError(
                f"Cannot receive goods against an order in status {order.status}."
            )

        order_lines = list(order.lines.all().order_by("line_no", "created_at"))
        raw_lines = data.get("lines")
        entries: list[tuple[PurchaseOrderLine | None, Decimal, Decimal]] = []

        if raw_lines is not None:
            if not isinstance(raw_lines, list) or not raw_lines:
                raise ValidationError("lines must be a non-empty list.")
            if not order_lines:
                raise ValidationError("This purchase order has no lines to receive.")
            line_map = {str(line.id): line for line in order_lines}
            pending_by_line: dict[UUID, Decimal] = {}
            for index, raw in enumerate(raw_lines, start=1):
                if not isinstance(raw, dict):
                    raise ValidationError(f"Line {index} must be an object.")
                line_id = str(raw.get("order_line_id") or "")
                order_line = line_map.get(line_id)
                if order_line is None:
                    raise ValidationError(f"Line {index} does not belong to this purchase order.")
                received_qty = self._decimal(
                    raw.get("quantity_received"),
                    f"Line {index} quantity received",
                    min_value=Decimal("0.01"),
                )
                accepted_qty = self._decimal(
                    raw.get("quantity_accepted", received_qty),
                    f"Line {index} quantity accepted",
                    min_value=Decimal("0"),
                )
                if accepted_qty > received_qty:
                    raise ValidationError(
                        f"Line {index} quantity accepted cannot exceed quantity received."
                    )
                used = pending_by_line.get(order_line.id, Decimal("0.00")) + accepted_qty
                if used > order_line.remaining_quantity:
                    raise ValidationError(
                        f"Line {index} accepted quantity exceeds the ordered remainder "
                        f"({order_line.remaining_quantity})."
                    )
                pending_by_line[order_line.id] = used
                entries.append((order_line, received_qty, accepted_qty))
        else:
            if len(order_lines) > 1:
                raise ValidationError("Provide per-line quantities for multi-line orders.")
            received_qty = self._decimal(
                data.get("quantity_received"), "Quantity received", min_value=Decimal("0.01")
            )
            accepted_qty = self._decimal(
                data.get("quantity_accepted", received_qty),
                "Quantity accepted",
                min_value=Decimal("0"),
            )
            if accepted_qty > received_qty:
                raise ValidationError(
                    "Quantity accepted must be between zero and quantity received."
                )
            remaining = (order.quantity or Decimal("0")) - order.accepted_quantity
            if accepted_qty > remaining:
                raise ValidationError(
                    f"Accepted quantity exceeds the ordered remainder ({remaining})."
                )
            entries.append((order_lines[0] if order_lines else None, received_qty, accepted_qty))

        total_received = sum((received for _, received, _ in entries), Decimal("0.00"))
        total_accepted = sum((accepted for _, _, accepted in entries), Decimal("0.00"))
        receipt = GoodsReceipt.objects.create(
            organization_id=organization_id,
            purchase_order=order,
            receipt_no=self._next_number(GoodsReceipt, organization_id, "receipt_no", "GRN"),
            quantity_received=total_received,
            quantity_accepted=total_accepted,
            reference=str(data.get("reference", "") or "")[:128],
            notes=str(data.get("notes", "") or ""),
            received_by_id=actor_id,
            received_at=timezone.now(),
        )

        for line_no, (order_line, received_qty, accepted_qty) in enumerate(entries, start=1):
            if order_line is not None:
                GoodsReceiptLine.objects.create(
                    organization_id=organization_id,
                    goods_receipt=receipt,
                    order_line=order_line,
                    item=order_line.item,
                    line_no=line_no,
                    quantity_received=received_qty,
                    quantity_accepted=accepted_qty,
                )
            target_item = order_line.item if order_line is not None else order.item
            line_unit_cost = order_line.unit_cost if order_line is not None else order.unit_cost
            if accepted_qty > 0 and target_item is not None:
                item = InventoryItem.objects.select_for_update().get(pk=target_item.pk)
                item.quantity = (item.quantity or Decimal("0")) + accepted_qty
                item.unit_cost = line_unit_cost
                item.save(update_fields=["quantity", "unit_cost", "updated_at"])
                StockMovement.objects.create(
                    organization_id=organization_id,
                    item=item,
                    movement_type=StockMovement.Type.IN,
                    quantity=accepted_qty,
                    reference=receipt.receipt_no,
                    note=(
                        f"Received line {line_no} ({order_line.description}) against {order.order_no}"
                        if order_line is not None
                        else f"Received against {order.order_no}"
                    )[:255],
                    created_by_id=actor_id,
                )

        already_accepted = order.accepted_quantity - total_accepted
        total_accepted_all = already_accepted + total_accepted
        if total_accepted_all >= (order.quantity or Decimal("0")):
            order.status = PurchaseOrder.Status.RECEIVED
            if order.purchase_request.status == PurchaseRequest.Status.ORDERED:
                order.purchase_request.status = PurchaseRequest.Status.RECEIVED
                order.purchase_request.save(update_fields=["status", "updated_at"])
        else:
            order.status = PurchaseOrder.Status.PARTIALLY_RECEIVED
        order.save(update_fields=["status", "updated_at"])
        return receipt

    def list_receipts(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[GoodsReceipt]:
        self._require_member(actor_id, organization_id)
        qs = GoodsReceipt.objects.filter(organization_id=organization_id).select_related(
            "purchase_order"
        )
        filters = filters or {}
        if filters.get("purchase_order_id"):
            qs = qs.filter(purchase_order_id=filters["purchase_order_id"])
        return list(qs[:300])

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
        # Serializer defaults arrive as strings; coerce so in-memory Decimal
        # comparisons (e.g. is_low_stock) behave before a DB refresh.
        for decimal_field in ("quantity", "reorder_level", "unit_cost"):
            if decimal_field in payload:
                payload[decimal_field] = Decimal(str(payload[decimal_field]))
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
        orders = PurchaseOrder.objects.filter(organization_id=organization_id)
        return {
            "purchase_requests": requests.count(),
            "pending_requests": pending.count(),
            "approved_requests": requests.filter(status=PurchaseRequest.Status.APPROVED).count(),
            "purchase_orders": orders.count(),
            "open_orders": orders.filter(
                status__in=[PurchaseOrder.Status.ISSUED, PurchaseOrder.Status.PARTIALLY_RECEIVED]
            ).count(),
            "goods_receipts": GoodsReceipt.objects.filter(organization_id=organization_id).count(),
            "inventory_items": items.count(),
            "low_stock_items": items.filter(quantity__lte=F("reorder_level")).count(),
            "inventory_value": str(value.quantize(Decimal("0.01"))),
        }

    # ── RFQs / vendor quotations ───────────────────────────────

    def list_rfqs(self, actor_id: UUID, organization_id: UUID) -> list[ProcurementRFQ]:
        self._require_member(actor_id, organization_id)
        return list(
            ProcurementRFQ.objects.filter(organization_id=organization_id)
            .select_related("purchase_request", "awarded_quote")
            .prefetch_related("quotes__vendor")
        )

    def create_rfq(self, actor_id: UUID, organization_id: UUID, data: dict) -> ProcurementRFQ:
        self._require_writer(actor_id, organization_id)
        pr_id = data.get("purchase_request_id")
        pr = PurchaseRequest.objects.filter(pk=pr_id, organization_id=organization_id).first()
        if pr is None:
            raise NotFoundError("Purchase request not found.")
        if pr.status not in {PurchaseRequest.Status.APPROVED, PurchaseRequest.Status.PENDING}:
            raise ValidationError(
                "RFQ can be created only for pending or approved purchase requests."
            )
        title = (data.get("title") or f"RFQ for {pr.title}").strip() or f"RFQ for {pr.title}"
        rfq = ProcurementRFQ.objects.create(
            organization_id=organization_id,
            purchase_request=pr,
            rfq_no=self._next_number(ProcurementRFQ, organization_id, "rfq_no", "RFQ"),
            title=title[:255],
            due_date=data.get("due_date"),
            notes=(data.get("notes") or "").strip(),
            created_by_id=actor_id,
        )
        return rfq

    def add_rfq_quote(
        self, actor_id: UUID, organization_id: UUID, rfq_id: UUID, data: dict
    ) -> RFQQuote:
        self._require_writer(actor_id, organization_id)
        rfq = ProcurementRFQ.objects.filter(pk=rfq_id, organization_id=organization_id).first()
        if rfq is None:
            raise NotFoundError("RFQ not found.")
        if rfq.status != ProcurementRFQ.Status.OPEN:
            raise ValidationError("Quotes can only be added to an open RFQ.")
        vendor = self._resolve_vendor(organization_id, data.get("vendor_id"))
        vendor_name = (data.get("vendor_name") or "").strip() or (vendor.name if vendor else "")
        if not vendor_name:
            raise ValidationError("vendor_name or vendor_id is required.")
        amount = Decimal(str(data.get("amount", "0")))
        if amount < 0:
            raise ValidationError("Quote amount cannot be negative.")
        return RFQQuote.objects.create(
            organization_id=organization_id,
            rfq=rfq,
            vendor=vendor,
            vendor_name=vendor_name,
            amount=amount,
            currency=(data.get("currency") or rfq.purchase_request.currency or "USD")
            .upper()
            .strip()
            or "USD",
            lead_days=max(0, int(data.get("lead_days") or 0)),
            notes=(data.get("notes") or "").strip(),
            status=RFQQuote.Status.SUBMITTED,
        )

    @transaction.atomic
    def select_rfq_quote(
        self, actor_id: UUID, organization_id: UUID, rfq_id: UUID, quote_id: UUID
    ) -> ProcurementRFQ:
        self._require_approver(actor_id, organization_id)
        rfq = (
            ProcurementRFQ.objects.select_for_update()
            .filter(pk=rfq_id, organization_id=organization_id)
            .first()
        )
        if rfq is None:
            raise NotFoundError("RFQ not found.")
        if rfq.status != ProcurementRFQ.Status.OPEN:
            raise ValidationError("Only an open RFQ can be awarded.")
        quote = RFQQuote.objects.filter(
            pk=quote_id, rfq=rfq, organization_id=organization_id
        ).first()
        if quote is None:
            raise NotFoundError("Quote not found.")
        RFQQuote.objects.filter(rfq=rfq).exclude(pk=quote.pk).update(
            status=RFQQuote.Status.REJECTED
        )
        quote.status = RFQQuote.Status.SELECTED
        quote.save(update_fields=["status", "updated_at"])
        pr = rfq.purchase_request
        pr.vendor = quote.vendor
        pr.vendor_name = quote.vendor_name or pr.vendor_name
        pr.estimated_unit_cost = quote.amount
        pr.currency = quote.currency or pr.currency
        pr.save(
            update_fields=["vendor", "vendor_name", "estimated_unit_cost", "currency", "updated_at"]
        )
        rfq.status = ProcurementRFQ.Status.AWARDED
        rfq.awarded_quote = quote
        rfq.save(update_fields=["status", "awarded_quote", "updated_at"])
        return rfq

    def compare_rfq_quotes(self, actor_id: UUID, organization_id: UUID, rfq_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        rfq = (
            ProcurementRFQ.objects.filter(pk=rfq_id, organization_id=organization_id)
            .select_related("purchase_request", "awarded_quote")
            .first()
        )
        if rfq is None:
            raise NotFoundError("RFQ not found.")
        quotes = list(RFQQuote.objects.filter(rfq=rfq).select_related("vendor"))
        lowest = min((q.amount for q in quotes), default=None)
        fastest = min((q.lead_days for q in quotes), default=None)
        return {
            "rfq_id": str(rfq.id),
            "rfq_no": rfq.rfq_no,
            "status": rfq.status,
            "purchase_request_id": str(rfq.purchase_request_id),
            "awarded_quote_id": str(rfq.awarded_quote_id) if rfq.awarded_quote_id else None,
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
                    "is_lowest_amount": lowest is not None and q.amount == lowest,
                    "is_fastest": fastest is not None and q.lead_days == fastest,
                }
                for q in quotes
            ],
        }
