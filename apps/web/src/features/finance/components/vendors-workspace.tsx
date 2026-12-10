"use client";

import { useState } from "react";
import { Plus, Truck } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  useApproveBill,
  useBills,
  useCreateBill,
  useCreateVendor,
  usePayBill,
  useVendors,
} from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
} from "@/features/finance/components/finance-ui";

function dateOffset(days: number): string {
  const date = new Date();
  date.setDate(date.getDate() + days);
  return date.toISOString().slice(0, 10);
}

function NewVendorDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const createVendor = useCreateVendor();
  const [form, setForm] = useState({ name: "", email: "", phone: "", address: "", tax_id: "" });

  function submit() {
    createVendor.mutate(form, {
      onSuccess: () => {
        onOpenChange(false);
        setForm({ name: "", email: "", phone: "", address: "", tax_id: "" });
      },
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add vendor</DialogTitle>
          <DialogDescription>
            Vendors are used to raise bills and manage payables.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Name</Label>
            <Input
              value={form.name}
              onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Email</Label>
              <Input
                type="email"
                value={form.email}
                onChange={(event) => setForm((prev) => ({ ...prev, email: event.target.value }))}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Phone</Label>
              <Input
                value={form.phone}
                onChange={(event) => setForm((prev) => ({ ...prev, phone: event.target.value }))}
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>Tax ID</Label>
            <Input
              value={form.tax_id}
              onChange={(event) => setForm((prev) => ({ ...prev, tax_id: event.target.value }))}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Address</Label>
            <Input
              value={form.address}
              onChange={(event) => setForm((prev) => ({ ...prev, address: event.target.value }))}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={!form.name || createVendor.isPending}>
            {createVendor.isPending ? "Saving…" : "Add vendor"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function NewBillDialog({
  open,
  onOpenChange,
  vendors,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  vendors: { id: string; name: string }[];
}) {
  const createBill = useCreateBill();
  const [form, setForm] = useState({
    vendor_id: vendors[0]?.id ?? "",
    subtotal: "",
    tax_amount: "",
    issue_date: new Date().toISOString().slice(0, 10),
    due_date: dateOffset(30),
    notes: "",
  });

  function submit() {
    const subtotal = Number(form.subtotal || 0);
    const tax = Number(form.tax_amount || 0);
    createBill.mutate(
      {
        vendor_id: form.vendor_id,
        subtotal: form.subtotal || "0",
        tax_amount: form.tax_amount || "0",
        total: String(subtotal + tax),
        issue_date: form.issue_date,
        due_date: form.due_date,
        notes: form.notes,
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          setForm((prev) => ({ ...prev, subtotal: "", tax_amount: "", notes: "" }));
        },
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New vendor bill</DialogTitle>
          <DialogDescription>
            Bills start as drafts and must be approved before they can be paid.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Vendor</Label>
            <select
              className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
              value={form.vendor_id}
              onChange={(event) => setForm((prev) => ({ ...prev, vendor_id: event.target.value }))}
            >
              {vendors.map((vendor) => (
                <option key={vendor.id} value={vendor.id}>
                  {vendor.name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Subtotal</Label>
              <Input
                type="number"
                min="0"
                step="0.01"
                value={form.subtotal}
                onChange={(event) => setForm((prev) => ({ ...prev, subtotal: event.target.value }))}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Tax</Label>
              <Input
                type="number"
                min="0"
                step="0.01"
                value={form.tax_amount}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, tax_amount: event.target.value }))
                }
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Issue date</Label>
              <Input
                type="date"
                value={form.issue_date}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, issue_date: event.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>Due date</Label>
              <Input
                type="date"
                value={form.due_date}
                onChange={(event) => setForm((prev) => ({ ...prev, due_date: event.target.value }))}
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>Notes</Label>
            <Input
              value={form.notes}
              onChange={(event) => setForm((prev) => ({ ...prev, notes: event.target.value }))}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={!form.vendor_id || createBill.isPending}>
            {createBill.isPending ? "Creating…" : "Create bill"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function PayBillDialog({
  billId,
  balance,
  open,
  onOpenChange,
}: {
  billId: string;
  balance: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const payBill = usePayBill();
  const [amount, setAmount] = useState(balance);
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Pay bill</DialogTitle>
          <DialogDescription>
            Payment reduces cash and settles the vendor balance.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-1.5">
          <Label>Amount</Label>
          <Input
            type="number"
            min="0"
            step="0.01"
            value={amount}
            onChange={(event) => setAmount(event.target.value)}
          />
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            onClick={() =>
              payBill.mutate(
                {
                  billId,
                  payload: {
                    amount,
                    paid_on: new Date().toISOString().slice(0, 10),
                    method: "bank_transfer",
                  },
                },
                { onSuccess: () => onOpenChange(false) },
              )
            }
            disabled={!amount || payBill.isPending}
          >
            {payBill.isPending ? "Paying…" : "Record payment"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function VendorsTab() {
  const { data, isLoading, isError, error } = useVendors();
  const [open, setOpen] = useState(false);

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button onClick={() => setOpen(true)}>
          <Plus className="mr-2 h-4 w-4" /> Add vendor
        </Button>
      </div>
      {isError ? (
        <ErrorState message={error instanceof Error ? error.message : "Unable to load vendors."} />
      ) : isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : (data ?? []).length === 0 ? (
        <EmptyState title="No vendors" description="Add a vendor to start managing payables." />
      ) : (
        <div className="border-border overflow-hidden rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Email</TableHead>
                <TableHead>Phone</TableHead>
                <TableHead>Tax ID</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data!.map((vendor) => (
                <TableRow key={vendor.id}>
                  <TableCell className="font-medium">{vendor.name}</TableCell>
                  <TableCell>{vendor.email || "—"}</TableCell>
                  <TableCell>{vendor.phone || "—"}</TableCell>
                  <TableCell>{vendor.tax_id || "—"}</TableCell>
                  <TableCell>
                    <StatusPill status={vendor.status} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <NewVendorDialog open={open} onOpenChange={setOpen} />
    </div>
  );
}

function BillsTab() {
  const { data, isLoading, isError, error } = useBills();
  const vendors = useVendors();
  const approveBill = useApproveBill();
  const [open, setOpen] = useState(false);
  const [payFor, setPayFor] = useState<{ id: string; balance: string } | null>(null);

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button onClick={() => setOpen(true)} disabled={!vendors.data || vendors.data.length === 0}>
          <Plus className="mr-2 h-4 w-4" /> New bill
        </Button>
      </div>
      {isError ? (
        <ErrorState message={error instanceof Error ? error.message : "Unable to load bills."} />
      ) : isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : (data ?? []).length === 0 ? (
        <EmptyState
          title="No bills"
          description="Create a vendor bill to track accounts payable."
        />
      ) : (
        <div className="border-border overflow-hidden rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Number</TableHead>
                <TableHead>Vendor</TableHead>
                <TableHead>Due</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Total</TableHead>
                <TableHead className="text-right">Balance</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data!.map((bill) => (
                <TableRow key={bill.id}>
                  <TableCell className="font-medium">{bill.number}</TableCell>
                  <TableCell>{bill.vendor_name || "—"}</TableCell>
                  <TableCell>{bill.due_date}</TableCell>
                  <TableCell>
                    <StatusPill status={bill.status} />
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {formatMoney(bill.total, bill.currency)}
                  </TableCell>
                  <TableCell className="text-right font-medium tabular-nums">
                    {formatMoney(bill.balance_due, bill.currency)}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      {bill.status === "draft" ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => approveBill.mutate(bill.id)}
                          disabled={approveBill.isPending}
                        >
                          Approve
                        </Button>
                      ) : null}
                      {Number(bill.balance_due) > 0 && bill.status !== "draft" ? (
                        <Button
                          size="sm"
                          onClick={() => setPayFor({ id: bill.id, balance: bill.balance_due })}
                        >
                          Pay
                        </Button>
                      ) : null}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <NewBillDialog
        open={open}
        onOpenChange={setOpen}
        vendors={(vendors.data ?? []).map((vendor) => ({ id: vendor.id, name: vendor.name }))}
      />
      {payFor ? (
        <PayBillDialog
          billId={payFor.id}
          balance={payFor.balance}
          open={Boolean(payFor)}
          onOpenChange={(next) => {
            if (!next) setPayFor(null);
          }}
        />
      ) : null}
    </div>
  );
}

export function VendorsWorkspace() {
  const bills = useBills();
  const vendors = useVendors();
  const payable = (bills.data ?? []).reduce((sum, bill) => sum + Number(bill.balance_due), 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Vendors & Bills"
        description="Manage supplier records, approval-gated vendor bills, and payables."
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Vendors" value={vendors.data?.length ?? 0} icon={Truck} />
        <KpiCard label="Bills" value={bills.data?.length ?? 0} />
        <KpiCard label="Payables" value={formatMoney(payable)} tone="warning" />
      </div>
      <Tabs defaultValue="bills">
        <TabsList className="mb-4">
          <TabsTrigger value="bills">Bills</TabsTrigger>
          <TabsTrigger value="vendors">Vendors</TabsTrigger>
        </TabsList>
        <TabsContent value="bills">
          <BillsTab />
        </TabsContent>
        <TabsContent value="vendors">
          <VendorsTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}
