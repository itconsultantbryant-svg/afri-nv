"use client";

import { Fragment, useState, type FormEvent } from "react";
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
  useCancelPurchaseOrder,
  useCreateInventoryItem,
  useCreateMovement,
  useCreatePurchaseOrder,
  useCreatePurchaseRequest,
  useDecidePurchaseRequest,
  useGoodsReceipts,
  useInventory,
  useMovements,
  useProcurementSummary,
  usePurchaseOrders,
  usePurchaseRequests,
  useReceivePurchaseOrder,
} from "@/features/procurement/hooks";
import { cn } from "@/lib/utils/cn";

type RequestLineDraft = {
  description: string;
  item_id: string;
  quantity: string;
  estimated_unit_cost: string;
};

type ReceiveLineDraft = {
  order_line_id: string;
  description: string;
  remaining_quantity: string;
  quantity_received: string;
  quantity_accepted: string;
};

const emptyRequestLine: RequestLineDraft = {
  description: "",
  item_id: "",
  quantity: "1",
  estimated_unit_cost: "",
};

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
  const [tab, setTab] = useState<"requests" | "orders" | "inventory">("requests");
  const [showRequestForm, setShowRequestForm] = useState(false);
  const [showItemForm, setShowItemForm] = useState(false);
  const [showOrderForm, setShowOrderForm] = useState(false);
  const [orderForm, setOrderForm] = useState({
    purchase_request_id: "",
    vendor_name: "",
    quantity: "",
    unit_cost: "",
    item_id: "",
    expected_date: "",
  });
  const [receivingFor, setReceivingFor] = useState<string | null>(null);
  const [receiveForm, setReceiveForm] = useState({
    quantity_received: "",
    quantity_accepted: "",
    reference: "",
  });
  const [receiveLines, setReceiveLines] = useState<ReceiveLineDraft[]>([]);
  const [confirmingCancelOrder, setConfirmingCancelOrder] = useState<string | null>(null);
  const [requestForm, setRequestForm] = useState(emptyRequest);
  const [requestLines, setRequestLines] = useState<RequestLineDraft[]>([]);
  const [itemForm, setItemForm] = useState(emptyItem);
  const [movementForm, setMovementForm] = useState(emptyMovement);

  const summary = useProcurementSummary();
  const requests = usePurchaseRequests();
  const inventory = useInventory();
  const movements = useMovements();
  const orders = usePurchaseOrders();
  const receipts = useGoodsReceipts();
  const createRequest = useCreatePurchaseRequest();
  const decideRequest = useDecidePurchaseRequest();
  const createItem = useCreateInventoryItem();
  const createMovement = useCreateMovement();
  const createOrder = useCreatePurchaseOrder();
  const receiveOrder = useReceivePurchaseOrder();
  const cancelOrder = useCancelPurchaseOrder();

  function submitRequest(event: FormEvent) {
    event.preventDefault();
    const useLines = requestLines.length > 0;
    createRequest.mutate(
      {
        ...requestForm,
        required_by: requestForm.required_by || null,
        ...(useLines
          ? {
              lines: requestLines.map((line) => ({
                description: line.description || undefined,
                item_id: line.item_id || undefined,
                quantity: line.quantity,
                estimated_unit_cost: line.estimated_unit_cost || "0.00",
              })),
            }
          : { estimated_unit_cost: requestForm.estimated_unit_cost || "0.00" }),
      },
      {
        onSuccess: () => {
          setRequestForm(emptyRequest);
          setRequestLines([]);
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

  function submitOrder(event: FormEvent) {
    event.preventDefault();
    const selectedRequest = (requests.data ?? []).find(
      (r) => r.id === orderForm.purchase_request_id,
    );
    const inheritsLines = Boolean(selectedRequest?.lines?.length);
    createOrder.mutate(
      {
        purchase_request_id: orderForm.purchase_request_id,
        vendor_name: orderForm.vendor_name || undefined,
        ...(inheritsLines
          ? {}
          : {
              quantity: orderForm.quantity || undefined,
              unit_cost: orderForm.unit_cost || undefined,
              item_id: orderForm.item_id || null,
            }),
        expected_date: orderForm.expected_date || null,
      },
      {
        onSuccess: () => {
          setShowOrderForm(false);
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
              else if (tab === "orders") setShowOrderForm((value) => !value);
              else setShowItemForm((value) => !value);
            }}
          >
            <Plus className="mr-1.5 h-4 w-4" />
            {tab === "requests"
              ? "New request"
              : tab === "orders"
                ? "New purchase order"
                : "Add inventory item"}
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
              hint={`${summary.data?.open_orders ?? 0} open orders`}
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
        {(["requests", "orders", "inventory"] as const).map((item) => (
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
            {item === "requests"
              ? "Purchase requests"
              : item === "orders"
                ? "Orders & receipts"
                : "Inventory & movements"}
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

              <div className="border-border rounded-lg border p-3">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium">Request lines (optional)</p>
                    <p className="text-muted-foreground text-xs">
                      Add multiple items. When lines are present, quantity and unit cost above are
                      computed from the lines.
                    </p>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => setRequestLines((prev) => [...prev, { ...emptyRequestLine }])}
                  >
                    <Plus className="mr-1 h-3.5 w-3.5" /> Add line
                  </Button>
                </div>
                {requestLines.length > 0 ? (
                  <div className="space-y-2">
                    {requestLines.map((line, index) => (
                      <div key={index} className="flex flex-wrap items-end gap-2">
                        <div className="min-w-[160px] flex-1 space-y-1">
                          <Label className="text-xs">Item / description</Label>
                          <Input
                            value={line.description}
                            onChange={(e) =>
                              setRequestLines((prev) =>
                                prev.map((row, i) =>
                                  i === index ? { ...row, description: e.target.value } : row,
                                ),
                              )
                            }
                            placeholder="e.g. Blue pens"
                          />
                        </div>
                        <div className="w-32 space-y-1">
                          <Label className="text-xs">Qty *</Label>
                          <Input
                            type="number"
                            min="0.01"
                            step="0.01"
                            required
                            value={line.quantity}
                            onChange={(e) =>
                              setRequestLines((prev) =>
                                prev.map((row, i) =>
                                  i === index ? { ...row, quantity: e.target.value } : row,
                                ),
                              )
                            }
                          />
                        </div>
                        <div className="w-36 space-y-1">
                          <Label className="text-xs">Unit cost</Label>
                          <Input
                            type="number"
                            min="0"
                            step="0.01"
                            value={line.estimated_unit_cost}
                            onChange={(e) =>
                              setRequestLines((prev) =>
                                prev.map((row, i) =>
                                  i === index
                                    ? { ...row, estimated_unit_cost: e.target.value }
                                    : row,
                                ),
                              )
                            }
                          />
                        </div>
                        <Button
                          type="button"
                          size="icon"
                          variant="ghost"
                          aria-label={`Remove line ${index + 1}`}
                          onClick={() =>
                            setRequestLines((prev) => prev.filter((_, i) => i !== index))
                          }
                        >
                          <X className="h-4 w-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                ) : null}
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
                          {request.lines?.length ? (
                            <ul className="text-muted-foreground mt-1 space-y-0.5 text-xs">
                              {request.lines.map((line) => (
                                <li key={line.id}>
                                  {line.line_no}. {line.description} · {line.quantity} ×{" "}
                                  {formatMoney(line.estimated_unit_cost, line.currency)}
                                </li>
                              ))}
                            </ul>
                          ) : null}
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
                                onClick={() => {
                                  setOrderForm((prev) => ({
                                    ...prev,
                                    purchase_request_id: request.id,
                                    vendor_name: request.vendor_name,
                                    quantity: request.quantity,
                                    unit_cost: request.estimated_unit_cost,
                                  }));
                                  setTab("orders");
                                  setShowOrderForm(true);
                                }}
                              >
                                Create PO
                              </Button>
                            ) : null}
                            {request.status === "ordered" ? (
                              <Button size="sm" variant="outline" onClick={() => setTab("orders")}>
                                Receive in Orders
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
      ) : tab === "orders" ? (
        <>
          {showOrderForm ? (
            <form
              onSubmit={submitOrder}
              className="border-border bg-card space-y-4 rounded-xl border p-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="font-display font-semibold">New purchase order</h2>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowOrderForm(false)}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
              <p className="text-muted-foreground text-sm">
                Created from an approved purchase request. Receiving accepted quantities stocks the
                linked inventory item.
              </p>
              {(requests.data ?? []).find((r) => r.id === orderForm.purchase_request_id)?.lines
                ?.length ? (
                <p className="text-muted-foreground rounded-lg border p-2 text-xs">
                  This request has multiple lines — the purchase order and its receiving form will
                  inherit them automatically.
                </p>
              ) : null}
              <div className="grid gap-4 md:grid-cols-4">
                <div className="space-y-1.5 md:col-span-2">
                  <Label>Approved request *</Label>
                  <Select
                    required
                    value={orderForm.purchase_request_id}
                    onChange={(e) =>
                      setOrderForm({ ...orderForm, purchase_request_id: e.target.value })
                    }
                  >
                    <option value="">Select an approved request…</option>
                    {(requests.data ?? [])
                      .filter((r) => r.status === "approved")
                      .map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.request_no} — {r.title}
                        </option>
                      ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Vendor</Label>
                  <Input
                    value={orderForm.vendor_name}
                    onChange={(e) => setOrderForm({ ...orderForm, vendor_name: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Stock into item</Label>
                  <Select
                    value={orderForm.item_id}
                    onChange={(e) => setOrderForm({ ...orderForm, item_id: e.target.value })}
                  >
                    <option value="">None (no stock posting)</option>
                    {(inventory.data ?? []).map((i) => (
                      <option key={i.id} value={i.id}>
                        {i.sku} — {i.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Quantity</Label>
                  <Input
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={orderForm.quantity}
                    onChange={(e) => setOrderForm({ ...orderForm, quantity: e.target.value })}
                    placeholder="Defaults to request qty"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Unit cost (USD)</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={orderForm.unit_cost}
                    onChange={(e) => setOrderForm({ ...orderForm, unit_cost: e.target.value })}
                    placeholder="Defaults to estimate"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Expected date</Label>
                  <Input
                    type="date"
                    value={orderForm.expected_date}
                    onChange={(e) => setOrderForm({ ...orderForm, expected_date: e.target.value })}
                  />
                </div>
              </div>
              <Button
                type="submit"
                disabled={createOrder.isPending || !orderForm.purchase_request_id}
              >
                {createOrder.isPending ? "Issuing…" : "Issue purchase order"}
              </Button>
            </form>
          ) : null}

          <div className="border-border bg-card overflow-hidden rounded-xl border">
            <div className="border-border border-b p-4">
              <h2 className="font-display font-semibold">Purchase orders</h2>
            </div>
            {orders.isLoading ? (
              <div className="p-4">
                <Skeleton className="h-32 w-full" />
              </div>
            ) : (orders.data ?? []).length === 0 ? (
              <div className="p-4">
                <EmptyState
                  title="No purchase orders yet"
                  description="Approve a purchase request, then create a PO from here or from the request row."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                    <tr>
                      <th className="px-4 py-2.5">Order</th>
                      <th className="px-4 py-2.5">Vendor</th>
                      <th className="px-4 py-2.5">Ordered / accepted</th>
                      <th className="px-4 py-2.5">Total</th>
                      <th className="px-4 py-2.5">Stock item</th>
                      <th className="px-4 py-2.5">Status</th>
                      <th className="px-4 py-2.5 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(orders.data ?? []).map((order) => (
                      <Fragment key={order.id}>
                        <tr className="border-border border-t align-top">
                          <td className="px-4 py-3">
                            <p className="font-medium">{order.order_no}</p>
                            <p className="text-muted-foreground text-xs">
                              {order.purchase_request_no} · {order.purchase_request_title}
                            </p>
                          </td>
                          <td className="px-4 py-3">{order.vendor_name || "—"}</td>
                          <td className="px-4 py-3">
                            {order.quantity} / {order.accepted_quantity} accepted
                            <p className="text-muted-foreground text-xs">
                              {order.remaining_quantity} remaining
                              {order.expected_date ? ` · expected ${order.expected_date}` : ""}
                            </p>
                          </td>
                          <td className="px-4 py-3">{formatMoney(order.total, order.currency)}</td>
                          <td className="px-4 py-3">
                            {order.item_name || "—"}
                            {order.lines?.length ? (
                              <ul className="text-muted-foreground mt-1 space-y-0.5 text-xs">
                                {order.lines.map((line) => (
                                  <li key={line.id}>
                                    {line.line_no}. {line.description} · {line.accepted_quantity}/
                                    {line.quantity}
                                  </li>
                                ))}
                              </ul>
                            ) : null}
                          </td>
                          <td className="px-4 py-3">
                            <StatusPill status={order.status} />
                          </td>
                          <td className="px-4 py-3 text-right">
                            <div className="flex flex-wrap justify-end gap-1.5">
                              {order.status === "issued" ||
                              order.status === "partially_received" ? (
                                <>
                                  <Button
                                    size="sm"
                                    onClick={() => {
                                      setReceivingFor(receivingFor === order.id ? null : order.id);
                                      setReceiveForm({
                                        quantity_received: order.remaining_quantity,
                                        quantity_accepted: order.remaining_quantity,
                                        reference: "",
                                      });
                                      setReceiveLines(
                                        (order.lines ?? [])
                                          .filter((line) => Number(line.remaining_quantity) > 0)
                                          .map((line) => ({
                                            order_line_id: line.id,
                                            description: line.description,
                                            remaining_quantity: line.remaining_quantity,
                                            quantity_received: line.remaining_quantity,
                                            quantity_accepted: line.remaining_quantity,
                                          })),
                                      );
                                    }}
                                  >
                                    Receive
                                  </Button>
                                  {confirmingCancelOrder === order.id ? (
                                    <>
                                      <Button
                                        size="sm"
                                        variant="destructive"
                                        disabled={cancelOrder.isPending}
                                        onClick={() =>
                                          cancelOrder.mutate(order.id, {
                                            onSettled: () => setConfirmingCancelOrder(null),
                                          })
                                        }
                                      >
                                        Confirm cancel
                                      </Button>
                                      <Button
                                        size="sm"
                                        variant="outline"
                                        onClick={() => setConfirmingCancelOrder(null)}
                                      >
                                        Keep
                                      </Button>
                                    </>
                                  ) : (
                                    <Button
                                      size="sm"
                                      variant="outline"
                                      onClick={() => setConfirmingCancelOrder(order.id)}
                                    >
                                      Cancel
                                    </Button>
                                  )}
                                </>
                              ) : null}
                            </div>
                          </td>
                        </tr>
                        {receivingFor === order.id ? (
                          <tr
                            key={`${order.id}-receive`}
                            className="border-border bg-muted/30 border-t"
                          >
                            <td colSpan={7} className="px-4 py-3">
                              {receiveLines.length > 0 ? (
                                <form
                                  className="space-y-3"
                                  onSubmit={(e) => {
                                    e.preventDefault();
                                    receiveOrder.mutate(
                                      {
                                        orderId: order.id,
                                        payload: {
                                          lines: receiveLines.map((line) => ({
                                            order_line_id: line.order_line_id,
                                            quantity_received: line.quantity_received,
                                            quantity_accepted:
                                              line.quantity_accepted || line.quantity_received,
                                          })),
                                          reference: receiveForm.reference,
                                        },
                                      },
                                      { onSuccess: () => setReceivingFor(null) },
                                    );
                                  }}
                                >
                                  <p className="text-muted-foreground text-xs">
                                    Per-line delivery — only lines with a remaining quantity are
                                    shown. Set received/accepted per line.
                                  </p>
                                  <div className="space-y-2">
                                    {receiveLines.map((line, index) => (
                                      <div
                                        key={line.order_line_id}
                                        className="flex flex-wrap items-end gap-2"
                                      >
                                        <div className="min-w-[180px] flex-1">
                                          <p className="text-sm font-medium">
                                            {index + 1}. {line.description}
                                          </p>
                                          <p className="text-muted-foreground text-xs">
                                            {line.remaining_quantity} remaining
                                          </p>
                                        </div>
                                        <div className="w-32 space-y-1">
                                          <Label className="text-xs">Qty received *</Label>
                                          <Input
                                            type="number"
                                            min="0.01"
                                            step="0.01"
                                            required
                                            value={line.quantity_received}
                                            onChange={(e) =>
                                              setReceiveLines((prev) =>
                                                prev.map((row, i) =>
                                                  i === index
                                                    ? { ...row, quantity_received: e.target.value }
                                                    : row,
                                                ),
                                              )
                                            }
                                          />
                                        </div>
                                        <div className="w-32 space-y-1">
                                          <Label className="text-xs">Qty accepted</Label>
                                          <Input
                                            type="number"
                                            min="0"
                                            step="0.01"
                                            value={line.quantity_accepted}
                                            onChange={(e) =>
                                              setReceiveLines((prev) =>
                                                prev.map((row, i) =>
                                                  i === index
                                                    ? { ...row, quantity_accepted: e.target.value }
                                                    : row,
                                                ),
                                              )
                                            }
                                          />
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                  <div className="flex flex-wrap items-end gap-3">
                                    <div className="space-y-1.5">
                                      <Label>Delivery note ref</Label>
                                      <Input
                                        value={receiveForm.reference}
                                        onChange={(e) =>
                                          setReceiveForm({
                                            ...receiveForm,
                                            reference: e.target.value,
                                          })
                                        }
                                        placeholder="DLV-…"
                                      />
                                    </div>
                                    <Button
                                      type="submit"
                                      size="sm"
                                      disabled={receiveOrder.isPending}
                                    >
                                      {receiveOrder.isPending ? "Recording…" : "Record receipt"}
                                    </Button>
                                    <Button
                                      type="button"
                                      size="sm"
                                      variant="outline"
                                      onClick={() => setReceivingFor(null)}
                                    >
                                      Close
                                    </Button>
                                  </div>
                                </form>
                              ) : (
                                <form
                                  className="flex flex-wrap items-end gap-3"
                                  onSubmit={(e) => {
                                    e.preventDefault();
                                    receiveOrder.mutate(
                                      {
                                        orderId: order.id,
                                        payload: {
                                          quantity_received: receiveForm.quantity_received,
                                          quantity_accepted:
                                            receiveForm.quantity_accepted ||
                                            receiveForm.quantity_received,
                                          reference: receiveForm.reference,
                                        },
                                      },
                                      { onSuccess: () => setReceivingFor(null) },
                                    );
                                  }}
                                >
                                  <div className="space-y-1.5">
                                    <Label>Qty received *</Label>
                                    <Input
                                      type="number"
                                      min="0.01"
                                      step="0.01"
                                      required
                                      value={receiveForm.quantity_received}
                                      onChange={(e) =>
                                        setReceiveForm({
                                          ...receiveForm,
                                          quantity_received: e.target.value,
                                        })
                                      }
                                    />
                                  </div>
                                  <div className="space-y-1.5">
                                    <Label>Qty accepted</Label>
                                    <Input
                                      type="number"
                                      min="0"
                                      step="0.01"
                                      value={receiveForm.quantity_accepted}
                                      onChange={(e) =>
                                        setReceiveForm({
                                          ...receiveForm,
                                          quantity_accepted: e.target.value,
                                        })
                                      }
                                    />
                                  </div>
                                  <div className="space-y-1.5">
                                    <Label>Delivery note ref</Label>
                                    <Input
                                      value={receiveForm.reference}
                                      onChange={(e) =>
                                        setReceiveForm({
                                          ...receiveForm,
                                          reference: e.target.value,
                                        })
                                      }
                                      placeholder="DLV-…"
                                    />
                                  </div>
                                  <Button type="submit" size="sm" disabled={receiveOrder.isPending}>
                                    {receiveOrder.isPending ? "Recording…" : "Record receipt"}
                                  </Button>
                                  <Button
                                    type="button"
                                    size="sm"
                                    variant="outline"
                                    onClick={() => setReceivingFor(null)}
                                  >
                                    Close
                                  </Button>
                                </form>
                              )}
                            </td>
                          </tr>
                        ) : null}
                      </Fragment>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="border-border bg-card overflow-hidden rounded-xl border">
            <div className="border-border border-b p-4">
              <h2 className="font-display font-semibold">Goods receipts (GRN)</h2>
            </div>
            {receipts.isLoading ? (
              <div className="p-4">
                <Skeleton className="h-24 w-full" />
              </div>
            ) : (receipts.data ?? []).length === 0 ? (
              <div className="p-4">
                <EmptyState
                  title="No receipts yet"
                  description="Receive goods against a purchase order to create a GRN and stock inventory."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                    <tr>
                      <th className="px-4 py-2.5">Receipt</th>
                      <th className="px-4 py-2.5">Order</th>
                      <th className="px-4 py-2.5">Received / accepted</th>
                      <th className="px-4 py-2.5">Reference</th>
                      <th className="px-4 py-2.5">Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(receipts.data ?? []).slice(0, 20).map((receipt) => (
                      <tr key={receipt.id} className="border-border border-t">
                        <td className="px-4 py-3 font-medium">{receipt.receipt_no}</td>
                        <td className="px-4 py-3">{receipt.order_no}</td>
                        <td className="px-4 py-3">
                          {receipt.quantity_received} / {receipt.quantity_accepted}
                          {receipt.lines?.length ? (
                            <ul className="text-muted-foreground mt-1 space-y-0.5 text-xs">
                              {receipt.lines.map((line) => (
                                <li key={line.id}>
                                  {line.line_no}. {line.item_name || `Line ${line.line_no}`} ·{" "}
                                  {line.quantity_received} received / {line.quantity_accepted}{" "}
                                  accepted
                                </li>
                              ))}
                            </ul>
                          ) : null}
                        </td>
                        <td className="px-4 py-3">{receipt.reference || "—"}</td>
                        <td className="px-4 py-3">
                          {receipt.received_at
                            ? new Date(receipt.received_at).toLocaleDateString()
                            : "—"}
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
