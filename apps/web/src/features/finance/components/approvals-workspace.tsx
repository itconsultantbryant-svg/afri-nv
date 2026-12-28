"use client";

import { useState } from "react";
import { BadgeCheck, Bot, Building2, ShieldCheck, Users, Wallet } from "lucide-react";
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
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useAuditLogs } from "@/features/finance/hooks/use-finance";
import {
  useApprovalItems,
  useApprovalSummary,
  useDecideApproval,
} from "@/features/approvals/hooks";
import type { ApprovalItem } from "@/features/approvals/types";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";
import { getErrorMessage } from "@/lib/api/errors";

const SOURCES = [
  { value: "", label: "All sources" },
  { value: "finance", label: "Finance" },
  { value: "hr", label: "HR" },
  { value: "procurement", label: "Procurement" },
  { value: "ai", label: "AI actions" },
];

const SOURCE_ICONS: Record<string, typeof Wallet> = {
  finance: Wallet,
  hr: Users,
  procurement: Building2,
  ai: Bot,
};

function DecisionDialog({
  item,
  decision,
  open,
  onOpenChange,
}: {
  item: ApprovalItem;
  decision: "approve" | "reject";
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const decide = useDecideApproval();
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);

  function submit() {
    setError(null);
    decide.mutate(
      {
        source: item.source,
        recordId: item.source_id,
        decision,
        notes,
      },
      {
        onSuccess: () => {
          setNotes("");
          onOpenChange(false);
        },
        onError: (err) => setError(getErrorMessage(err)),
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{decision === "approve" ? "Approve" : "Reject"} request</DialogTitle>
          <DialogDescription>
            {item.title} · {humanize(item.source)}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-1.5">
          <Label>Notes</Label>
          <Textarea
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Optional comment recorded in the audit trail"
          />
        </div>
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            variant={decision === "reject" ? "destructive" : "default"}
            onClick={submit}
            disabled={decide.isPending}
          >
            {decide.isPending ? "Saving…" : decision === "approve" ? "Approve" : "Reject"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function ApprovalsTab() {
  const [source, setSource] = useState("");
  const [status, setStatus] = useState("pending");
  const { data, isLoading, isError, error } = useApprovalItems({
    source: source || undefined,
    status: status || undefined,
  });
  const [pending, setPending] = useState<{
    item: ApprovalItem;
    decision: "approve" | "reject";
  } | null>(null);

  const approvals = data ?? [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        <Select
          className="w-44"
          value={source}
          onChange={(e) => setSource(e.target.value)}
          aria-label="Filter by source"
        >
          {SOURCES.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </Select>
        <Select
          className="w-44"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          aria-label="Filter by status"
        >
          <option value="">All statuses</option>
          <option value="pending">Pending</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="cancelled">Cancelled</option>
        </Select>
      </div>

      {isError ? (
        <ErrorState
          message={error instanceof Error ? error.message : "Unable to load approvals."}
        />
      ) : isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : approvals.length === 0 ? (
        <EmptyState
          title="No approval requests"
          description="Finance records, leave requests, purchase requests, and AI-prepared actions that need a human decision appear here."
        />
      ) : (
        <div className="border-border overflow-hidden rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Request</TableHead>
                <TableHead>Source</TableHead>
                <TableHead>Requested by</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead className="text-right">Decision</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {approvals.map((item) => {
                const Icon = SOURCE_ICONS[item.source] ?? BadgeCheck;
                return (
                  <TableRow key={item.id}>
                    <TableCell>
                      <p className="font-medium">{item.title}</p>
                      <p className="text-muted-foreground max-w-[320px] truncate text-xs">
                        {item.description || humanize(item.action)}
                      </p>
                    </TableCell>
                    <TableCell>
                      <span className="inline-flex items-center gap-1.5 text-sm">
                        <Icon className="text-muted-foreground h-3.5 w-3.5" />
                        {humanize(item.source)}
                      </span>
                    </TableCell>
                    <TableCell className="text-sm">
                      {item.requested_by?.name || item.requested_by?.email || "—"}
                    </TableCell>
                    <TableCell>
                      <StatusPill status={item.status} />
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {item.amount != null ? formatMoney(item.amount, item.currency ?? "USD") : "—"}
                    </TableCell>
                    <TableCell className="text-right">
                      {item.status === "pending" ? (
                        <div className="flex justify-end gap-2">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => setPending({ item, decision: "reject" })}
                          >
                            Reject
                          </Button>
                          <Button
                            size="sm"
                            onClick={() => setPending({ item, decision: "approve" })}
                          >
                            Approve
                          </Button>
                        </div>
                      ) : (
                        <span className="text-muted-foreground text-xs">—</span>
                      )}
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>
      )}
      {pending ? (
        <DecisionDialog
          item={pending.item}
          decision={pending.decision}
          open={Boolean(pending)}
          onOpenChange={(next) => {
            if (!next) setPending(null);
          }}
        />
      ) : null}
    </div>
  );
}

function AuditTab() {
  const { data, isLoading, isError, error } = useAuditLogs();
  if (isError) {
    return (
      <ErrorState message={error instanceof Error ? error.message : "Unable to load audit log."} />
    );
  }
  if (isLoading) return <Skeleton className="h-48 w-full" />;
  if (!(data ?? []).length) {
    return (
      <EmptyState
        title="No audit events"
        description="Financial actions and approvals are recorded here."
      />
    );
  }
  return (
    <div className="border-border overflow-hidden rounded-xl border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Action</TableHead>
            <TableHead>Entity</TableHead>
            <TableHead>Actor</TableHead>
            <TableHead>When</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data!.map((entry) => (
            <TableRow key={entry.id}>
              <TableCell className="font-medium">{humanize(entry.action)}</TableCell>
              <TableCell>{humanize(entry.entity_type)}</TableCell>
              <TableCell>{entry.actor_email || "System"}</TableCell>
              <TableCell className="text-muted-foreground text-xs">
                {new Date(entry.created_at).toLocaleString()}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

export function ApprovalsWorkspace() {
  const summary = useApprovalSummary();

  return (
    <div className="space-y-6">
      <PageHeader
        title="Approvals"
        description="Unified maker-checker queue for finance, HR, procurement, and AI-prepared actions."
      />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Awaiting decision"
          value={summary.data?.pending ?? 0}
          tone={(summary.data?.pending ?? 0) > 0 ? "warning" : "default"}
          icon={BadgeCheck}
        />
        <KpiCard label="Approved" value={summary.data?.approved ?? 0} icon={ShieldCheck} />
        <KpiCard label="Rejected" value={summary.data?.rejected ?? 0} icon={ShieldCheck} />
        <KpiCard
          label="Total requests"
          value={summary.data?.total ?? 0}
          hint={`${summary.data?.pending_by_source?.finance ?? 0} finance · ${summary.data?.pending_by_source?.hr ?? 0} HR · ${summary.data?.pending_by_source?.procurement ?? 0} procurement · ${summary.data?.pending_by_source?.ai ?? 0} AI`}
          icon={BadgeCheck}
        />
      </div>
      <Tabs defaultValue="queue">
        <TabsList className="mb-4">
          <TabsTrigger value="queue">Queue</TabsTrigger>
          <TabsTrigger value="audit">Audit log</TabsTrigger>
        </TabsList>
        <TabsContent value="queue">
          <ApprovalsTab />
        </TabsContent>
        <TabsContent value="audit">
          <AuditTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}
