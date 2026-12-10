"use client";

import { useState } from "react";
import { Coins, Plus } from "lucide-react";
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  useCreatePettyCash,
  useCreateVoucher,
  useDisburseVoucher,
  usePettyCash,
  useVouchers,
} from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
} from "@/features/finance/components/finance-ui";

function NewAccountDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const createPettyCash = useCreatePettyCash();
  const [form, setForm] = useState({ name: "", custodian_name: "", float_amount: "" });
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New petty cash float</DialogTitle>
          <DialogDescription>
            The float is drawn from a cash account and tracked per custodian.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Name</Label>
            <Input
              value={form.name}
              onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
              placeholder="Office petty cash"
            />
          </div>
          <div className="space-y-1.5">
            <Label>Custodian</Label>
            <Input
              value={form.custodian_name}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, custodian_name: event.target.value }))
              }
            />
          </div>
          <div className="space-y-1.5">
            <Label>Float amount</Label>
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.float_amount}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, float_amount: event.target.value }))
              }
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            onClick={() =>
              createPettyCash.mutate(form, {
                onSuccess: () => {
                  onOpenChange(false);
                  setForm({ name: "", custodian_name: "", float_amount: "" });
                },
              })
            }
            disabled={!form.name || !form.float_amount || createPettyCash.isPending}
          >
            {createPettyCash.isPending ? "Creating…" : "Create float"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function NewVoucherDialog({
  open,
  onOpenChange,
  accounts,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  accounts: { id: string; name: string }[];
}) {
  const createVoucher = useCreateVoucher();
  const [form, setForm] = useState({
    account_id: accounts[0]?.id ?? "",
    payee: "",
    purpose: "",
    amount: "",
    issued_on: new Date().toISOString().slice(0, 10),
  });
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New voucher</DialogTitle>
          <DialogDescription>Vouchers require approval before disbursement.</DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Float</Label>
            <select
              className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
              value={form.account_id}
              onChange={(event) => setForm((prev) => ({ ...prev, account_id: event.target.value }))}
            >
              {accounts.map((account) => (
                <option key={account.id} value={account.id}>
                  {account.name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Payee</Label>
              <Input
                value={form.payee}
                onChange={(event) => setForm((prev) => ({ ...prev, payee: event.target.value }))}
              />
            </div>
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
          </div>
          <div className="space-y-1.5">
            <Label>Purpose</Label>
            <Input
              value={form.purpose}
              onChange={(event) => setForm((prev) => ({ ...prev, purpose: event.target.value }))}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Date</Label>
            <Input
              type="date"
              value={form.issued_on}
              onChange={(event) => setForm((prev) => ({ ...prev, issued_on: event.target.value }))}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            onClick={() =>
              createVoucher.mutate(form, {
                onSuccess: () => {
                  onOpenChange(false);
                  setForm((prev) => ({ ...prev, payee: "", purpose: "", amount: "" }));
                },
              })
            }
            disabled={!form.account_id || !form.payee || !form.amount || createVoucher.isPending}
          >
            {createVoucher.isPending ? "Submitting…" : "Submit voucher"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function PettyCashWorkspace() {
  const accounts = usePettyCash();
  const vouchers = useVouchers();
  const disburse = useDisburseVoucher();
  const [accountOpen, setAccountOpen] = useState(false);
  const [voucherOpen, setVoucherOpen] = useState(false);

  const totalBalance = (accounts.data ?? []).reduce(
    (sum, account) => sum + Number(account.balance),
    0,
  );
  const pendingVouchers = (vouchers.data ?? []).filter((voucher) =>
    ["pending", "approved"].includes(voucher.status),
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Petty Cash"
        description="Manage cash floats, vouchers, approvals, and disbursements."
        actions={
          <>
            <Button variant="outline" onClick={() => setAccountOpen(true)}>
              <Plus className="mr-2 h-4 w-4" /> New float
            </Button>
            <Button onClick={() => setVoucherOpen(true)} disabled={!(accounts.data ?? []).length}>
              <Plus className="mr-2 h-4 w-4" /> New voucher
            </Button>
          </>
        }
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Floats" value={accounts.data?.length ?? 0} icon={Coins} />
        <KpiCard label="Cash on hand" value={formatMoney(totalBalance)} />
        <KpiCard label="Pending vouchers" value={pendingVouchers.length} tone="warning" />
      </div>

      {accounts.isError ? (
        <ErrorState
          message={
            accounts.error instanceof Error ? accounts.error.message : "Unable to load petty cash."
          }
        />
      ) : accounts.isLoading ? (
        <Skeleton className="h-40 w-full" />
      ) : (accounts.data ?? []).length === 0 ? (
        <EmptyState
          title="No petty cash floats"
          description="Create a float to start issuing vouchers."
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {accounts.data!.map((account) => (
            <div key={account.id} className="border-border bg-card rounded-xl border p-5">
              <div className="flex items-center justify-between">
                <p className="font-medium">{account.name}</p>
                <StatusPill status={account.status} />
              </div>
              <p className="text-muted-foreground mt-1 text-sm">
                Custodian: {account.custodian_name || "—"}
              </p>
              <div className="mt-3 flex items-end justify-between">
                <div>
                  <p className="text-muted-foreground text-xs">Balance</p>
                  <p className="font-display text-xl font-semibold">
                    {formatMoney(account.balance, account.currency)}
                  </p>
                </div>
                <p className="text-muted-foreground text-xs">
                  Float {formatMoney(account.float_amount, account.currency)}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      <div>
        <h2 className="font-display mb-3 text-lg font-semibold">Vouchers</h2>
        {vouchers.isLoading ? (
          <Skeleton className="h-40 w-full" />
        ) : (vouchers.data ?? []).length === 0 ? (
          <EmptyState
            title="No vouchers"
            description="Submit a voucher to record petty cash spending."
          />
        ) : (
          <div className="border-border overflow-hidden rounded-xl border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Voucher</TableHead>
                  <TableHead>Payee</TableHead>
                  <TableHead>Purpose</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {vouchers.data!.map((voucher) => (
                  <TableRow key={voucher.id}>
                    <TableCell className="font-medium">{voucher.voucher_no}</TableCell>
                    <TableCell>{voucher.payee}</TableCell>
                    <TableCell className="text-muted-foreground max-w-[220px] truncate">
                      {voucher.purpose || "—"}
                    </TableCell>
                    <TableCell>{voucher.issued_on}</TableCell>
                    <TableCell>
                      <StatusPill status={voucher.status} />
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {formatMoney(voucher.amount)}
                    </TableCell>
                    <TableCell className="text-right">
                      {voucher.status !== "disbursed" && voucher.status !== "rejected" ? (
                        <Button
                          size="sm"
                          onClick={() => disburse.mutate(voucher.id)}
                          disabled={disburse.isPending}
                        >
                          Disburse
                        </Button>
                      ) : null}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </div>

      <NewAccountDialog open={accountOpen} onOpenChange={setAccountOpen} />
      <NewVoucherDialog
        open={voucherOpen}
        onOpenChange={setVoucherOpen}
        accounts={(accounts.data ?? []).map((account) => ({ id: account.id, name: account.name }))}
      />
    </div>
  );
}
