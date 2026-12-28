import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type {
  InventoryItem,
  ProcurementSummary,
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
