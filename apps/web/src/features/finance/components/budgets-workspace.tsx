"use client";

import { useState } from "react";
import { Plus, PieChart } from "lucide-react";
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
import { useBudgetReport, useBudgets, useCreateBudget } from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";

function NewBudgetDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const createBudget = useCreateBudget();
  const year = new Date().getFullYear();
  const [form, setForm] = useState({
    name: "",
    fiscal_year: String(year),
    start_date: `${year}-01-01`,
    end_date: `${year}-12-31`,
    scope: "organization",
    department: "",
    planned_amount: "",
  });

  function submit() {
    createBudget.mutate(
      {
        name: form.name,
        fiscal_year: Number(form.fiscal_year),
        start_date: form.start_date,
        end_date: form.end_date,
        scope: form.scope,
        department: form.department,
        lines: form.planned_amount
          ? [
              {
                label: form.name,
                category: form.department || "operations",
                planned_amount: form.planned_amount,
              },
            ]
          : [],
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          setForm((prev) => ({ ...prev, name: "", planned_amount: "" }));
        },
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create budget</DialogTitle>
          <DialogDescription>
            Budgets start as drafts and require approval before activation.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Name</Label>
            <Input
              value={form.name}
              onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
              placeholder="Operations budget"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Fiscal year</Label>
              <Input
                type="number"
                value={form.fiscal_year}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, fiscal_year: event.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>Total planned</Label>
              <Input
                type="number"
                min="0"
                step="0.01"
                value={form.planned_amount}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, planned_amount: event.target.value }))
                }
                placeholder="0.00"
              />
            </div>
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
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Scope</Label>
              <Select
                value={form.scope}
                onChange={(event) => setForm((prev) => ({ ...prev, scope: event.target.value }))}
              >
                <option value="organization">Organization</option>
                <option value="department">Department</option>
                <option value="project">Project</option>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Department</Label>
              <Input
                value={form.department}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, department: event.target.value }))
                }
                placeholder="Optional"
              />
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={!form.name || createBudget.isPending}>
            {createBudget.isPending ? "Saving…" : "Create budget"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function BudgetDetail({ budgetId }: { budgetId: string }) {
  const { data, isLoading } = useBudgetReport(budgetId);
  if (isLoading || !data) {
    return <Skeleton className="h-24 w-full" />;
  }
  return (
    <div className="border-border bg-muted/30 mt-2 space-y-3 rounded-lg border p-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <div>
          <p className="text-muted-foreground text-xs">Planned</p>
          <p className="font-medium">{formatMoney(data.total_planned, data.currency)}</p>
        </div>
        <div>
          <p className="text-muted-foreground text-xs">Actual</p>
          <p className="font-medium">{formatMoney(data.total_actual, data.currency)}</p>
        </div>
        <div>
          <p className="text-muted-foreground text-xs">Remaining</p>
          <p className="font-medium">{formatMoney(data.remaining, data.currency)}</p>
        </div>
      </div>
      <div className="bg-muted h-2 w-full overflow-hidden rounded-full">
        <div
          className={data.utilization > 100 ? "bg-destructive h-full" : "bg-primary h-full"}
          style={{ width: `${Math.min(data.utilization, 100)}%` }}
        />
      </div>
      <p className="text-muted-foreground text-xs">{data.utilization}% utilized</p>
      {data.lines?.length ? (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Line</TableHead>
              <TableHead className="text-right">Planned</TableHead>
              <TableHead className="text-right">Actual</TableHead>
              <TableHead className="text-right">Remaining</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.lines.map((line) => (
              <TableRow key={line.id}>
                <TableCell>{line.label || line.account_name || humanize(line.category)}</TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatMoney(line.planned ?? line.planned_amount, data.currency)}
                </TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatMoney(line.actual, data.currency)}
                </TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatMoney(line.remaining, data.currency)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : null}
    </div>
  );
}

export function BudgetsWorkspace() {
  const { data, isLoading, isError, error } = useBudgets();
  const [open, setOpen] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);

  const totalPlanned = (data ?? []).reduce(
    (sum, budget) => sum + Number(budget.total_planned ?? 0),
    0,
  );
  const active = (data ?? []).filter((budget) =>
    ["active", "approved"].includes(budget.status),
  ).length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Budgets"
        description="Plan spend by department or project and track utilization against the ledger."
        actions={
          <Button onClick={() => setOpen(true)}>
            <Plus className="mr-2 h-4 w-4" /> New budget
          </Button>
        }
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Budgets" value={data?.length ?? 0} icon={PieChart} />
        <KpiCard label="Active" value={active} />
        <KpiCard label="Total planned" value={formatMoney(totalPlanned)} />
      </div>

      {isError ? (
        <ErrorState message={error instanceof Error ? error.message : "Unable to load budgets."} />
      ) : isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : (data ?? []).length === 0 ? (
        <EmptyState
          title="No budgets yet"
          description="Create a budget to start tracking planned versus actual spend."
          action={
            <Button onClick={() => setOpen(true)}>
              <Plus className="mr-2 h-4 w-4" /> New budget
            </Button>
          }
        />
      ) : (
        <div className="space-y-2">
          {data!.map((budget) => (
            <div key={budget.id} className="border-border bg-card rounded-xl border p-4">
              <button
                type="button"
                className="flex w-full items-center justify-between gap-3 text-left"
                onClick={() => setExpanded((prev) => (prev === budget.id ? null : budget.id))}
              >
                <div>
                  <p className="font-medium">{budget.name}</p>
                  <p className="text-muted-foreground text-xs">
                    FY {budget.fiscal_year} · {humanize(budget.scope)}
                    {budget.department ? ` · ${budget.department}` : ""} · {budget.start_date} →{" "}
                    {budget.end_date}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-medium">
                    {formatMoney(budget.total_planned, budget.currency)}
                  </span>
                  <StatusPill status={budget.status} />
                </div>
              </button>
              {expanded === budget.id ? <BudgetDetail budgetId={budget.id} /> : null}
            </div>
          ))}
        </div>
      )}
      <NewBudgetDialog open={open} onOpenChange={setOpen} />
    </div>
  );
}
