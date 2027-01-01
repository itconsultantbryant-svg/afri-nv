import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type {
  GoodsReceipt,
  InventoryItem,
  ProcurementSummary,
  PurchaseOrder,
  PurchaseRequest,
  StockMovement,
} from "@/features/procurement/types";

export function fetchProcurementSummary(orgId: string): Promise<ProcurementSummary> {
  return api.get<ProcurementSummary>(withOrg(API_ENDPOINTS.procurement.summary, orgId));
}

export function fetchPurchaseRequests(
  orgId: string,
  filters?: { status?: string },
): Promise<PurchaseRequest[]> {
  let path = withOrg(API_ENDPOINTS.procurement.requests, orgId);
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  return api.get<PurchaseRequest[]>(path);
}

export function createPurchaseRequest(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<PurchaseRequest> {
  return api.post<PurchaseRequest>(API_ENDPOINTS.procurement.requests, {
    ...payload,
    organization_id: orgId,
  });
}

export function decidePurchaseRequest(
  orgId: string,
  id: string,
  decision: string,
  notes = "",
): Promise<PurchaseRequest> {
  return api.post<PurchaseRequest>(
    withOrg(API_ENDPOINTS.procurement.requestDecision(id, decision), orgId),
    { notes },
  );
}

export function fetchPurchaseOrders(
  orgId: string,
  filters?: { status?: string },
): Promise<PurchaseOrder[]> {
  let path = withOrg(API_ENDPOINTS.procurement.orders, orgId);
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  return api.get<PurchaseOrder[]>(path);
}

export function createPurchaseOrder(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<PurchaseOrder> {
  return api.post<PurchaseOrder>(API_ENDPOINTS.procurement.orders, {
    ...payload,
    organization_id: orgId,
  });
}

export function receivePurchaseOrder(
  orgId: string,
  orderId: string,
  payload: Record<string, unknown>,
): Promise<GoodsReceipt> {
  return api.post<GoodsReceipt>(
    withOrg(API_ENDPOINTS.procurement.orderReceive(orderId), orgId),
    payload,
  );
}

export function cancelPurchaseOrder(
  orgId: string,
  orderId: string,
  notes = "",
): Promise<PurchaseOrder> {
  return api.post<PurchaseOrder>(withOrg(API_ENDPOINTS.procurement.orderCancel(orderId), orgId), {
    notes,
  });
}

export function fetchGoodsReceipts(orgId: string): Promise<GoodsReceipt[]> {
  return api.get<GoodsReceipt[]>(withOrg(API_ENDPOINTS.procurement.receipts, orgId));
}

export function fetchInventory(
  orgId: string,
  filters?: { lowStock?: boolean },
): Promise<InventoryItem[]> {
  let path = withOrg(API_ENDPOINTS.procurement.inventory, orgId);
  if (filters?.lowStock) path += "&low_stock=true";
  return api.get<InventoryItem[]>(path);
}

export function createInventoryItem(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<InventoryItem> {
  return api.post<InventoryItem>(API_ENDPOINTS.procurement.inventory, {
    ...payload,
    organization_id: orgId,
  });
}

export function fetchMovements(orgId: string): Promise<StockMovement[]> {
  return api.get<StockMovement[]>(withOrg(API_ENDPOINTS.procurement.movements, orgId));
}

export function createMovement(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<StockMovement> {
  return api.post<StockMovement>(API_ENDPOINTS.procurement.movements, {
    ...payload,
    organization_id: orgId,
  });
}
