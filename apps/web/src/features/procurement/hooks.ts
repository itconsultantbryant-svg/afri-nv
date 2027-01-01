"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  cancelPurchaseOrder,
  createInventoryItem,
  createMovement,
  createPurchaseOrder,
  createPurchaseRequest,
  decidePurchaseRequest,
  fetchGoodsReceipts,
  fetchInventory,
  fetchMovements,
  fetchProcurementSummary,
  fetchPurchaseOrders,
  fetchPurchaseRequests,
  receivePurchaseOrder,
} from "@/features/procurement/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const procurementKeys = {
  all: ["procurement"] as const,
  summary: (orgId: string) => ["procurement", "summary", orgId] as const,
  requests: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["procurement", "requests", orgId, filters ?? {}] as const,
  inventory: (orgId: string, filters?: Record<string, boolean | undefined>) =>
    ["procurement", "inventory", orgId, filters ?? {}] as const,
  movements: (orgId: string) => ["procurement", "movements", orgId] as const,
  orders: (orgId: string) => ["procurement", "orders", orgId] as const,
  receipts: (orgId: string) => ["procurement", "receipts", orgId] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidateProcurement() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: procurementKeys.all });
  };
}

export function useProcurementSummary() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: procurementKeys.summary(orgId),
    queryFn: () => fetchProcurementSummary(orgId),
    enabled: Boolean(orgId),
  });
}

export function usePurchaseRequests(filters?: { status?: string }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: procurementKeys.requests(orgId, filters),
    queryFn: () => fetchPurchaseRequests(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useInventory(filters?: { lowStock?: boolean }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: procurementKeys.inventory(orgId, filters),
    queryFn: () => fetchInventory(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useMovements() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: procurementKeys.movements(orgId),
    queryFn: () => fetchMovements(orgId),
    enabled: Boolean(orgId),
  });
}

export function useCreatePurchaseRequest() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProcurement();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createPurchaseRequest(orgId, payload),
    onSuccess: () => {
      toast.success("Purchase request submitted");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDecidePurchaseRequest() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProcurement();
  return useMutation({
    mutationFn: (input: { id: string; decision: string; notes?: string }) =>
      decidePurchaseRequest(orgId, input.id, input.decision, input.notes),
    onSuccess: (item) => {
      toast.success(`Request ${item.status.replace(/_/g, " ")}`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateInventoryItem() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProcurement();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createInventoryItem(orgId, payload),
    onSuccess: () => {
      toast.success("Inventory item created");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateMovement() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProcurement();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createMovement(orgId, payload),
    onSuccess: () => {
      toast.success("Stock movement recorded");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function usePurchaseOrders() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: procurementKeys.orders(orgId),
    queryFn: () => fetchPurchaseOrders(orgId),
    enabled: Boolean(orgId),
  });
}

export function useGoodsReceipts() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: procurementKeys.receipts(orgId),
    queryFn: () => fetchGoodsReceipts(orgId),
    enabled: Boolean(orgId),
  });
}

export function useCreatePurchaseOrder() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProcurement();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createPurchaseOrder(orgId, payload),
    onSuccess: (order) => {
      toast.success(`Purchase order ${order.order_no} issued`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useReceivePurchaseOrder() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProcurement();
  return useMutation({
    mutationFn: (input: { orderId: string; payload: Record<string, unknown> }) =>
      receivePurchaseOrder(orgId, input.orderId, input.payload),
    onSuccess: (receipt) => {
      toast.success(`Goods received (${receipt.receipt_no})`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCancelPurchaseOrder() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProcurement();
  return useMutation({
    mutationFn: (orderId: string) => cancelPurchaseOrder(orgId, orderId),
    onSuccess: () => {
      toast.success("Purchase order cancelled — request reopened for approval");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
