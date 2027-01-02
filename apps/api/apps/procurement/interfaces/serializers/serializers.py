from __future__ import annotations

from rest_framework import serializers

from apps.procurement.infrastructure.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseRequest,
    PurchaseRequestLine,
    StockMovement,
)


class PurchaseRequestLineSerializer(serializers.ModelSerializer):
    estimated_total = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    item_name = serializers.CharField(source="item.name", read_only=True, default=None)

    class Meta:
        model = PurchaseRequestLine
        fields = "__all__"


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    total = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    accepted_quantity = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    remaining_quantity = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    item_name = serializers.CharField(source="item.name", read_only=True, default=None)

    class Meta:
        model = PurchaseOrderLine
        fields = "__all__"


class GoodsReceiptLineSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.name", read_only=True, default=None)

    class Meta:
        model = GoodsReceiptLine
        fields = "__all__"


class PurchaseRequestSerializer(serializers.ModelSerializer):
    estimated_total = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    lines = PurchaseRequestLineSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseRequest
        fields = "__all__"


class PurchaseRequestWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.CharField(required=False, allow_blank=True, default="general")
    quantity = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, default="1.00"
    )
    estimated_unit_cost = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default="0.00"
    )
    # Blank means "use the organization's base currency" (service default).
    currency = serializers.CharField(required=False, allow_blank=True, default="", max_length=8)
    vendor_id = serializers.UUIDField(required=False, allow_null=True)
    vendor_name = serializers.CharField(required=False, allow_blank=True, default="")
    required_by = serializers.DateField(required=False, allow_null=True)
    lines = serializers.ListField(child=serializers.DictField(), required=False, allow_empty=False)


class PurchaseDecisionSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class InventoryItemSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = InventoryItem
        fields = "__all__"


class InventoryItemWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    sku = serializers.CharField(max_length=64)
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.CharField(required=False, allow_blank=True, default="general")
    quantity = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, default="0.00"
    )
    reorder_level = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, default="0.00"
    )
    unit_cost = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default="0.00"
    )
    currency = serializers.CharField(required=False, default="USD", max_length=8)
    location = serializers.CharField(required=False, allow_blank=True, default="")
    is_active = serializers.BooleanField(required=False, default=True)


class InventoryItemUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False, allow_blank=True)
    reorder_level = serializers.DecimalField(required=False, max_digits=14, decimal_places=2)
    unit_cost = serializers.DecimalField(required=False, max_digits=18, decimal_places=2)
    currency = serializers.CharField(required=False, max_length=8)
    location = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)


class StockMovementSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.name", read_only=True)

    class Meta:
        model = StockMovement
        fields = "__all__"


class PurchaseOrderSerializer(serializers.ModelSerializer):
    total = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    accepted_quantity = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    remaining_quantity = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    purchase_request_no = serializers.CharField(
        source="purchase_request.request_no", read_only=True
    )
    purchase_request_title = serializers.CharField(source="purchase_request.title", read_only=True)
    item_name = serializers.CharField(source="item.name", read_only=True, default=None)
    lines = PurchaseOrderLineSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = "__all__"


class PurchaseOrderWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    purchase_request_id = serializers.UUIDField()
    item_id = serializers.UUIDField(required=False, allow_null=True)
    vendor_id = serializers.UUIDField(required=False, allow_null=True)
    vendor_name = serializers.CharField(required=False, allow_blank=True, default="")
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    unit_cost = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    expected_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    lines = serializers.ListField(child=serializers.DictField(), required=False, allow_empty=False)


class GoodsReceiptSerializer(serializers.ModelSerializer):
    order_no = serializers.CharField(source="purchase_order.order_no", read_only=True)
    lines = GoodsReceiptLineSerializer(many=True, read_only=True)

    class Meta:
        model = GoodsReceipt
        fields = "__all__"


class GoodsReceiptWriteSerializer(serializers.Serializer):
    quantity_received = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    quantity_accepted = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    lines = serializers.ListField(child=serializers.DictField(), required=False, allow_empty=False)


class StockMovementWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    item_id = serializers.UUIDField()
    movement_type = serializers.CharField()
    quantity = serializers.DecimalField(max_digits=14, decimal_places=2)
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    note = serializers.CharField(required=False, allow_blank=True, default="")
