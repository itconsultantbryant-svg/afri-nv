"use client";

import { useState, type FormEvent } from "react";
import { Boxes, ClipboardList, PackagePlus, Plus, TrendingUp, X } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";
import {
  useCreateInventoryItem,
  useCreateMovement,
  useCreatePurchaseRequest,
  useDecidePurchaseRequest,
  useInventory,
  useMovements,
  useProcurementSummary,
  usePurchaseRequests,
} from "@/features/procurement/hooks";
import { cn } from "@/lib/utils/cn";

const emptyRequest = {
  title: "",
  description: "",
  category: "general",
  quantity: "1",
  estimated_unit_cost: "",
  vendor_name: "",
  required_by: "",
};

const emptyItem = {
  sku: "",
  name: "",
  description: "",
  category: "general",
  quantity: "0",
  reorder_level: "0",
  unit_cost: "",
  location: "",
};

const emptyMovement = {
  item_id: "",
  movement_type: "in",
  quantity: "",
  reference: "",
  note: "",
};

export function ProcurementWorkspace() {
  const [tab, setTab] = useState<"requests" | "inventory">("requests");
  const [showRequestForm, setShowRequestForm] = useState(false);
  const [showItemForm, setShowItemForm] = useState(false);
  const [requestForm, setRequestForm] = useState(emptyRequest);
  const [itemForm, setItemForm] = useState(emptyItem);
  const [movementForm, setMovementForm] = useState(emptyMovement);

  const summary = useProcurementSummary();
  const requests = usePurchaseRequests();
  const inventory = useInventory();
  const movements = useMovements();
  const createRequest = useCreatePurchaseRequest();
  const decideRequest = useDecidePurchaseRequest();
  const createItem = useCreateInventoryItem();
  const createMovement = useCreateMovement();

  function submitRequest(event: FormEvent) {
    event.preventDefault();
    createRequest.mutate(
      {
        ...requestForm,
        required_by: requestForm.required_by || null,
        estimated_unit_cost: requestForm.estimated_unit_cost || "0.00",
      },
      {
        onSuccess: () => {
          setRequestForm(emptyRequest);
          setShowRequestForm(false);
        },
      },
    );
  }

  function submitItem(event: FormEvent) {
    event.preventDefault();
    createItem.mutate(
      {
        ...itemForm,
        unit_cost: itemForm.unit_cost || "0.00",
      },
      {
        onSuccess: () => {
          setItemForm(emptyItem);
          setShowItemForm(false);
        },
      },
    );
  }

  function submitMovement(event: FormEvent) {
    event.preventDefault();
    createMovement.mutate(movementForm, {
      onSuccess: () => setMovementForm({ ...emptyMovement, item_id: movementForm.item_id }),
    });
  }

  if (summary.isError) {
    return (
      <div>
        <PageHeader
          title="Procurement & Inventory"
          description="Purchase requests, approvals, and stock control."
        />
        <ErrorState message="Could not load procurement data. Check your organization permissions." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Procurement & Inventory"
        description="Request purchases through maker-checker approvals and keep stock levels accurate with atomic movements."
        actions={
          <Button
            onClick={() => {
              if (tab === "requests") setShowRequestForm((value) => !value);
              else setShowItemForm((value) => !value);
            }}
          >
            <Plus className="mr-1.5 h-4 w-4" />
            {tab === "requests" ? "New request" : "Add inventory item"}
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summary.isLoading ? (
          Array.from({ length: 4 }).map((_, index) => <Skeleton key={index} className="h-28" />)
        ) : (
          <>
            <KpiCard
              label="Pending approvals"
              value={summary.data?.pending_requests ?? 0}
              hint={`${summary.data?.purchase_requests ?? 0} total requests`}
              tone={(summary.data?.pending_requests ?? 0) > 0 ? "warning" : "default"}
              icon={ClipboardList}
            />
            <KpiCard
              label="Approved"
              value={summary.data?.approved_requests ?? 0}
              tone="positive"
              icon={ClipboardList}
            />
            <KpiCard
              label="Inventory items"
              value={summary.data?.inventory_items ?? 0}
              hint={`${summary.data?.low_stock_items ?? 0} low stock`}
              tone={(summary.data?.low_stock_items ?? 0) > 0 ? "warning" : "default"}
              icon={Boxes}
            />
            <KpiCard
              label="Inventory value"
              value={formatMoney(summary.data?.inventory_value, "USD")}
              icon={TrendingUp}
            />
          </>
        )}
      </div>

      <div className="border-border bg-card flex gap-1 rounded-xl border p-1.5">
        {(["requests", "inventory"] as const).map((item) => (
          <button
            key={item}
            type="button"
            onClick={() => setTab(item)}
            className={cn(
              "rounded-lg px-4 py-1.5 text-sm font-medium transition-colors",
              tab === item
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-muted",
            )}
          >
            {item === "requests" ? "Purchase requests" : "Inventory & movements"}
          </button>
        ))}
      </div>

      {tab === "requests" ? (
        <>
          {showRequestForm ? (
            <form
              onSubmit={submitRequest}
              className="border-border bg-card space-y-4 rounded-xl border p-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="font-display font-semibold">New purchase request</h2>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowRequestForm(false)}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
              <div className="grid gap-4 md:grid-cols-4">
                <div className="space-y-1.5 md:col-span-2">
                  <Label>Title *</Label>
                  <Input
                    required
                    value={requestForm.title}
                    onChange={(e) => setRequestForm({ ...requestForm, title: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Category</Label>
                  <Input
                    value={requestForm.category}
                    onChange={(e) => setRequestForm({ ...requestForm, category: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Vendor</Label>
                  <Input
                    value={requestForm.vendor_name}
                    onChange={(e) =>
                      setRequestForm({ ...requestForm, vendor_name: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Quantity *</Label>
                  <Input
                    type="number"
                    min="0.01"
                    step="0.01"
                    required
                    value={requestForm.quantity}
                    onChange={(e) => setRequestForm({ ...requestForm, quantity: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Unit cost (USD)</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={requestForm.estimated_unit_cost}
                    onChange={(e) =>
                      setRequestForm({ ...requestForm, estimated_unit_cost: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Required by</Label>
                  <Input
                    type="date"
                    value={requestForm.required_by}
                    onChange={(e) =>
                      setRequestForm({ ...requestForm, required_by: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5 md:col-span-4">
                  <Label>Description</Label>
                  <Textarea
                    className="min-h-[60px]"
                    value={requestForm.description}
                    onChange={(e) =>
                      setRequestForm({ ...requestForm, description: e.target.value })
                    }
                  />
                </div>
              </div>
              <Button type="submit" disabled={createRequest.isPending}>
                {createRequest.isPending ? "Submitting…" : "Submit request"}
              </Button>
            </form>
          ) : null}

          <div className="border-border bg-card overflow-hidden rounded-xl border">
            <div className="border-border border-b p-4">
              <h2 className="font-display font-semibold">Purchase requests</h2>
            </div>
            {requests.isLoading ? (
              <div className="p-4">
                <Skeleton className="h-32 w-full" />
              </div>
            ) : (requests.data ?? []).length === 0 ? (
              <div className="p-4">
                <EmptyState
                  title="No purchase requests"
                  description="Submit a request to route it through approval."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                    <tr>
                      <th className="px-4 py-2.5">Request</th>
                      <th className="px-4 py-2.5">Qty</th>
                      <th className="px-4 py-2.5">Estimated total</th>
                      <th className="px-4 py-2.5">Vendor</th>
                      <th className="px-4 py-2.5">Required by</th>
                      <th className="px-4 py-2.5">Status</th>
                      <th className="px-4 py-2.5 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(requests.data ?? []).map((request) => (
                      <tr key={request.id} className="border-border border-t align-top">
                        <td className="px-4 py-3">
                          <p className="font-medium">{request.title}</p>
                          <p className="text-muted-foreground text-xs">
                            {request.request_no} · {humanize(request.category)}
                          </p>
                        </td>
                        <td className="px-4 py-3">{request.quantity}</td>
                        <td className="px-4 py-3">
                          {formatMoney(request.estimated_total, request.currency)}
                        </td>
                        <td className="px-4 py-3">{request.vendor_name || "—"}</td>
                        <td className="px-4 py-3">{request.required_by || "—"}</td>
                        <td className="px-4 py-3">
                          <StatusPill status={request.status} />
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex flex-wrap justify-end gap-1.5">
                            {request.status === "pending" ? (
                              <>
                                <Button
                                  size="sm"
                                  onClick={() =>
                                    decideRequest.mutate({
                                      id: request.id,
                                      decision: "approve",
                                    })
                                  }
                                  disabled={decideRequest.isPending}
                                >
                                  Approve
                                </Button>
                                <Button
                                  size="sm"
                                  variant="outline"
                                  onClick={() =>
                                    decideRequest.mutate({
                                      id: request.id,
                                      decision: "reject",
                                    })
                                  }
                                  disabled={decideRequest.isPending}
                                >
                                  Reject
                                </Button>
                              </>
                            ) : null}
                            {request.status === "approved" ? (
                              <Button
                                size="sm"
                                onClick={() =>
                                  decideRequest.mutate({
                                    id: request.id,
                                    decision: "order",
                                  })
                                }
                                disabled={decideRequest.isPending}
                              >
                                Mark ordered
                              </Button>
                            ) : null}
                            {request.status === "ordered" ? (
                              <Button
                                size="sm"
                                onClick={() =>
                                  decideRequest.mutate({
                                    id: request.id,
                                    decision: "receive",
                                  })
                                }
                                disabled={decideRequest.isPending}
                              >
                                Mark received
                              </Button>
                            ) : null}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      ) : (
        <>
          {showItemForm ? (
            <form
              onSubmit={submitItem}
              className="border-border bg-card space-y-4 rounded-xl border p-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="font-display font-semibold">Add inventory item</h2>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowItemForm(false)}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
              <div className="grid gap-4 md:grid-cols-4">
                <div className="space-y-1.5">
                  <Label>SKU *</Label>
                  <Input
                    required
                    value={itemForm.sku}
                    onChange={(e) => setItemForm({ ...itemForm, sku: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5 md:col-span-2">
                  <Label>Name *</Label>
                  <Input
                    required
                    value={itemForm.name}
                    onChange={(e) => setItemForm({ ...itemForm, name: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Category</Label>
                  <Input
                    value={itemForm.category}
                    onChange={(e) => setItemForm({ ...itemForm, category: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Opening quantity</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={itemForm.quantity}
                    onChange={(e) => setItemForm({ ...itemForm, quantity: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Reorder level</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={itemForm.reorder_level}
                    onChange={(e) => setItemForm({ ...itemForm, reorder_level: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Unit cost (USD)</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={itemForm.unit_cost}
                    onChange={(e) => setItemForm({ ...itemForm, unit_cost: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Location</Label>
                  <Input
                    value={itemForm.location}
                    onChange={(e) => setItemForm({ ...itemForm, location: e.target.value })}
                  />
                </div>
              </div>
              <Button type="submit" disabled={createItem.isPending}>
                {createItem.isPending ? "Saving…" : "Save item"}
              </Button>
            </form>
          ) : null}

          <div className="grid gap-4 lg:grid-cols-3">
            <div className="border-border bg-card overflow-hidden rounded-xl border lg:col-span-2">
              <div className="border-border border-b p-4">
                <h2 className="font-display font-semibold">Inventory</h2>
              </div>
              {inventory.isLoading ? (
                <div className="p-4">
                  <Skeleton className="h-32 w-full" />
                </div>
              ) : (inventory.data ?? []).length === 0 ? (
                <div className="p-4">
                  <EmptyState
                    title="No inventory items"
                    description="Add an item to start tracking quantities and low-stock alerts."
                  />
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                      <tr>
                        <th className="px-4 py-2.5">Item</th>
                        <th className="px-4 py-2.5">On hand</th>
                        <th className="px-4 py-2.5">Reorder at</th>
                        <th className="px-4 py-2.5">Unit cost</th>
                        <th className="px-4 py-2.5">Location</th>
                        <th className="px-4 py-2.5">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(inventory.data ?? []).map((item) => (
                        <tr key={item.id} className="border-border border-t">
                          <td className="px-4 py-3">
                            <p className="font-medium">{item.name}</p>
                            <p className="text-muted-foreground text-xs">
                              {item.sku} · {humanize(item.category)}
                            </p>
                          </td>
                          <td className="px-4 py-3 font-medium">{item.quantity}</td>
                          <td className="px-4 py-3">{item.reorder_level}</td>
                          <td className="px-4 py-3">
                            {formatMoney(item.unit_cost, item.currency)}
                          </td>
                          <td className="px-4 py-3">{item.location || "—"}</td>
                          <td className="px-4 py-3">
                            {item.is_low_stock ? (
                              <StatusPill status="low_stock" />
                            ) : (
                              <StatusPill status="in_stock" />
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="space-y-4">
              <form
                onSubmit={submitMovement}
                className="border-border bg-card space-y-3 rounded-xl border p-4"
              >
                <h2 className="font-display flex items-center gap-2 text-sm font-semibold">
                  <PackagePlus className="h-4 w-4" /> Record stock movement
                </h2>
                <Select
                  required
                  value={movementForm.item_id}
                  onChange={(e) => setMovementForm({ ...movementForm, item_id: e.target.value })}
                >
                  <option value="">Select item</option>
                  {(inventory.data ?? []).map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name} ({item.quantity})
                    </option>
                  ))}
                </Select>
                <div className="grid grid-cols-2 gap-2">
                  <Select
                    value={movementForm.movement_type}
                    onChange={(e) =>
                      setMovementForm({ ...movementForm, movement_type: e.target.value })
                    }
                  >
                    <option value="in">Stock in</option>
                    <option value="out">Stock out</option>
                    <option value="adjustment">Adjustment (set)</option>
                  </Select>
                  <Input
                    type="number"
                    min="0.01"
                    step="0.01"
                    required
                    placeholder="Quantity"
                    value={movementForm.quantity}
                    onChange={(e) => setMovementForm({ ...movementForm, quantity: e.target.value })}
                  />
                </div>
                <Input
                  placeholder="Reference (PO, invoice…)"
                  value={movementForm.reference}
                  onChange={(e) => setMovementForm({ ...movementForm, reference: e.target.value })}
                />
                <Input
                  placeholder="Note"
                  value={movementForm.note}
                  onChange={(e) => setMovementForm({ ...movementForm, note: e.target.value })}
                />
                <Button type="submit" className="w-full" disabled={createMovement.isPending}>
                  {createMovement.isPending ? "Recording…" : "Record movement"}
                </Button>
              </form>

              <div className="border-border bg-card rounded-xl border p-4">
                <h2 className="font-display mb-2 text-sm font-semibold">Recent movements</h2>
                {movements.isLoading ? (
                  <Skeleton className="h-24 w-full" />
                ) : (movements.data ?? []).length === 0 ? (
                  <p className="text-muted-foreground text-sm">No movements recorded yet.</p>
                ) : (
                  <div className="space-y-2">
                    {(movements.data ?? []).slice(0, 8).map((movement) => (
                      <div
                        key={movement.id}
                        className="flex items-start justify-between gap-2 text-xs"
                      >
                        <div>
                          <p className="font-medium">{movement.item_name}</p>
                          <p className="text-muted-foreground">
                            {humanize(movement.movement_type)} · {movement.quantity}
                            {movement.reference ? ` · ${movement.reference}` : ""}
                          </p>
                        </div>
                        <span className="text-muted-foreground whitespace-nowrap">
                          {new Date(movement.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
