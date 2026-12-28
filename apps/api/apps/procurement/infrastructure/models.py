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
