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

export type ProcurementSummary = {
  purchase_requests: number;
  pending_requests: number;
  approved_requests: number;
  inventory_items: number;
  low_stock_items: number;
  inventory_value: string;
};
