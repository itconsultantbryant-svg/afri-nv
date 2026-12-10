"use client";

import { useState } from "react";
import { Plus } from "lucide-react";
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
  useAccounts,
  useBalanceSheet,
  useCashFlow,
  useCreateExpense,
  useCreateIncome,
  useExpenses,
  useIncome,
  useIncomeStatementData,
  useJournalEntries,
  useTrialBalance,
} from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  Metric,
  StatusPill,
  TableLoading,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";
import { EXPENSE_CATEGORIES, INCOME_CATEGORIES, PAYMENT_METHODS } from "@/features/finance/types";

function today(): string {
  return new Date().toISOString().slice(0, 10);
}

function monthStart(): string {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), 1).toISOString().slice(0, 10);
}

function RecordDialog({
  open,
  onOpenChange,
  kind,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  kind: "income" | "expense";
}) {
  const createIncome = useCreateIncome();
  const createExpense = useCreateExpense();
  const [form, setForm] = useState<{
    category: string;
    amount: string;
    description: string;
    received_on: string;
    payment_method: string;
    payer_name: string;
  }>({
    category: kind === "income" ? INCOME_CATEGORIES[0] : EXPENSE_CATEGORIES[0],
    amount: "",
    description: "",
    received_on: today(),
    payment_method: "bank_transfer",
    payer_name: "",
  });

  const mutation = kind === "income" ? createIncome : createExpense;

  function submit() {
    const payload: Record<string, unknown> = {
      category: form.category,
      amount: form.amount,
      description: form.description,
      payment_method: form.payment_method,
    };
    if (kind === "income") {
      payload.received_on = form.received_on;
      payload.payer_name = form.payer_name;
    } else {
      payload.paid_on = form.received_on;
      payload.recipient = form.payer_name;
    }
    mutation.mutate(payload, {
      onSuccess: () => {
        onOpenChange(false);
        setForm((prev) => ({ ...prev, amount: "", description: "", payer_name: "" }));
      },
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Record {kind}</DialogTitle>
          <DialogDescription>
            {kind === "income"
              ? "Income posts to the ledger if you are an administrator; otherwise it awaits approval."
              : "Expenses are posted to the ledger on approval. Nothing is simulated."}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Category</Label>
              <Select
                value={form.category}
                onChange={(event) => setForm((prev) => ({ ...prev, category: event.target.value }))}
              >
                {(kind === "income" ? INCOME_CATEGORIES : EXPENSE_CATEGORIES).map((category) => (
                  <option key={category} value={category}>
                    {humanize(category)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Amount</Label>
              <Input
                type="number"
                min="0"
                step="0.01"
                value={form.amount}
                onChange={(event) => setForm((prev) => ({ ...prev, amount: event.target.value }))}
                placeholder="0.00"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Payment method</Label>
              <Select
                value={form.payment_method}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, payment_method: event.target.value }))
                }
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
            <Label>{kind === "income" ? "Payer" : "Recipient"}</Label>
            <Input
              value={form.payer_name}
              onChange={(event) => setForm((prev) => ({ ...prev, payer_name: event.target.value }))}
              placeholder={kind === "income" ? "Client name" : "Vendor or person paid"}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Description</Label>
            <Input
              value={form.description}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, description: event.target.value }))
              }
              placeholder="What is this for?"
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={!form.amount || mutation.isPending}>
            {mutation.isPending ? "Saving…" : `Record ${kind}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function IncomeTab() {
  const { data, isLoading, isError, error } = useIncome();
  const [open, setOpen] = useState(false);
  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button onClick={() => setOpen(true)}>
          <Plus className="mr-2 h-4 w-4" /> Record income
        </Button>
      </div>
      {isError ? (
        <ErrorState message={error instanceof Error ? error.message : "Unable to load income."} />
      ) : isLoading ? (
        <TableLoading />
      ) : (data ?? []).length === 0 ? (
        <EmptyState
          title="No income yet"
          description="Record your first payment to build the ledger."
        />
      ) : (
        <div className="border-border overflow-hidden rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Reference</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Payer</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Amount</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data!.map((row) => (
                <TableRow key={row.id}>
                  <TableCell className="font-medium">{row.reference}</TableCell>
                  <TableCell>{humanize(row.category)}</TableCell>
                  <TableCell>{row.client_name || row.payer_name || "—"}</TableCell>
                  <TableCell>{row.received_on}</TableCell>
                  <TableCell>
                    <StatusPill status={row.status} />
                  </TableCell>
                  <TableCell className="text-right font-medium">
                    {formatMoney(row.amount, row.currency)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <RecordDialog open={open} onOpenChange={setOpen} kind="income" />
    </div>
  );
}

function ExpensesTab() {
  const { data, isLoading, isError, error } = useExpenses();
  const [open, setOpen] = useState(false);
  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button onClick={() => setOpen(true)}>
          <Plus className="mr-2 h-4 w-4" /> Record expense
        </Button>
      </div>
      {isError ? (
        <ErrorState message={error instanceof Error ? error.message : "Unable to load expenses."} />
      ) : isLoading ? (
        <TableLoading />
      ) : (data ?? []).length === 0 ? (
        <EmptyState title="No expenses yet" description="Submit an expense for approval." />
      ) : (
        <div className="border-border overflow-hidden rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Reference</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Vendor</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Amount</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data!.map((row) => (
                <TableRow key={row.id}>
                  <TableCell className="font-medium">{row.reference}</TableCell>
                  <TableCell>{humanize(row.category)}</TableCell>
                  <TableCell>{row.vendor_name || row.recipient || "—"}</TableCell>
                  <TableCell>{row.paid_on}</TableCell>
                  <TableCell>
                    <StatusPill status={row.status} />
                  </TableCell>
                  <TableCell className="text-right font-medium">
                    {formatMoney(row.amount, row.currency)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <RecordDialog open={open} onOpenChange={setOpen} kind="expense" />
    </div>
  );
}

function JournalTab() {
  const { data, isLoading, isError, error } = useJournalEntries();
  const accounts = useAccounts();
  if (isError) {
    return (
      <ErrorState message={error instanceof Error ? error.message : "Unable to load journals."} />
    );
  }
  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="border-border bg-card rounded-xl border p-5 lg:col-span-1">
          <h3 className="font-display mb-2 text-sm font-semibold">Chart of accounts</h3>
          {accounts.isLoading ? (
            <TableLoading rows={3} cols={1} />
          ) : (
            <div className="max-h-80 space-y-1 overflow-y-auto text-sm">
              {(accounts.data ?? []).map((account) => (
                <div key={account.id} className="flex items-center justify-between gap-2 py-1">
                  <span className="truncate">
                    <span className="text-muted-foreground mr-2 text-xs">{account.code}</span>
                    {account.name}
                  </span>
                  <span className="text-muted-foreground text-xs">{humanize(account.type)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="lg:col-span-2">
          {isLoading ? (
            <TableLoading />
          ) : (data ?? []).length === 0 ? (
            <EmptyState title="No journal entries" description="Posted transactions appear here." />
          ) : (
            <div className="space-y-3">
              {data!.slice(0, 25).map((entry) => (
                <details
                  key={entry.id}
                  className="border-border bg-card group rounded-xl border p-4"
                >
                  <summary className="flex cursor-pointer items-center justify-between gap-3">
                    <div>
                      <p className="font-medium">
                        {entry.entry_no} · {entry.memo || "Journal entry"}
                      </p>
                      <p className="text-muted-foreground text-xs">
                        {entry.date} · {humanize(entry.source_type || "manual")}
                      </p>
                    </div>
                    <StatusPill status={entry.status} />
                  </summary>
                  <div className="mt-3 space-y-1">
                    {entry.lines?.map((line) => (
                      <div
                        key={line.id}
                        className="flex items-center justify-between border-b py-1 text-sm last:border-b-0"
                      >
                        <span>
                          {line.account_code ? `${line.account_code} · ` : ""}
                          {line.account_name || line.description}
                        </span>
                        <span className="flex gap-4 tabular-nums">
                          <span className="text-muted-foreground">
                            Dr {formatMoney(line.debit)}
                          </span>
                          <span className="text-muted-foreground">
                            Cr {formatMoney(line.credit)}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </details>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatementsTab() {
  const [start, setStart] = useState(monthStart());
  const [end, setEnd] = useState(today());
  const trial = useTrialBalance(start, end);
  const incomeStatement = useIncomeStatementData(start, end);
  const balanceSheet = useBalanceSheet(end);
  const cashFlow = useCashFlow(start, end);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div className="space-y-1.5">
          <Label>From</Label>
          <Input type="date" value={start} onChange={(event) => setStart(event.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label>To</Label>
          <Input type="date" value={end} onChange={(event) => setEnd(event.target.value)} />
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="border-border bg-card rounded-xl border p-5">
          <h3 className="font-display mb-3 text-sm font-semibold">Income statement</h3>
          {incomeStatement.isLoading ? (
            <TableLoading rows={4} cols={2} />
          ) : (
            <>
              <Metric label="Revenue" value={formatMoney(incomeStatement.data?.total_revenue)} />
              <Metric label="Expenses" value={formatMoney(incomeStatement.data?.total_expenses)} />
              <Metric label="Net profit" value={formatMoney(incomeStatement.data?.net_profit)} />
            </>
          )}
        </div>
        <div className="border-border bg-card rounded-xl border p-5">
          <h3 className="font-display mb-3 text-sm font-semibold">Balance sheet</h3>
          {balanceSheet.isLoading ? (
            <TableLoading rows={4} cols={2} />
          ) : (
            <>
              <Metric label="Assets" value={formatMoney(balanceSheet.data?.total_assets)} />
              <Metric
                label="Liabilities"
                value={formatMoney(balanceSheet.data?.total_liabilities)}
              />
              <Metric label="Equity" value={formatMoney(balanceSheet.data?.total_equity)} />
              <Metric label="Balanced" value={balanceSheet.data?.balanced ? "Yes" : "No"} />
            </>
          )}
        </div>
      </div>

      <div className="border-border bg-card rounded-xl border p-5">
        <h3 className="font-display mb-3 text-sm font-semibold">Trial balance</h3>
        {trial.isLoading ? (
          <TableLoading />
        ) : (trial.data ?? []).length === 0 ? (
          <EmptyState
            title="No postings"
            description="Post a transaction to see the trial balance."
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Code</TableHead>
                <TableHead>Account</TableHead>
                <TableHead className="text-right">Debit</TableHead>
                <TableHead className="text-right">Credit</TableHead>
                <TableHead className="text-right">Balance</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {trial.data!.map((row) => (
                <TableRow key={row.code}>
                  <TableCell className="text-muted-foreground">{row.code}</TableCell>
                  <TableCell>{row.name}</TableCell>
                  <TableCell className="text-right tabular-nums">
                    {formatMoney(row.debit)}
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {formatMoney(row.credit)}
                  </TableCell>
                  <TableCell className="text-right font-medium tabular-nums">
                    {formatMoney(row.balance)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>

      <div className="border-border bg-card rounded-xl border p-5">
        <h3 className="font-display mb-3 text-sm font-semibold">Cash flow</h3>
        {cashFlow.isLoading ? (
          <TableLoading rows={3} cols={3} />
        ) : (
          <>
            <Metric label="Inflows" value={formatMoney(cashFlow.data?.inflows)} />
            <Metric label="Outflows" value={formatMoney(cashFlow.data?.outflows)} />
            <Metric label="Net cash" value={formatMoney(cashFlow.data?.net)} />
          </>
        )}
      </div>
    </div>
  );
}

export function AccountingWorkspace() {
  return (
    <div>
      <PageHeader
        title="Accounting"
        description="Double-entry ledger, chart of accounts, and financial statements."
      />
      <Tabs defaultValue="income">
        <TabsList className="mb-4 flex-wrap">
          <TabsTrigger value="income">Income</TabsTrigger>
          <TabsTrigger value="expenses">Expenses</TabsTrigger>
          <TabsTrigger value="journal">Journal</TabsTrigger>
          <TabsTrigger value="statements">Statements</TabsTrigger>
        </TabsList>
        <TabsContent value="income">
          <IncomeTab />
        </TabsContent>
        <TabsContent value="expenses">
          <ExpensesTab />
        </TabsContent>
        <TabsContent value="journal">
          <JournalTab />
        </TabsContent>
        <TabsContent value="statements">
          <StatementsTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}
