"use client";

import { useState } from "react";
import { TicketPercent } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { usePlans, useRedeemCoupon } from "@/features/billing/hooks/use-billing";

/** Redeem an admin-issued coupon against a plan. */
export function CouponRedeemCard() {
  const { data: plans = [] } = usePlans();
  const redeem = useRedeemCoupon();
  const [code, setCode] = useState("");
  const [planId, setPlanId] = useState("");

  const effectivePlanId = planId || plans[0]?.id || "";

  return (
    <section className="border-border bg-card mb-8 rounded-xl border p-5">
      <div className="flex items-start gap-3">
        <TicketPercent className="text-muted-foreground mt-0.5 h-5 w-5" aria-hidden />
        <div className="flex-1">
          <h2 className="font-display text-lg font-semibold">Redeem a coupon</h2>
          <p className="text-muted-foreground mt-1 text-sm">
            Have a coupon from Novixa? A coupon that covers the full price clears the subscription
            and payment for that package.
          </p>
          <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
            <div className="space-y-2">
              <Label htmlFor="coupon-plan">Package</Label>
              <select
                id="coupon-plan"
                value={effectivePlanId}
                onChange={(event) => setPlanId(event.target.value)}
                className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
              >
                {plans.map((plan) => (
                  <option key={plan.id} value={plan.id}>
                    {plan.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="coupon-code">Coupon code</Label>
              <Input
                id="coupon-code"
                value={code}
                onChange={(event) => setCode(event.target.value.toUpperCase())}
                placeholder="LAUNCH100"
                autoComplete="off"
              />
            </div>
            <Button
              type="button"
              disabled={!code.trim() || !effectivePlanId || redeem.isPending}
              onClick={() => redeem.mutate({ code: code.trim(), planCode: effectivePlanId })}
            >
              {redeem.isPending ? "Applying…" : "Apply coupon"}
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}
