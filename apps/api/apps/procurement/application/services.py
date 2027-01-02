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
    GoodsReceipt,
    InventoryItem,
    ProcurementRFQ,
    PurchaseOrder,
    PurchaseRequest,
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
        vendor = self._resolve_vendor(organization_id, payload.pop("vendor_id", None))
        if vendor is not None:
            payload["vendor"] = vendor
            payload.setdefault("vendor_name", vendor.name)
        if not payload.get("currency"):
            # Default to the organization's base currency (billing stays USD).
            from apps.organizations.infrastructure.models import Organization

            org = Organization.objects.filter(pk=organization_id).first()
            payload["currency"] = (org.base_currency if org else "") or "USD"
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
        quantity = Decimal(str(data.get("quantity", purchase_request.quantity)))
        if quantity <= 0:
            raise ValidationError("Order quantity must be greater than zero.")
        unit_cost = Decimal(str(data.get("unit_cost", purchase_request.estimated_unit_cost)))
        if unit_cost < 0:
            raise ValidationError("Unit cost cannot be negative.")
        vendor = (
            self._resolve_vendor(organization_id, data.get("vendor_id")) or purchase_request.vendor
        )
        vendor_name = str(
            data.get("vendor_name")
            or purchase_request.vendor_name
            or (vendor.name if vendor else "")
        )[:255]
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
        received_qty = Decimal(str(data.get("quantity_received", 0)))
        accepted_qty = Decimal(str(data.get("quantity_accepted", received_qty)))
        if received_qty <= 0:
            raise ValidationError("Quantity received must be greater than zero.")
        if accepted_qty < 0 or accepted_qty > received_qty:
            raise ValidationError("Quantity accepted must be between zero and quantity received.")
        # Lock remaining computation inside the transaction via fresh sum.
        already_accepted = sum(
            (r.quantity_accepted or Decimal("0") for r in order.receipts.all()),
            Decimal("0.00"),
        )
        remaining = (order.quantity or Decimal("0")) - already_accepted
        if accepted_qty > remaining:
            raise ValidationError(f"Accepted quantity exceeds the ordered remainder ({remaining}).")
        receipt = GoodsReceipt.objects.create(
            organization_id=organization_id,
            purchase_order=order,
            receipt_no=self._next_number(GoodsReceipt, organization_id, "receipt_no", "GRN"),
            quantity_received=received_qty,
            quantity_accepted=accepted_qty,
            reference=str(data.get("reference", "") or "")[:128],
            notes=str(data.get("notes", "") or ""),
            received_by_id=actor_id,
            received_at=timezone.now(),
        )
        if accepted_qty > 0 and order.item is not None:
            item = InventoryItem.objects.select_for_update().get(pk=order.item.pk)
            item.quantity = (item.quantity or Decimal("0")) + accepted_qty
            item.unit_cost = order.unit_cost
            item.save(update_fields=["quantity", "unit_cost", "updated_at"])
            StockMovement.objects.create(
                organization_id=organization_id,
                item=item,
                movement_type=StockMovement.Type.IN,
                quantity=accepted_qty,
                reference=receipt.receipt_no,
                note=f"Received against {order.order_no}",
                created_by_id=actor_id,
            )
        total_accepted = already_accepted + accepted_qty
        if total_accepted >= (order.quantity or Decimal("0")):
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
            .select_related("purchase_request", "vendor", "awarded_quote")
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
