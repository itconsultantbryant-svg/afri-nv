"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useTokenUsageLimits,
  useUpdateDailyTokenLimit,
} from "@/features/billing/hooks/use-billing";

function UsageBar({ label, used, limit }: { label: string; used: number; limit: number }) {
  const pct = limit > 0 ? Math.min(100, Math.round((used / limit) * 100)) : 0;
  return (
    <div className="border-border rounded-lg border p-4">
      <div className="flex items-baseline justify-between gap-2">
        <p className="text-sm font-medium">{label}</p>
        <p className="text-muted-foreground text-xs">
          {used.toLocaleString()} / {limit > 0 ? limit.toLocaleString() : "Unlimited"} tokens
        </p>
      </div>
      <div className="bg-muted mt-2 h-2 overflow-hidden rounded-full">
        <div
          className={`h-full rounded-full transition-all ${
            pct >= 90 ? "bg-destructive" : pct >= 70 ? "bg-amber-500" : "bg-primary"
          }`}
          style={{ width: `${limit > 0 ? pct : 0}%` }}
        />
      </div>
      <p className="text-muted-foreground mt-1.5 text-[11px]">
        {limit > 0
          ? `${Math.max(0, limit - used).toLocaleString()} tokens left`
          : "No cap on this allowance"}
      </p>
    </div>
  );
}

/** Token allowances for the active subscription plus an optional lower daily cap. */
export function AiUsageSection() {
  const { data, isLoading } = useTokenUsageLimits();
  const update = useUpdateDailyTokenLimit();
  const [daily, setDaily] = useState("");

  useEffect(() => {
    if (data) setDaily(data.daily.customLimit ? String(data.daily.customLimit) : "");
  }, [data]);

  return (
    <section
      id="ai-usage"
      className="border-border bg-card scroll-mt-24 space-y-4 rounded-xl border p-6"
    >
      <div>
        <h2 className="font-display text-lg font-semibold">AI usage</h2>
        <p className="text-muted-foreground text-sm">
          Token limits for this workspace. A notice appears in chat only when you reach a limit.
        </p>
      </div>
      <Separator />
      {isLoading || !data ? (
        <div className="grid gap-4 sm:grid-cols-2" aria-busy>
          <Skeleton className="h-24 rounded-lg" />
          <Skeleton className="h-24 rounded-lg" />
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <UsageBar label="Today" used={data.daily.used} limit={data.daily.limit} />
            <UsageBar label="This month" used={data.monthly.used} limit={data.monthly.limit} />
          </div>
          <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
            <div className="space-y-2">
              <Label htmlFor="daily-token-limit">Daily cap</Label>
              <Input
                id="daily-token-limit"
                type="number"
                min={0}
                value={daily}
                onChange={(event) => setDaily(event.target.value)}
                placeholder="Use the plan default"
              />
              <p className="text-muted-foreground text-xs">
                Set a lower cap than your plan allowance, or leave empty for the default. 0 removes
                the custom cap.
              </p>
            </div>
            <div className="flex gap-2">
              <Button
                type="button"
                disabled={update.isPending}
                onClick={() => update.mutate(Math.max(0, Number(daily) || 0))}
              >
                Save
              </Button>
              {data.daily.customLimit ? (
                <Button
                  type="button"
                  variant="ghost"
                  disabled={update.isPending}
                  onClick={() => {
                    setDaily("");
                    update.mutate(0);
                  }}
                >
                  Reset
                </Button>
              ) : null}
            </div>
          </div>
          <p className="text-muted-foreground text-xs">
            Plan: <span className="text-foreground font-medium">{data.planCode}</span> ·{" "}
            <Link href={data.upgradeUrl} className="text-primary hover:underline">
              Upgrade for more capacity
            </Link>
          </p>
        </>
      )}
    </section>
  );
}
