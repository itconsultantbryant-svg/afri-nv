"use client";

import { useState, type FormEvent } from "react";
import {
  Building2,
  FileSignature,
  Goal,
  KeyRound,
  PackageCheck,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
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
  useAssets,
  useContracts,
  useCreateAsset,
  useCreateContract,
  useCreateDepartment,
  useCreateLicense,
  useCreateObjective,
  useDeleteAsset,
  useDeleteContract,
  useDeleteDepartment,
  useDeleteLicense,
  useDeleteObjective,
  useDepartments,
  useLicenses,
  useObjectives,
  useOperationsSummary,
  useUpdateAsset,
  useUpdateContract,
  useUpdateDepartment,
  useUpdateLicense,
  useUpdateObjective,
} from "@/features/operations/hooks";

const ASSET_STATUSES = ["active", "in_maintenance", "retired", "lost"];
const LICENSE_STATUSES = ["active", "expiring", "expired", "cancelled"];
const CONTRACT_STATUSES = ["draft", "active", "renewal_due", "expired", "terminated"];
const CONTRACT_TYPES = ["vendor", "customer", "employment", "lease", "partnership", "other"];
const OBJECTIVE_STATUSES = ["not_started", "on_track", "at_risk", "behind", "achieved"];

function FormShell({
  title,
  onClose,
  onSubmit,
  pending,
  children,
}: {
  title: string;
  onClose: () => void;
  onSubmit: (event: FormEvent) => void;
  pending: boolean;
  children: React.ReactNode;
}) {
  return (
    <form onSubmit={onSubmit} className="border-border bg-card space-y-4 rounded-xl border p-5">
      <div className="flex items-center justify-between">
        <h2 className="font-display font-semibold">{title}</h2>
        <Button type="button" variant="ghost" size="icon" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </div>
      <div className="grid gap-4 md:grid-cols-4">{children}</div>
      <Button type="submit" disabled={pending}>
        {pending ? "Saving…" : "Save"}
      </Button>
    </form>
  );
}

function TableSkeleton() {
  return (
    <div className="p-4">
      <Skeleton className="h-32 w-full" />
    </div>
  );
}

function DepartmentsSection() {
  const query = useDepartments();
  const create = useCreateDepartment();
  const update = useUpdateDepartment();
  const remove = useDeleteDepartment();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    name: "",
    code: "",
    manager_name: "",
    cost_center: "",
    status: "active",
    description: "",
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate(form, {
      onSuccess: () => {
        setForm({
          name: "",
          code: "",
          manager_name: "",
          cost_center: "",
          status: "active",
          description: "",
        });
        setShowForm(false);
      },
    });
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-muted-foreground text-sm">
          Organization chart, cost centers, and owning managers.
        </p>
        <Button size="sm" onClick={() => setShowForm((value) => !value)}>
          <Plus className="mr-1.5 h-4 w-4" /> New department
        </Button>
      </div>
      {showForm ? (
        <FormShell
          title="New department"
          onClose={() => setShowForm(false)}
          onSubmit={submit}
          pending={create.isPending}
        >
          <div className="space-y-1.5 md:col-span-2">
            <Label>Name *</Label>
            <Input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Code</Label>
            <Input
              placeholder="OPS"
              value={form.code}
              onChange={(e) => setForm({ ...form, code: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Status</Label>
            <Select
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label>Manager</Label>
            <Input
              value={form.manager_name}
              onChange={(e) => setForm({ ...form, manager_name: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Cost center</Label>
            <Input
              value={form.cost_center}
              onChange={(e) => setForm({ ...form, cost_center: e.target.value })}
            />
          </div>
          <div className="space-y-1.5 md:col-span-4">
            <Label>Description</Label>
            <Textarea
              className="min-h-[56px]"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
        </FormShell>
      ) : null}
      <div className="border-border bg-card overflow-hidden rounded-xl border">
        {query.isLoading ? (
          <TableSkeleton />
        ) : (query.data ?? []).length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No departments yet"
              description="Create departments to assign owners and cost centers."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                <tr>
                  <th className="px-4 py-2.5">Department</th>
                  <th className="px-4 py-2.5">Code</th>
                  <th className="px-4 py-2.5">Manager</th>
                  <th className="px-4 py-2.5">Cost center</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(query.data ?? []).map((item) => (
                  <tr key={item.id} className="border-border border-t">
                    <td className="px-4 py-3">
                      <p className="font-medium">{item.name}</p>
                      <p className="text-muted-foreground text-xs">{item.description || "—"}</p>
                    </td>
                    <td className="px-4 py-3">{item.code || "—"}</td>
                    <td className="px-4 py-3">{item.manager_name || "—"}</td>
                    <td className="px-4 py-3">{item.cost_center || "—"}</td>
                    <td className="px-4 py-3">
                      <Select
                        className="h-8 w-32 text-xs"
                        value={item.status}
                        onChange={(e) =>
                          update.mutate({ id: item.id, payload: { status: e.target.value } })
                        }
                      >
                        <option value="active">Active</option>
                        <option value="inactive">Inactive</option>
                      </Select>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={`Delete ${item.name}`}
                        onClick={() => remove.mutate(item.id)}
                        disabled={remove.isPending}
                      >
                        <Trash2 className="text-muted-foreground h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function AssetsSection() {
  const query = useAssets();
  const create = useCreateAsset();
  const update = useUpdateAsset();
  const remove = useDeleteAsset();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    name: "",
    asset_tag: "",
    category: "equipment",
    status: "active",
    location: "",
    assigned_to_name: "",
    purchase_cost: "",
    current_value: "",
    serial_number: "",
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate(
      {
        ...form,
        purchase_cost: form.purchase_cost || "0",
        current_value: form.current_value || "0",
        asset_tag: form.asset_tag.trim(),
      },
      {
        onSuccess: () => {
          setForm({
            name: "",
            asset_tag: "",
            category: "equipment",
            status: "active",
            location: "",
            assigned_to_name: "",
            purchase_cost: "",
            current_value: "",
            serial_number: "",
          });
          setShowForm(false);
        },
      },
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-muted-foreground text-sm">
          Track equipment, vehicles, and property with values and warranty dates.
        </p>
        <Button size="sm" onClick={() => setShowForm((value) => !value)}>
          <Plus className="mr-1.5 h-4 w-4" /> New asset
        </Button>
      </div>
      {showForm ? (
        <FormShell
          title="New asset"
          onClose={() => setShowForm(false)}
          onSubmit={submit}
          pending={create.isPending}
        >
          <div className="space-y-1.5 md:col-span-2">
            <Label>Name *</Label>
            <Input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Asset tag</Label>
            <Input
              placeholder="Auto-generated if blank"
              value={form.asset_tag}
              onChange={(e) => setForm({ ...form, asset_tag: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Category</Label>
            <Input
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Location</Label>
            <Input
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Assigned to</Label>
            <Input
              value={form.assigned_to_name}
              onChange={(e) => setForm({ ...form, assigned_to_name: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Purchase cost (USD)</Label>
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.purchase_cost}
              onChange={(e) => setForm({ ...form, purchase_cost: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Current value (USD)</Label>
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.current_value}
              onChange={(e) => setForm({ ...form, current_value: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Serial number</Label>
            <Input
              value={form.serial_number}
              onChange={(e) => setForm({ ...form, serial_number: e.target.value })}
            />
          </div>
        </FormShell>
      ) : null}
      <div className="border-border bg-card overflow-hidden rounded-xl border">
        {query.isLoading ? (
          <TableSkeleton />
        ) : (query.data ?? []).length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No assets recorded"
              description="Add equipment, vehicles, or property to track their value and status."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                <tr>
                  <th className="px-4 py-2.5">Asset</th>
                  <th className="px-4 py-2.5">Category</th>
                  <th className="px-4 py-2.5">Assigned to</th>
                  <th className="px-4 py-2.5 text-right">Current value</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(query.data ?? []).map((item) => (
                  <tr key={item.id} className="border-border border-t">
                    <td className="px-4 py-3">
                      <p className="font-medium">{item.name}</p>
                      <p className="text-muted-foreground text-xs">
                        {item.asset_tag} · {item.location || "No location"}
                      </p>
                    </td>
                    <td className="px-4 py-3">{humanize(item.category)}</td>
                    <td className="px-4 py-3">{item.assigned_to_name || "—"}</td>
                    <td className="px-4 py-3 text-right tabular-nums">
                      {formatMoney(item.current_value, item.currency)}
                    </td>
                    <td className="px-4 py-3">
                      <Select
                        className="h-8 w-36 text-xs"
                        value={item.status}
                        onChange={(e) =>
                          update.mutate({ id: item.id, payload: { status: e.target.value } })
                        }
                      >
                        {ASSET_STATUSES.map((status) => (
                          <option key={status} value={status}>
                            {humanize(status)}
                          </option>
                        ))}
                      </Select>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={`Delete ${item.name}`}
                        onClick={() => remove.mutate(item.id)}
                        disabled={remove.isPending}
                      >
                        <Trash2 className="text-muted-foreground h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function LicensesSection() {
  const query = useLicenses();
  const create = useCreateLicense();
  const update = useUpdateLicense();
  const remove = useDeleteLicense();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    name: "",
    vendor: "",
    seats_total: "1",
    seats_used: "0",
    cost: "",
    billing_cycle: "monthly",
    renewal_date: "",
    owner_name: "",
    status: "active",
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate(
      {
        ...form,
        seats_total: Number(form.seats_total || 0),
        seats_used: Number(form.seats_used || 0),
        cost: form.cost || "0",
        renewal_date: form.renewal_date || null,
      },
      {
        onSuccess: () => {
          setForm({
            name: "",
            vendor: "",
            seats_total: "1",
            seats_used: "0",
            cost: "",
            billing_cycle: "monthly",
            renewal_date: "",
            owner_name: "",
            status: "active",
          });
          setShowForm(false);
        },
      },
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-muted-foreground text-sm">
          SaaS subscriptions, seat usage, renewal dates, and costs.
        </p>
        <Button size="sm" onClick={() => setShowForm((value) => !value)}>
          <Plus className="mr-1.5 h-4 w-4" /> New license
        </Button>
      </div>
      {showForm ? (
        <FormShell
          title="New software license"
          onClose={() => setShowForm(false)}
          onSubmit={submit}
          pending={create.isPending}
        >
          <div className="space-y-1.5 md:col-span-2">
            <Label>Name *</Label>
            <Input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Vendor</Label>
            <Input
              value={form.vendor}
              onChange={(e) => setForm({ ...form, vendor: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Billing cycle</Label>
            <Select
              value={form.billing_cycle}
              onChange={(e) => setForm({ ...form, billing_cycle: e.target.value })}
            >
              <option value="monthly">Monthly</option>
              <option value="annual">Annual</option>
              <option value="one_time">One-time</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label>Seats total</Label>
            <Input
              type="number"
              min="0"
              value={form.seats_total}
              onChange={(e) => setForm({ ...form, seats_total: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Seats used</Label>
            <Input
              type="number"
              min="0"
              value={form.seats_used}
              onChange={(e) => setForm({ ...form, seats_used: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Cost (USD)</Label>
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.cost}
              onChange={(e) => setForm({ ...form, cost: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Renewal date</Label>
            <Input
              type="date"
              value={form.renewal_date}
              onChange={(e) => setForm({ ...form, renewal_date: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Owner</Label>
            <Input
              value={form.owner_name}
              onChange={(e) => setForm({ ...form, owner_name: e.target.value })}
            />
          </div>
        </FormShell>
      ) : null}
      <div className="border-border bg-card overflow-hidden rounded-xl border">
        {query.isLoading ? (
          <TableSkeleton />
        ) : (query.data ?? []).length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No software licenses"
              description="Track SaaS subscriptions and renewal dates to avoid lapses."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                <tr>
                  <th className="px-4 py-2.5">License</th>
                  <th className="px-4 py-2.5">Seats</th>
                  <th className="px-4 py-2.5 text-right">Cost</th>
                  <th className="px-4 py-2.5">Renewal</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(query.data ?? []).map((item) => (
                  <tr key={item.id} className="border-border border-t">
                    <td className="px-4 py-3">
                      <p className="font-medium">{item.name}</p>
                      <p className="text-muted-foreground text-xs">
                        {item.vendor || "—"} · {humanize(item.billing_cycle)}
                      </p>
                    </td>
                    <td className="px-4 py-3 tabular-nums">
                      {item.seats_used}/{item.seats_total}
                    </td>
                    <td className="px-4 py-3 text-right tabular-nums">
                      {formatMoney(item.cost, item.currency)}
                    </td>
                    <td className="px-4 py-3">{item.renewal_date || "—"}</td>
                    <td className="px-4 py-3">
                      <Select
                        className="h-8 w-32 text-xs"
                        value={item.status}
                        onChange={(e) =>
                          update.mutate({ id: item.id, payload: { status: e.target.value } })
                        }
                      >
                        {LICENSE_STATUSES.map((status) => (
                          <option key={status} value={status}>
                            {humanize(status)}
                          </option>
                        ))}
                      </Select>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={`Delete ${item.name}`}
                        onClick={() => remove.mutate(item.id)}
                        disabled={remove.isPending}
                      >
                        <Trash2 className="text-muted-foreground h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function ContractsSection() {
  const query = useContracts();
  const create = useCreateContract();
  const update = useUpdateContract();
  const remove = useDeleteContract();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    title: "",
    counterparty: "",
    contract_type: "vendor",
    status: "active",
    start_date: "",
    end_date: "",
    value_amount: "",
    owner_name: "",
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate(
      {
        ...form,
        start_date: form.start_date || null,
        end_date: form.end_date || null,
        value_amount: form.value_amount || "0",
      },
      {
        onSuccess: () => {
          setForm({
            title: "",
            counterparty: "",
            contract_type: "vendor",
            status: "active",
            start_date: "",
            end_date: "",
            value_amount: "",
            owner_name: "",
          });
          setShowForm(false);
        },
      },
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-muted-foreground text-sm">
          Vendor, customer, lease, and employment contracts with expiry alerts.
        </p>
        <Button size="sm" onClick={() => setShowForm((value) => !value)}>
          <Plus className="mr-1.5 h-4 w-4" /> New contract
        </Button>
      </div>
      {showForm ? (
        <FormShell
          title="New contract"
          onClose={() => setShowForm(false)}
          onSubmit={submit}
          pending={create.isPending}
        >
          <div className="space-y-1.5 md:col-span-2">
            <Label>Title *</Label>
            <Input
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Counterparty *</Label>
            <Input
              required
              value={form.counterparty}
              onChange={(e) => setForm({ ...form, counterparty: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Type</Label>
            <Select
              value={form.contract_type}
              onChange={(e) => setForm({ ...form, contract_type: e.target.value })}
            >
              {CONTRACT_TYPES.map((type) => (
                <option key={type} value={type}>
                  {humanize(type)}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label>Start date</Label>
            <Input
              type="date"
              value={form.start_date}
              onChange={(e) => setForm({ ...form, start_date: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>End date</Label>
            <Input
              type="date"
              value={form.end_date}
              onChange={(e) => setForm({ ...form, end_date: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Value (USD)</Label>
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.value_amount}
              onChange={(e) => setForm({ ...form, value_amount: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Owner</Label>
            <Input
              value={form.owner_name}
              onChange={(e) => setForm({ ...form, owner_name: e.target.value })}
            />
          </div>
        </FormShell>
      ) : null}
      <div className="border-border bg-card overflow-hidden rounded-xl border">
        {query.isLoading ? (
          <TableSkeleton />
        ) : (query.data ?? []).length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No contracts recorded"
              description="Add vendor, customer, or lease agreements to track renewals."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                <tr>
                  <th className="px-4 py-2.5">Contract</th>
                  <th className="px-4 py-2.5">Type</th>
                  <th className="px-4 py-2.5">Term</th>
                  <th className="px-4 py-2.5 text-right">Value</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(query.data ?? []).map((item) => (
                  <tr key={item.id} className="border-border border-t">
                    <td className="px-4 py-3">
                      <p className="font-medium">{item.title}</p>
                      <p className="text-muted-foreground text-xs">{item.counterparty}</p>
                    </td>
                    <td className="px-4 py-3">{humanize(item.contract_type)}</td>
                    <td className="px-4 py-3 text-xs">
                      {item.start_date || "—"} → {item.end_date || "—"}
                    </td>
                    <td className="px-4 py-3 text-right tabular-nums">
                      {formatMoney(item.value_amount, item.currency)}
                    </td>
                    <td className="px-4 py-3">
                      <Select
                        className="h-8 w-36 text-xs"
                        value={item.status}
                        onChange={(e) =>
                          update.mutate({ id: item.id, payload: { status: e.target.value } })
                        }
                      >
                        {CONTRACT_STATUSES.map((status) => (
                          <option key={status} value={status}>
                            {humanize(status)}
                          </option>
                        ))}
                      </Select>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={`Delete ${item.title}`}
                        onClick={() => remove.mutate(item.id)}
                        disabled={remove.isPending}
                      >
                        <Trash2 className="text-muted-foreground h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function ObjectivesSection() {
  const query = useObjectives();
  const create = useCreateObjective();
  const update = useUpdateObjective();
  const remove = useDeleteObjective();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    title: "",
    department: "",
    owner_name: "",
    metric_name: "",
    target_value: "",
    current_value: "",
    progress: "",
    status: "",
    due_date: "",
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    const payload: Record<string, unknown> = {
      title: form.title,
      department: form.department,
      owner_name: form.owner_name,
      metric_name: form.metric_name,
      target_value: form.target_value || "0",
      current_value: form.current_value || "0",
      due_date: form.due_date || null,
    };
    if (form.progress !== "") payload.progress = Number(form.progress);
    if (form.status !== "") payload.status = form.status;
    create.mutate(payload, {
      onSuccess: () => {
        setForm({
          title: "",
          department: "",
          owner_name: "",
          metric_name: "",
          target_value: "",
          current_value: "",
          progress: "",
          status: "",
          due_date: "",
        });
        setShowForm(false);
      },
    });
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-muted-foreground text-sm">
          Department OKRs and operating targets with live progress based on recorded values.
        </p>
        <Button size="sm" onClick={() => setShowForm((value) => !value)}>
          <Plus className="mr-1.5 h-4 w-4" /> New objective
        </Button>
      </div>
      {showForm ? (
        <FormShell
          title="New business objective"
          onClose={() => setShowForm(false)}
          onSubmit={submit}
          pending={create.isPending}
        >
          <div className="space-y-1.5 md:col-span-2">
            <Label>Title *</Label>
            <Input
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Department</Label>
            <Input
              value={form.department}
              onChange={(e) => setForm({ ...form, department: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Owner</Label>
            <Input
              value={form.owner_name}
              onChange={(e) => setForm({ ...form, owner_name: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Metric</Label>
            <Input
              placeholder="e.g. Monthly revenue"
              value={form.metric_name}
              onChange={(e) => setForm({ ...form, metric_name: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Target value</Label>
            <Input
              type="number"
              step="0.01"
              value={form.target_value}
              onChange={(e) => setForm({ ...form, target_value: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Current value</Label>
            <Input
              type="number"
              step="0.01"
              value={form.current_value}
              onChange={(e) => setForm({ ...form, current_value: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Manual progress % (optional)</Label>
            <Input
              type="number"
              min="0"
              max="100"
              value={form.progress}
              onChange={(e) => setForm({ ...form, progress: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Due date</Label>
            <Input
              type="date"
              value={form.due_date}
              onChange={(e) => setForm({ ...form, due_date: e.target.value })}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Status</Label>
            <Select
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              <option value="">Auto from progress</option>
              {OBJECTIVE_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {humanize(status)}
                </option>
              ))}
            </Select>
          </div>
        </FormShell>
      ) : null}
      <div className="border-border bg-card overflow-hidden rounded-xl border">
        {query.isLoading ? (
          <TableSkeleton />
        ) : (query.data ?? []).length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No business objectives"
              description="Define operational goals with targets so progress is tracked automatically."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                <tr>
                  <th className="px-4 py-2.5">Objective</th>
                  <th className="px-4 py-2.5">Department</th>
                  <th className="px-4 py-2.5">Target vs actual</th>
                  <th className="px-4 py-2.5">Progress</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(query.data ?? []).map((item) => (
                  <tr key={item.id} className="border-border border-t">
                    <td className="px-4 py-3">
                      <p className="font-medium">{item.title}</p>
                      <p className="text-muted-foreground text-xs">
                        {item.metric_name || "—"}
                        {item.due_date ? ` · due ${item.due_date}` : ""}
                      </p>
                    </td>
                    <td className="px-4 py-3">{item.department || "—"}</td>
                    <td className="px-4 py-3 text-xs tabular-nums">
                      {item.current_value} / {item.target_value} {item.unit}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="bg-muted h-2 w-20 overflow-hidden rounded-full">
                          <div
                            className="bg-primary h-full"
                            style={{ width: `${Math.min(100, Math.max(0, item.progress))}%` }}
                          />
                        </div>
                        <span className="text-xs tabular-nums">{item.progress}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <StatusPill status={item.status} />
                        <Select
                          className="h-8 w-32 text-xs"
                          value={item.status}
                          onChange={(e) =>
                            update.mutate({
                              id: item.id,
                              payload: { status: e.target.value, progress: item.progress },
                            })
                          }
                        >
                          {OBJECTIVE_STATUSES.map((status) => (
                            <option key={status} value={status}>
                              {humanize(status)}
                            </option>
                          ))}
                        </Select>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={`Delete ${item.title}`}
                        onClick={() => remove.mutate(item.id)}
                        disabled={remove.isPending}
                      >
                        <Trash2 className="text-muted-foreground h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export function OperationsWorkspace() {
  const summary = useOperationsSummary();

  if (summary.isError) {
    return (
      <div>
        <PageHeader
          title="Business Operations"
          description="Departments, assets, software licenses, contracts, and objectives."
        />
        <ErrorState message="Could not load business operations. Check your organization permissions." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Business Operations"
        description="Run the operating backbone: departments, asset register, software licenses, contracts, and business objectives."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summary.isLoading ? (
          Array.from({ length: 4 }).map((_, index) => <Skeleton key={index} className="h-28" />)
        ) : (
          <>
            <KpiCard
              label="Asset value"
              value={formatMoney(summary.data?.asset_value ?? "0", "USD")}
              hint={`${summary.data?.active_assets ?? 0} active of ${summary.data?.assets ?? 0} assets`}
              icon={PackageCheck}
            />
            <KpiCard
              label="License seats used"
              value={`${summary.data?.license_seats_used ?? 0}/${summary.data?.license_seats_total ?? 0}`}
              hint={`${summary.data?.licenses_renewing_30d ?? 0} renewing in 30 days`}
              icon={KeyRound}
            />
            <KpiCard
              label="Active contracts"
              value={summary.data?.active_contracts ?? 0}
              hint={`${summary.data?.contracts_expiring_60d ?? 0} expiring in 60 days`}
              icon={FileSignature}
            />
            <KpiCard
              label="Avg objective progress"
              value={`${summary.data?.average_objective_progress ?? 0}%`}
              hint={`${summary.data?.objectives_at_risk ?? 0} at risk · ${summary.data?.objectives_achieved ?? 0} achieved`}
              icon={Goal}
            />
          </>
        )}
      </div>

      <Tabs defaultValue="departments">
        <TabsList className="mb-4 flex-wrap">
          <TabsTrigger value="departments">Departments</TabsTrigger>
          <TabsTrigger value="assets">Assets</TabsTrigger>
          <TabsTrigger value="licenses">Software licenses</TabsTrigger>
          <TabsTrigger value="contracts">Contracts</TabsTrigger>
          <TabsTrigger value="objectives">Objectives</TabsTrigger>
        </TabsList>
        <TabsContent value="departments">
          <DepartmentsSection />
        </TabsContent>
        <TabsContent value="assets">
          <AssetsSection />
        </TabsContent>
        <TabsContent value="licenses">
          <LicensesSection />
        </TabsContent>
        <TabsContent value="contracts">
          <ContractsSection />
        </TabsContent>
        <TabsContent value="objectives">
          <ObjectivesSection />
        </TabsContent>
      </Tabs>
    </div>
  );
}

export const OPERATIONS_ICON = Building2;
