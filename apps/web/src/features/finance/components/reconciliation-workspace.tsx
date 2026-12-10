"use client";

import { useState } from "react";
import { Landmark, Plus, RefreshCw, Sparkles } from "lucide-react";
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
  useBankAccounts,
  useBankTransactions,
  useCompleteReconciliation,
  useCreateBankAccount,
  useCreateReconciliation,
  useReconciliations,
  useSuggestMatches,
} from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
} from "@/features/finance/components/finance-ui";

function NewBankDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const createBankAccount = useCreateBankAccount();
  const [form, setForm] = useState({
    name: "",
    bank_name: "",
    account_number: "",
    opening_balance: "",
  });
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add bank account</DialogTitle>
          <DialogDescription>
            Bank accounts link to a GL account and are used for reconciliation.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Account name</Label>
            <Input
              value={form.name}
              onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
              placeholder="Operating account"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Bank</Label>
              <Input
                value={form.bank_name}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, bank_name: event.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>Account number</Label>
              <Input
                value={form.account_number}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, account_number: event.target.value }))
                }
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>Opening balance</Label>
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.opening_balance}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, opening_balance: event.target.value }))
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
              createBankAccount.mutate(
                { ...form, opening_balance: form.opening_balance || "0" },
                {
                  onSuccess: () => {
                    onOpenChange(false);
                    setForm({ name: "", bank_name: "", account_number: "", opening_balance: "" });
                  },
                },
              )
            }
            disabled={!form.name || createBankAccount.isPending}
          >
            {createBankAccount.isPending ? "Saving…" : "Add account"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function StartReconciliationDialog({
  open,
  onOpenChange,
  accounts,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  accounts: { id: string; name: string; book_balance: string; currency: string }[];
}) {
  const createReconciliation = useCreateReconciliation();
  const [form, setForm] = useState({
    bank_account_id: accounts[0]?.id ?? "",
    start_date: new Date(new Date().getFullYear(), new Date().getMonth(), 1)
      .toISOString()
      .slice(0, 10),
    end_date: new Date().toISOString().slice(0, 10),
    statement_balance: accounts[0]?.book_balance ?? "",
  });
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Start reconciliation</DialogTitle>
          <DialogDescription>
            Compare the statement balance with the book balance for the period.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Bank account</Label>
            <select
              className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
              value={form.bank_account_id}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, bank_account_id: event.target.value }))
              }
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
              <Label>Start date</Label>
              <Input
                type="date"
                value={form.start_date}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, start_date: event.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>End date</Label>
              <Input
                type="date"
                value={form.end_date}
                onChange={(event) => setForm((prev) => ({ ...prev, end_date: event.target.value }))}
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>Statement balance</Label>
            <Input
              type="number"
              step="0.01"
              value={form.statement_balance}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, statement_balance: event.target.value }))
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
              createReconciliation.mutate(form, {
                onSuccess: () => onOpenChange(false),
              })
            }
            disabled={
              !form.bank_account_id || !form.statement_balance || createReconciliation.isPending
            }
          >
            {createReconciliation.isPending ? "Starting…" : "Start"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function Suggestions({ reconciliationId }: { reconciliationId: string }) {
  const suggest = useSuggestMatches();
  const matches = suggest.data ?? [];
  return (
    <div className="border-border bg-muted/30 mt-2 space-y-2 rounded-lg border p-3">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium">Suggested matches</p>
        <Button
          size="sm"
          variant="outline"
          onClick={() => suggest.mutate(reconciliationId)}
          disabled={suggest.isPending}
        >
          <Sparkles className="mr-2 h-4 w-4" />
          {suggest.isPending ? "Analyzing…" : "Suggest"}
        </Button>
      </div>
      {matches.length === 0 ? (
        <p className="text-muted-foreground text-xs">
          Run suggestions to match bank transactions with ledger entries.
        </p>
      ) : (
        <div className="space-y-1">
          {matches.map((match, index) => (
            <pre key={index} className="bg-background overflow-x-auto rounded border p-2 text-xs">
              {JSON.stringify(match, null, 2)}
            </pre>
          ))}
        </div>
      )}
    </div>
  );
}

export function ReconciliationWorkspace() {
  const accounts = useBankAccounts();
  const transactions = useBankTransactions();
  const reconciliations = useReconciliations();
  const complete = useCompleteReconciliation();
  const [bankOpen, setBankOpen] = useState(false);
  const [reconOpen, setReconOpen] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);

  const unmatched = (transactions.data ?? []).filter((txn) => txn.status === "unmatched");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reconciliation"
        description="Match bank transactions to the ledger and close the books for each period."
        actions={
          <>
            <Button variant="outline" onClick={() => setBankOpen(true)}>
              <Plus className="mr-2 h-4 w-4" /> Bank account
            </Button>
            <Button onClick={() => setReconOpen(true)} disabled={!(accounts.data ?? []).length}>
              <RefreshCw className="mr-2 h-4 w-4" /> Start reconciliation
            </Button>
          </>
        }
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Bank accounts" value={accounts.data?.length ?? 0} icon={Landmark} />
        <KpiCard label="Unmatched transactions" value={unmatched.length} tone="warning" />
        <KpiCard
          label="Open reconciliations"
          value={(reconciliations.data ?? []).filter((r) => r.status === "open").length}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="border-border bg-card rounded-xl border p-5">
          <h2 className="font-display mb-3 text-lg font-semibold">Bank accounts</h2>
          {accounts.isLoading ? (
            <Skeleton className="h-24 w-full" />
          ) : (accounts.data ?? []).length === 0 ? (
            <EmptyState title="No bank accounts" description="Add an account to reconcile." />
          ) : (
            <div className="space-y-2">
              {accounts.data!.map((account) => (
                <div
                  key={account.id}
                  className="border-border flex items-center justify-between rounded-lg border p-3 text-sm"
                >
                  <div>
                    <p className="font-medium">{account.name}</p>
                    <p className="text-muted-foreground text-xs">
                      {account.bank_name || "Bank"}{" "}
                      {account.account_number ? `· ${account.account_number}` : ""}
                    </p>
                  </div>
                  <span className="font-medium">
                    {formatMoney(account.current_balance, account.currency)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border-border bg-card rounded-xl border p-5">
          <h2 className="font-display mb-3 text-lg font-semibold">Reconciliations</h2>
          {reconciliations.isLoading ? (
            <Skeleton className="h-24 w-full" />
          ) : (reconciliations.data ?? []).length === 0 ? (
            <EmptyState
              title="No reconciliations"
              description="Start a reconciliation for a bank account."
            />
          ) : (
            <div className="space-y-2">
              {reconciliations.data!.map((recon) => (
                <div key={recon.id} className="border-border rounded-lg border p-3 text-sm">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium">
                        {recon.start_date} → {recon.end_date}
                      </p>
                      <p className="text-muted-foreground text-xs">
                        Statement {formatMoney(recon.statement_balance)}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusPill status={recon.status} />
                      {recon.status === "open" ? (
                        <>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() =>
                              setExpanded((prev) => (prev === recon.id ? null : recon.id))
                            }
                          >
                            Matches
                          </Button>
                          <Button
                            size="sm"
                            onClick={() => complete.mutate(recon.id)}
                            disabled={complete.isPending}
                          >
                            Complete
                          </Button>
                        </>
                      ) : null}
                    </div>
                  </div>
                  {expanded === recon.id ? <Suggestions reconciliationId={recon.id} /> : null}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div>
        <h2 className="font-display mb-3 text-lg font-semibold">Bank transactions</h2>
        {transactions.isError ? (
          <ErrorState
            message={
              transactions.error instanceof Error
                ? transactions.error.message
                : "Unable to load transactions."
            }
          />
        ) : transactions.isLoading ? (
          <Skeleton className="h-40 w-full" />
        ) : (transactions.data ?? []).length === 0 ? (
          <EmptyState
            title="No bank transactions"
            description="Import a bank statement to start matching."
          />
        ) : (
          <div className="border-border overflow-hidden rounded-xl border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Description</TableHead>
                  <TableHead>Reference</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {transactions.data!.map((txn) => (
                  <TableRow key={txn.id}>
                    <TableCell>{txn.date}</TableCell>
                    <TableCell>{txn.description}</TableCell>
                    <TableCell className="text-muted-foreground">{txn.reference || "—"}</TableCell>
                    <TableCell>
                      <StatusPill status={txn.status} />
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {formatMoney(txn.amount)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </div>

      <NewBankDialog open={bankOpen} onOpenChange={setBankOpen} />
      <StartReconciliationDialog
        open={reconOpen}
        onOpenChange={setReconOpen}
        accounts={(accounts.data ?? []).map((account) => ({
          id: account.id,
          name: account.name,
          book_balance: account.current_balance,
          currency: account.currency,
        }))}
      />
    </div>
  );
}
