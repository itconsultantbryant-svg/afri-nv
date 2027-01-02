export type PurchaseRequestLine = {
  id: string;
  line_no: number;
  item: string | null;
  item_name: string | null;
  description: string;
  quantity: string;
  estimated_unit_cost: string;
  estimated_total: string;
  currency: string;
};

export type PurchaseOrderLine = {
  id: string;
  line_no: number;
  item: string | null;
  item_name: string | null;
  description: string;
  quantity: string;
  unit_cost: string;
  total: string;
  accepted_quantity: string;
  remaining_quantity: string;
  currency: string;
};

export type GoodsReceiptLine = {
  id: string;
  line_no: number;
  order_line: string;
  item: string | null;
  item_name: string | null;
  quantity_received: string;
  quantity_accepted: string;
};

export type PurchaseRequest = {
  id: string;
  organization_id: string;
  request_no: string;
  title: string;
  description: string;
  category: string;
  quantity: string;
  estimated_unit_cost: string;
  estimated_total: string;
  currency: string;
  vendor_name: string;
  required_by: string | null;
  status: string;
  decision_notes: string;
  decided_at: string | null;
  created_at: string;
  updated_at: string;
  lines?: PurchaseRequestLine[];
};

export type InventoryItem = {
  id: string;
  organization_id: string;
  sku: string;
  name: string;
  description: string;
  category: string;
  quantity: string;
  reorder_level: string;
  unit_cost: string;
  currency: string;
  location: string;
  is_active: boolean;
  is_low_stock: boolean;
  created_at: string;
  updated_at: string;
};

export type StockMovement = {
  id: string;
  organization_id: string;
  item: string;
  item_name: string;
  movement_type: string;
  quantity: string;
  reference: string;
  note: string;
  created_at: string;
};

export type PurchaseOrder = {
  id: string;
  organization_id: string;
  purchase_request: string;
  purchase_request_no: string;
  purchase_request_title: string;
  item: string | null;
  item_name: string | null;
  order_no: string;
  vendor_name: string;
  quantity: string;
  unit_cost: string;
  total: string;
  accepted_quantity: string;
  remaining_quantity: string;
  currency: string;
  status: string;
  expected_date: string | null;
  notes: string;
  created_at: string;
  updated_at: string;
  lines?: PurchaseOrderLine[];
};

export type GoodsReceipt = {
  id: string;
  organization_id: string;
  purchase_order: string;
  order_no: string;
  receipt_no: string;
  quantity_received: string;
  quantity_accepted: string;
  reference: string;
  notes: string;
  received_at: string | null;
  created_at: string;
  lines?: GoodsReceiptLine[];
};

export type ProcurementSummary = {
  purchase_requests: number;
  pending_requests: number;
  approved_requests: number;
  purchase_orders: number;
  open_orders: number;
  goods_receipts: number;
  inventory_items: number;
  low_stock_items: number;
  inventory_value: string;
};
