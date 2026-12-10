"use client";

import * as React from "react";
import { AlertCircle, Inbox } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils/cn";

export function formatMoney(value: string | number | null | undefined, currency = "USD"): string {
  const amount = typeof value === "number" ? value : Number(value ?? 0);
  if (Number.isNaN(amount)) return "—";
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return `${currency} ${amount.toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
  }
}

export function humanize(value: string | null | undefined): string {
  return (value ?? "").replace(/[_-]+/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

const STATUS_TONES: Record<string, string> = {
  approved: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  active: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  paid: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  completed: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  disbursed: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  matched: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  sent: "border-sky-500/30 bg-sky-500/10 text-sky-600 dark:text-sky-400",
  posted: "border-sky-500/30 bg-sky-500/10 text-sky-600 dark:text-sky-400",
  on_track: "border-sky-500/30 bg-sky-500/10 text-sky-600 dark:text-sky-400",
  achieved: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  pending: "border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400",
  awaiting_approval: "border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400",
  partial: "border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400",
  in_progress: "border-sky-500/30 bg-sky-500/10 text-sky-600 dark:text-sky-400",
  assigned: "border-sky-500/30 bg-sky-500/10 text-sky-600 dark:text-sky-400",
  at_risk: "border-orange-500/30 bg-orange-500/10 text-orange-600 dark:text-orange-400",
  behind: "border-orange-500/30 bg-orange-500/10 text-orange-600 dark:text-orange-400",
  overdue: "border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400",
  rejected: "border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400",
  failed: "border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400",
  cancelled: "border-rose-500/30 bg-rose-500/10 text-rose-600 dark:text-rose-400",
  draft: "border-slate-500/30 bg-slate-500/10 text-slate-600 dark:text-slate-300",
  not_started: "border-slate-500/30 bg-slate-500/10 text-slate-600 dark:text-slate-300",
  open: "border-slate-500/30 bg-slate-500/10 text-slate-600 dark:text-slate-300",
  unmatched: "border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400",
  paused: "border-slate-500/30 bg-slate-500/10 text-slate-600 dark:text-slate-300",
};

export function StatusPill({ status }: { status: string | null | undefined }) {
  const key = (status ?? "").toLowerCase();
  return (
    <Badge
      variant="outline"
      className={cn("rounded-full font-medium", STATUS_TONES[key] ?? "text-muted-foreground")}
    >
      {humanize(key) || "—"}
    </Badge>
  );
}

export function KpiCard({
  label,
  value,
  hint,
  icon: Icon,
  tone = "default",
}: {
  label: string;
  value: React.ReactNode;
  hint?: React.ReactNode;
  icon?: React.ComponentType<{ className?: string }>;
  tone?: "default" | "positive" | "negative" | "warning";
}) {
  const toneClass =
    tone === "positive"
      ? "text-emerald-600 dark:text-emerald-400"
      : tone === "negative"
        ? "text-rose-600 dark:text-rose-400"
        : tone === "warning"
          ? "text-amber-600 dark:text-amber-400"
          : "text-foreground";
  return (
    <div className="border-border bg-card rounded-xl border p-5 shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <p className="text-muted-foreground text-sm">{label}</p>
        {Icon ? <Icon className="text-muted-foreground/70 h-4 w-4" /> : null}
      </div>
      <p className={cn("font-display mt-2 text-2xl font-semibold tracking-tight", toneClass)}>
        {value}
      </p>
      {hint ? <p className="text-muted-foreground mt-1 text-xs">{hint}</p> : null}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="border-border flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed p-10 text-center">
      <div className="bg-muted text-muted-foreground flex h-11 w-11 items-center justify-center rounded-full">
        <Inbox className="h-5 w-5" />
      </div>
      <div>
        <p className="font-medium">{title}</p>
        {description ? <p className="text-muted-foreground mt-1 text-sm">{description}</p> : null}
      </div>
      {action}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="border-destructive/40 bg-destructive/5 text-destructive flex items-start gap-2 rounded-lg border p-4 text-sm">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function TableLoading({ rows = 5, cols = 4 }: { rows?: number; cols?: number }) {
  return (
    <div className="space-y-2 p-1">
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <div key={rowIndex} className="flex gap-2">
          {Array.from({ length: cols }).map((_, colIndex) => (
            <Skeleton key={colIndex} className="h-9 flex-1" />
          ))}
        </div>
      ))}
    </div>
  );
}

export function Metric({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b py-2 last:border-b-0">
      <span className="text-muted-foreground text-sm">{label}</span>
      <span className="text-sm font-medium">{value}</span>
    </div>
  );
}
