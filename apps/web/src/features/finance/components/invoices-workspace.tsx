"use client";

import { useState } from "react";
import { Plus, Receipt, Send, Wallet } from "lucide-react";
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
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  useAddInvoicePayment,
  useCreateInvoice,
  useInvoices,
  useSendInvoice,
} from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";
import { PAYMENT_METHODS } from "@/features/finance/types";

function today(offsetDays = 14): string {
  const date = new Date();
  date.setDate(date.getDate() + offsetDays);
  return date.toISOString().slice(0, 10);
}

type LineItem = { description: string; quantity: string; unit_price: string; tax_rate: string };

const emptyLine: LineItem = { description: "", quantity: "1", unit_price: "", tax_rate: "0" };

function NewInvoiceDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const createInvoice = useCreateInvoice();
  const [form, setForm] = useState({
    client_name: "",
    issue_date: new Date().toISOString().slice(0, 10),
    due_date: today(),
    notes: "",
  });
  const [lines, setLines] = useState<LineItem[]>([{ ...emptyLine }]);

  function updateLine(index: number, key: keyof LineItem, value: string) {
    setLines((prev) => prev.map((line, i) => (i === index ? { ...line, [key]: value } : line)));
  }

  function submit() {
    const items = lines
      .filter((line) => line.description && line.unit_price)
      .map((line) => ({
        description: line.description,
        quantity: line.quantity || "1",
        unit_price: line.unit_price,
        tax_rate: line.tax_rate || "0",
      }));
    if (items.length === 0) return;
    createInvoice.mutate(
      {
        client_name: form.client_name,
        issue_date: form.issue_date,
        due_date: form.due_date,
        notes: form.notes,
        items,
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          setForm((prev) => ({ ...prev, client_name: "", notes: "" }));
          setLines([{ ...emptyLine }]);
        },
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>New invoice</DialogTitle>
          <DialogDescription>
            Invoices are raised against the client ledger and never auto-post as income without
            payment.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1.5 sm:col-span-1">
              <Label>Client</Label>
              <Input
                value={form.client_name}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, client_name: event.target.value }))
                }
                placeholder="Client name"
              />
            </div>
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
          <div className="space-y-2">
            <Label>Line items</Label>
            {lines.map((line, index) => (
              <div key={index} className="grid grid-cols-12 gap-2">
                <Input
                  className="col-span-5"
                  placeholder="Description"
                  value={line.description}
                  onChange={(event) => updateLine(index, "description", event.target.value)}
                />
                <Input
                  className="col-span-2"
                  type="number"
                  min="0"
                  step="0.01"
                  placeholder="Qty"
                  value={line.quantity}
                  onChange={(event) => updateLine(index, "quantity", event.target.value)}
                />
                <Input
                  className="col-span-3"
                  type="number"
                  min="0"
                  step="0.01"
                  placeholder="Unit price"
                  value={line.unit_price}
                  onChange={(event) => updateLine(index, "unit_price", event.target.value)}
                />
                <Input
                  className="col-span-2"
                  type="number"
                  min="0"
                  step="0.01"
                  placeholder="Tax %"
                  value={line.tax_rate}
                  onChange={(event) => updateLine(index, "tax_rate", event.target.value)}
                />
              </div>
            ))}
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setLines((prev) => [...prev, { ...emptyLine }])}
            >
              <Plus className="mr-2 h-4 w-4" /> Add line
            </Button>
          </div>
          <div className="space-y-1.5">
            <Label>Notes</Label>
            <Input
              value={form.notes}
              onChange={(event) => setForm((prev) => ({ ...prev, notes: event.target.value }))}
              placeholder="Optional"
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={createInvoice.isPending}>
            {createInvoice.isPending ? "Creating…" : "Create invoice"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function PayInvoiceDialog({
  invoiceId,
  balance,
  open,
  onOpenChange,
}: {
  invoiceId: string;
  balance: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const addPayment = useAddInvoicePayment();
  const [form, setForm] = useState({
    amount: balance,
    method: "bank_transfer",
    reference: "",
    received_on: new Date().toISOString().slice(0, 10),
  });

  function submit() {
    addPayment.mutate(
      {
        invoiceId,
        payload: {
          amount: form.amount,
          method: form.method,
          reference: form.reference,
          received_on: form.received_on,
        },
      },
      { onSuccess: () => onOpenChange(false) },
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Record payment</DialogTitle>
          <DialogDescription>
            Recording a payment posts to cash and reduces the invoice balance.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Amount</Label>
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.amount}
              onChange={(event) => setForm((prev) => ({ ...prev, amount: event.target.value }))}
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Method</Label>
              <Select
                value={form.method}
                onChange={(event) => setForm((prev) => ({ ...prev, method: event.target.value }))}
              >
                {PAYMENT_METHODS.map((method) => (
                  <option key={method} value={method}>
                    {humanize(method)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Date</Label>
              <Input
                type="date"
                value={form.received_on}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, received_on: event.target.value }))
                }
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>Reference</Label>
            <Input
              value={form.reference}
              onChange={(event) => setForm((prev) => ({ ...prev, reference: event.target.value }))}
              placeholder="Optional"
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={!form.amount || addPayment.isPending}>
            {addPayment.isPending ? "Recording…" : "Record payment"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function InvoicesWorkspace() {
  const { data, isLoading, isError, error } = useInvoices();
  const sendInvoice = useSendInvoice();
  const [open, setOpen] = useState(false);
  const [payFor, setPayFor] = useState<{ id: string; balance: string } | null>(null);

  const invoices = data ?? [];
  const totalDue = invoices.reduce((sum, inv) => sum + Number(inv.balance_due), 0);
  const overdue = invoices.filter(
    (inv) => Number(inv.balance_due) > 0 && new Date(inv.due_date) < new Date(),
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Invoices"
        description="Issue client invoices, track receivables, and record payments against the ledger."
        actions={
          <Button onClick={() => setOpen(true)}>
            <Plus className="mr-2 h-4 w-4" /> New invoice
          </Button>
        }
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Invoices" value={invoices.length} icon={Receipt} />
        <KpiCard label="Outstanding" value={formatMoney(totalDue)} icon={Wallet} tone="warning" />
        <KpiCard
          label="Overdue"
          value={overdue.length}
          icon={Send}
          tone={overdue.length > 0 ? "negative" : "default"}
        />
      </div>

      {isError ? (
        <ErrorState message={error instanceof Error ? error.message : "Unable to load invoices."} />
      ) : isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : invoices.length === 0 ? (
        <EmptyState
          title="No invoices yet"
          description="Create an invoice to start tracking receivables."
          action={
            <Button onClick={() => setOpen(true)}>
              <Plus className="mr-2 h-4 w-4" /> New invoice
            </Button>
          }
        />
      ) : (
        <div className="border-border overflow-hidden rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Number</TableHead>
                <TableHead>Client</TableHead>
                <TableHead>Due</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Total</TableHead>
                <TableHead className="text-right">Balance</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {invoices.map((invoice) => (
                <TableRow key={invoice.id}>
                  <TableCell className="font-medium">{invoice.number}</TableCell>
                  <TableCell>{invoice.contact_name || invoice.client_name || "—"}</TableCell>
                  <TableCell>{invoice.due_date}</TableCell>
                  <TableCell>
                    <StatusPill status={invoice.status} />
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {formatMoney(invoice.total, invoice.currency)}
                  </TableCell>
                  <TableCell className="text-right font-medium tabular-nums">
                    {formatMoney(invoice.balance_due, invoice.currency)}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      {invoice.status === "draft" ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => sendInvoice.mutate(invoice.id)}
                          disabled={sendInvoice.isPending}
                        >
                          Send
                        </Button>
                      ) : null}
                      {Number(invoice.balance_due) > 0 ? (
                        <Button
                          size="sm"
                          onClick={() =>
                            setPayFor({ id: invoice.id, balance: invoice.balance_due })
                          }
                        >
                          Payment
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

      <NewInvoiceDialog open={open} onOpenChange={setOpen} />
      {payFor ? (
        <PayInvoiceDialog
          invoiceId={payFor.id}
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
