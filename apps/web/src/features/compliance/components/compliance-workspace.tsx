"use client";

import { useState, type FormEvent } from "react";
import {
  AlertOctagon,
  CalendarClock,
  FileCheck2,
  Plus,
  Scale,
  ShieldAlert,
  Trash2,
  X,
} from "lucide-react";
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
  humanize,
} from "@/features/finance/components/finance-ui";
import {
  useComplianceRecords,
  useComplianceSummary,
  useCreateComplianceRecord,
  useDeleteComplianceRecord,
  useUpdateComplianceRecord,
} from "@/features/compliance/hooks";

const CATEGORIES = [
  "policy",
  "license",
  "contract",
  "risk",
  "audit",
  "incident",
  "training",
  "other",
];
const STATUSES = ["open", "in_progress", "compliant", "non_compliant", "expired", "closed"];
const RISK_LEVELS = ["low", "medium", "high", "critical"];

const emptyRecord = {
  title: "",
  description: "",
  category: "policy",
  status: "open",
  risk_level: "medium",
  owner_name: "",
  reference: "",
  due_date: "",
  review_date: "",
  evidence_notes: "",
};

export function ComplianceWorkspace() {
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(emptyRecord);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const summary = useComplianceSummary();
  const records = useComplianceRecords({
    category: categoryFilter || undefined,
    status: statusFilter || undefined,
  });
  const createRecord = useCreateComplianceRecord();
  const updateRecord = useUpdateComplianceRecord();
  const deleteRecord = useDeleteComplianceRecord();

  function submit(event: FormEvent) {
    event.preventDefault();
    createRecord.mutate(
      {
        ...form,
        due_date: form.due_date || null,
        review_date: form.review_date || null,
      },
      {
        onSuccess: () => {
          setForm(emptyRecord);
          setShowForm(false);
        },
      },
    );
  }

  if (summary.isError) {
    return (
      <div>
        <PageHeader
          title="Compliance & Risk"
          description="Policies, licenses, audits, and risk register."
        />
        <ErrorState message="Could not load compliance data. Check your organization permissions." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Compliance & Risk"
        description="Track policies, licenses, contracts, audits, and risk items with owners, due dates, and evidence."
        actions={
          <Button onClick={() => setShowForm((value) => !value)}>
            <Plus className="mr-1.5 h-4 w-4" /> New record
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summary.isLoading ? (
          Array.from({ length: 4 }).map((_, index) => <Skeleton key={index} className="h-28" />)
        ) : (
          <>
            <KpiCard
              label="Open items"
              value={summary.data?.open ?? 0}
              hint={`${summary.data?.total ?? 0} total records`}
              icon={FileCheck2}
            />
            <KpiCard
              label="Overdue"
              value={summary.data?.overdue ?? 0}
              tone={(summary.data?.overdue ?? 0) > 0 ? "negative" : "default"}
              icon={AlertOctagon}
            />
            <KpiCard
              label="Due in 30 days"
              value={summary.data?.due_soon ?? 0}
              tone={(summary.data?.due_soon ?? 0) > 0 ? "warning" : "default"}
              icon={CalendarClock}
            />
            <KpiCard
              label="High / critical risk"
              value={summary.data?.high_risk ?? 0}
              tone={(summary.data?.high_risk ?? 0) > 0 ? "warning" : "default"}
              icon={ShieldAlert}
            />
          </>
        )}
      </div>

      {showForm ? (
        <form onSubmit={submit} className="border-border bg-card space-y-4 rounded-xl border p-5">
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold">New compliance record</h2>
            <Button type="button" variant="ghost" size="icon" onClick={() => setShowForm(false)}>
              <X className="h-4 w-4" />
            </Button>
          </div>
          <div className="grid gap-4 md:grid-cols-4">
            <div className="space-y-1.5 md:col-span-2">
              <Label>Title *</Label>
              <Input
                required
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Category</Label>
              <Select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
              >
                {CATEGORIES.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Risk level</Label>
              <Select
                value={form.risk_level}
                onChange={(e) => setForm({ ...form, risk_level: e.target.value })}
              >
                {RISK_LEVELS.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Status</Label>
              <Select
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
              >
                {STATUSES.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Owner</Label>
              <Input
                placeholder="Operations"
                value={form.owner_name}
                onChange={(e) => setForm({ ...form, owner_name: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Reference</Label>
              <Input
                placeholder="Policy / license number"
                value={form.reference}
                onChange={(e) => setForm({ ...form, reference: e.target.value })}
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
              <Label>Review date</Label>
              <Input
                type="date"
                value={form.review_date}
                onChange={(e) => setForm({ ...form, review_date: e.target.value })}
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
            <div className="space-y-1.5 md:col-span-4">
              <Label>Evidence notes</Label>
              <Textarea
                className="min-h-[56px]"
                value={form.evidence_notes}
                onChange={(e) => setForm({ ...form, evidence_notes: e.target.value })}
              />
            </div>
          </div>
          <Button type="submit" disabled={createRecord.isPending}>
            {createRecord.isPending ? "Saving…" : "Save record"}
          </Button>
        </form>
      ) : null}

      <div className="border-border bg-card overflow-hidden rounded-xl border">
        <div className="border-border flex flex-wrap items-center justify-between gap-2 border-b p-4">
          <h2 className="font-display flex items-center gap-2 font-semibold">
            <Scale className="h-4 w-4" /> Compliance register
          </h2>
          <div className="flex gap-2">
            <Select
              className="w-40"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
            >
              <option value="">All categories</option>
              {CATEGORIES.map((item) => (
                <option key={item} value={item}>
                  {humanize(item)}
                </option>
              ))}
            </Select>
            <Select
              className="w-40"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>
              {STATUSES.map((item) => (
                <option key={item} value={item}>
                  {humanize(item)}
                </option>
              ))}
            </Select>
          </div>
        </div>
        {records.isLoading ? (
          <div className="p-4">
            <Skeleton className="h-32 w-full" />
          </div>
        ) : (records.data ?? []).length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No compliance records"
              description="Add policies, licenses, audits, or risk items to begin monitoring."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-muted/40 text-muted-foreground text-left text-xs uppercase">
                <tr>
                  <th className="px-4 py-2.5">Record</th>
                  <th className="px-4 py-2.5">Category</th>
                  <th className="px-4 py-2.5">Owner</th>
                  <th className="px-4 py-2.5">Due</th>
                  <th className="px-4 py-2.5">Risk</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(records.data ?? []).map((record) => (
                  <tr key={record.id} className="border-border border-t align-top">
                    <td className="px-4 py-3">
                      <p className="font-medium">{record.title}</p>
                      <p className="text-muted-foreground text-xs">
                        {record.reference || "—"}
                        {record.evidence_notes ? ` · ${record.evidence_notes.slice(0, 60)}` : ""}
                      </p>
                    </td>
                    <td className="px-4 py-3">{humanize(record.category)}</td>
                    <td className="px-4 py-3">{record.owner_name || "—"}</td>
                    <td className="px-4 py-3">{record.due_date || "—"}</td>
                    <td className="px-4 py-3">
                      <StatusPill status={record.risk_level} />
                    </td>
                    <td className="px-4 py-3">
                      <Select
                        className="h-8 w-36 text-xs"
                        value={record.status}
                        onChange={(e) =>
                          updateRecord.mutate({
                            id: record.id,
                            payload: { status: e.target.value },
                          })
                        }
                      >
                        {STATUSES.map((item) => (
                          <option key={item} value={item}>
                            {humanize(item)}
                          </option>
                        ))}
                      </Select>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={`Delete ${record.title}`}
                        onClick={() => deleteRecord.mutate(record.id)}
                        disabled={deleteRecord.isPending}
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
