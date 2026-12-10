"use client";

import { useState } from "react";
import { BadgeCheck, ShieldCheck } from "lucide-react";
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
import { useApprovals, useAuditLogs, useDecision } from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";

function DecisionDialog({
  approvalId,
  decision,
  title,
  open,
  onOpenChange,
}: {
  approvalId: string;
  decision: "approve" | "reject";
  title: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const decide = useDecision();
  const [notes, setNotes] = useState("");
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{decision === "approve" ? "Approve" : "Reject"} request</DialogTitle>
          <DialogDescription>{title}</DialogDescription>
        </DialogHeader>
        <div className="space-y-1.5">
          <Label>Notes</Label>
          <Textarea
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Optional comment recorded in the audit trail"
          />
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            variant={decision === "reject" ? "destructive" : "default"}
            onClick={() =>
              decide.mutate(
                { id: approvalId, decision, notes },
                { onSuccess: () => onOpenChange(false) },
              )
            }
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
  const { data, isLoading, isError, error } = useApprovals();
  const [pending, setPending] = useState<{
    id: string;
    decision: "approve" | "reject";
    title: string;
  } | null>(null);

  const approvals = data ?? [];

  return (
    <div className="space-y-4">
      {isError ? (
        <ErrorState
          message={error instanceof Error ? error.message : "Unable to load approvals."}
        />
      ) : isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : approvals.length === 0 ? (
        <EmptyState
          title="No approval requests"
          description="Expenses, budgets, and bills that need a second pair of eyes appear here."
        />
      ) : (
        <div className="border-border overflow-hidden rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Request</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead className="text-right">Decision</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {approvals.map((approval) => (
                <TableRow key={approval.id}>
                  <TableCell>
                    <p className="font-medium">{approval.title}</p>
                    <p className="text-muted-foreground max-w-[280px] truncate text-xs">
                      {approval.description || humanize(approval.entity_type)}
                    </p>
                  </TableCell>
                  <TableCell>{humanize(approval.entity_type)}</TableCell>
                  <TableCell>{humanize(approval.action)}</TableCell>
                  <TableCell>
                    <StatusPill status={approval.status} />
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {formatMoney(approval.amount, approval.currency)}
                  </TableCell>
                  <TableCell className="text-right">
                    {approval.status === "pending" ? (
                      <div className="flex justify-end gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            setPending({
                              id: approval.id,
                              decision: "reject",
                              title: approval.title,
                            })
                          }
                        >
                          Reject
                        </Button>
                        <Button
                          size="sm"
                          onClick={() =>
                            setPending({
                              id: approval.id,
                              decision: "approve",
                              title: approval.title,
                            })
                          }
                        >
                          Approve
                        </Button>
                      </div>
                    ) : (
                      <span className="text-muted-foreground text-xs">—</span>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      {pending ? (
        <DecisionDialog
          approvalId={pending.id}
          decision={pending.decision}
          title={pending.title}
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
  const approvals = useApprovals();
  const awaiting = (approvals.data ?? []).filter((approval) => approval.status === "pending");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Approvals"
        description="Maker-checker queue for expenses, budgets, bills, and other sensitive finance actions."
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Total requests" value={approvals.data?.length ?? 0} icon={BadgeCheck} />
        <KpiCard
          label="Awaiting decision"
          value={awaiting.length}
          tone={awaiting.length > 0 ? "warning" : "default"}
        />
        <KpiCard label="Audit trail" value="Live" icon={ShieldCheck} />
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
