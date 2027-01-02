"""Procurement & inventory ORM models (organization-scoped)."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel

MONEY = {"max_digits": 18, "decimal_places": 2, "default": Decimal("0.00")}


class PurchaseRequest(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        ORDERED = "ordered", "Ordered"
        RECEIVED = "received", "Received"
        CANCELLED = "cancelled", "Cancelled"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="purchase_requests",
    )
    request_no = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=64, blank=True, default="general")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1.00"))
    estimated_unit_cost = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    vendor = models.ForeignKey(
        "finance.Vendor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchase_requests",
    )
    vendor_name = models.CharField(max_length=255, blank=True, default="")
    required_by = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchase_requests",
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_purchase_requests",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "procurement_purchase_request"
        ordering = ("-created_at",)
        unique_together = ("organization", "request_no")
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return f"{self.request_no} — {self.title}"

    @property
    def estimated_total(self) -> Decimal:
        return (self.quantity or Decimal("0")) * (self.estimated_unit_cost or Decimal("0"))


class PurchaseOrder(BaseModel):
    class Status(models.TextChoices):
        ISSUED = "issued", "Issued"
        PARTIALLY_RECEIVED = "partially_received", "Partially received"
        RECEIVED = "received", "Received"
        CANCELLED = "cancelled", "Cancelled"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="purchase_orders",
    )
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.CASCADE,
        related_name="purchase_orders",
    )
    # Inventory item stocked when goods are received (optional).
    item = models.ForeignKey(
        "procurement.InventoryItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchase_orders",
    )
    order_no = models.CharField(max_length=64)
    vendor = models.ForeignKey(
        "finance.Vendor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchase_orders",
    )
    vendor_name = models.CharField(max_length=255, blank=True, default="")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1.00"))
    unit_cost = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.ISSUED, db_index=True
    )
    expected_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchase_orders",
    )

    class Meta:
        db_table = "procurement_purchase_order"
        ordering = ("-created_at",)
        unique_together = ("organization", "order_no")
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return f"{self.order_no} — {self.vendor_name or self.purchase_request.title}"

    @property
    def total(self) -> Decimal:
        return (self.quantity or Decimal("0")) * (self.unit_cost or Decimal("0"))

    @property
    def accepted_quantity(self) -> Decimal:
        return sum(
            (r.quantity_accepted or Decimal("0") for r in self.receipts.all()),
            Decimal("0.00"),
        )

    @property
    def remaining_quantity(self) -> Decimal:
        remaining = (self.quantity or Decimal("0")) - self.accepted_quantity
        return remaining if remaining > 0 else Decimal("0.00")


class GoodsReceipt(BaseModel):
    """Goods Received Note: one delivery (full or partial) against a PO."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="goods_receipts",
    )
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="receipts",
    )
    receipt_no = models.CharField(max_length=64)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_accepted = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.CharField(max_length=128, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="goods_receipts",
    )
    received_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "procurement_goods_receipt"
        ordering = ("-created_at",)
        unique_together = ("organization", "receipt_no")
        indexes = [models.Index(fields=["organization", "purchase_order"])]

    def __str__(self) -> str:
        return f"{self.receipt_no} — {self.purchase_order.order_no}"


class InventoryItem(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="inventory_items",
    )
    sku = models.CharField(max_length=64)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=64, blank=True, default="general")
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    reorder_level = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    unit_cost = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    location = models.CharField(max_length=128, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "procurement_inventory_item"
        ordering = ("name",)
        unique_together = ("organization", "sku")
        indexes = [models.Index(fields=["organization", "category"])]

    def __str__(self) -> str:
        return f"{self.sku} — {self.name}"

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.reorder_level


class StockMovement(BaseModel):
    class Type(models.TextChoices):
        IN = "in", "Stock in"
        OUT = "out", "Stock out"
        ADJUSTMENT = "adjustment", "Adjustment"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="stock_movements",
    )
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name="movements")
    movement_type = models.CharField(max_length=16, choices=Type.choices)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)
    reference = models.CharField(max_length=128, blank=True, default="")
    note = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )

    class Meta:
        db_table = "procurement_stock_movement"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["organization", "item"])]

    def __str__(self) -> str:
        return f"{self.item_id} {self.movement_type} {self.quantity}"


class ProcurementRFQ(BaseModel):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        AWARDED = "awarded", "Awarded"
        CANCELLED = "cancelled", "Cancelled"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="procurement_rfqs",
    )
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.CASCADE,
        related_name="rfqs",
    )
    rfq_no = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.OPEN, db_index=True
    )
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="procurement_rfqs",
    )
    awarded_quote = models.ForeignKey(
        "procurement.RFQQuote",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="awarded_for_rfqs",
    )

    class Meta:
        db_table = "procurement_rfq"
        ordering = ("-created_at",)
        unique_together = ("organization", "rfq_no")
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return f"{self.rfq_no} — {self.title}"


class RFQQuote(BaseModel):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        SELECTED = "selected", "Selected"
        REJECTED = "rejected", "Rejected"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="procurement_rfq_quotes",
    )
    rfq = models.ForeignKey(ProcurementRFQ, on_delete=models.CASCADE, related_name="quotes")
    vendor = models.ForeignKey(
        "finance.Vendor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rfq_quotes",
    )
    vendor_name = models.CharField(max_length=255, blank=True, default="")
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    lead_days = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.SUBMITTED, db_index=True
    )

    class Meta:
        db_table = "procurement_rfq_quote"
        ordering = ("amount", "lead_days", "created_at")
        indexes = [models.Index(fields=["organization", "rfq", "status"])]

    def __str__(self) -> str:
        return f"{self.vendor_name or self.vendor_id}: {self.amount} {self.currency}"


class PurchaseRequestLine(BaseModel):
    """Additive line-level detail for multi-line purchase requests."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="purchase_request_lines",
    )
    purchase_request = models.ForeignKey(
        PurchaseRequest, on_delete=models.CASCADE, related_name="lines"
    )
    line_no = models.PositiveIntegerField(default=1)
    item = models.ForeignKey(
        InventoryItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchase_request_lines",
    )
    description = models.CharField(max_length=255, blank=True, default="")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1.00"))
    estimated_unit_cost = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")

    class Meta:
        db_table = "procurement_purchase_request_line"
        ordering = ("line_no", "created_at")
        indexes = [models.Index(fields=["organization", "purchase_request"])]

    def __str__(self) -> str:
        return f"{self.purchase_request.request_no} / {self.line_no}"

    @property
    def estimated_total(self) -> Decimal:
        return (self.quantity or Decimal("0")) * (self.estimated_unit_cost or Decimal("0"))


class PurchaseOrderLine(BaseModel):
    """Additive line-level detail for multi-line purchase orders."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="purchase_order_lines",
    )
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name="lines"
    )
    request_line = models.ForeignKey(
        PurchaseRequestLine,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_lines",
    )
    line_no = models.PositiveIntegerField(default=1)
    item = models.ForeignKey(
        InventoryItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchase_order_lines",
    )
    description = models.CharField(max_length=255, blank=True, default="")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1.00"))
    unit_cost = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")

    class Meta:
        db_table = "procurement_purchase_order_line"
        ordering = ("line_no", "created_at")
        indexes = [models.Index(fields=["organization", "purchase_order"])]

    def __str__(self) -> str:
        return f"{self.purchase_order.order_no} / {self.line_no}"

    @property
    def total(self) -> Decimal:
        return (self.quantity or Decimal("0")) * (self.unit_cost or Decimal("0"))

    @property
    def accepted_quantity(self) -> Decimal:
        return sum(
            (r.quantity_accepted or Decimal("0") for r in self.receipt_lines.all()),
            Decimal("0.00"),
        )

    @property
    def remaining_quantity(self) -> Decimal:
        remaining = (self.quantity or Decimal("0")) - self.accepted_quantity
        return remaining if remaining > 0 else Decimal("0.00")


class GoodsReceiptLine(BaseModel):
    """Additive line-level detail for multi-line goods receipts."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="goods_receipt_lines",
    )
    goods_receipt = models.ForeignKey(GoodsReceipt, on_delete=models.CASCADE, related_name="lines")
    order_line = models.ForeignKey(
        PurchaseOrderLine, on_delete=models.CASCADE, related_name="receipt_lines"
    )
    item = models.ForeignKey(
        InventoryItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="goods_receipt_lines",
    )
    line_no = models.PositiveIntegerField(default=1)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_accepted = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "procurement_goods_receipt_line"
        ordering = ("line_no", "created_at")
        indexes = [models.Index(fields=["organization", "goods_receipt"])]

    def __str__(self) -> str:
        return f"{self.goods_receipt.receipt_no} / {self.line_no}"
