"use client";

import { useState } from "react";
import { TicketPercent } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
  useAdminCoupons,
  useCreateAdminCoupon,
  useToggleAdminCoupon,
} from "@/features/admin/hooks/use-admin";

export function CouponsPanel() {
  const { data: coupons = [], isLoading } = useAdminCoupons();
  const create = useCreateAdminCoupon();
  const toggle = useToggleAdminCoupon();
  const [code, setCode] = useState("");
  const [discountType, setDiscountType] = useState<"percent" | "amount">("percent");
  const [value, setValue] = useState("100");
  const [maxRedemptions, setMaxRedemptions] = useState("");

  function submit() {
    const numeric = Number(value);
    if (!code.trim() || !numeric) return;
    create.mutate(
      {
        code: code.trim().toUpperCase(),
        percentOff: discountType === "percent" ? numeric : undefined,
        amountOff: discountType === "amount" ? Math.round(numeric * 100) : undefined,
        maxRedemptions: maxRedemptions ? Number(maxRedemptions) : undefined,
      },
      {
        onSuccess: () => {
          setCode("");
          setValue("100");
          setMaxRedemptions("");
        },
      },
    );
  }

  return (
    <div className="space-y-6">
      <section className="border-border bg-card rounded-xl border p-5">
        <div className="flex items-start gap-3">
          <TicketPercent className="text-muted-foreground mt-0.5 h-5 w-5" aria-hidden />
          <div className="flex-1">
            <h2 className="font-display text-lg font-semibold">Create a coupon</h2>
            <p className="text-muted-foreground mt-1 text-sm">
              A 100% coupon clears a user&apos;s subscription and payment for the chosen package.
            </p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-[1.2fr_0.8fr_0.8fr_0.8fr_auto] lg:items-end">
              <div className="space-y-2">
                <Label htmlFor="admin-coupon-code">Code</Label>
                <Input
                  id="admin-coupon-code"
                  value={code}
                  onChange={(event) => setCode(event.target.value.toUpperCase())}
                  placeholder="LAUNCH100"
                  autoComplete="off"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="admin-coupon-type">Discount</Label>
                <select
                  id="admin-coupon-type"
                  value={discountType}
                  onChange={(event) => setDiscountType(event.target.value as "percent" | "amount")}
                  className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
                >
                  <option value="percent">Percent off</option>
                  <option value="amount">USD off</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="admin-coupon-value">
                  {discountType === "percent" ? "Percent" : "USD"}
                </Label>
                <Input
                  id="admin-coupon-value"
                  type="number"
                  min={1}
                  value={value}
                  onChange={(event) => setValue(event.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="admin-coupon-max">Max uses</Label>
                <Input
                  id="admin-coupon-max"
                  type="number"
                  min={1}
                  value={maxRedemptions}
                  onChange={(event) => setMaxRedemptions(event.target.value)}
                  placeholder="Unlimited"
                />
              </div>
              <Button
                type="button"
                disabled={!code.trim() || !Number(value) || create.isPending}
                onClick={submit}
              >
                {create.isPending ? "Creating…" : "Create coupon"}
              </Button>
            </div>
          </div>
        </div>
      </section>

      <section className="border-border bg-card rounded-xl border p-5">
        <h2 className="font-display mb-4 text-lg font-semibold">Coupons</h2>
        {isLoading ? (
          <Skeleton className="h-32 w-full" />
        ) : coupons.length === 0 ? (
          <p className="text-muted-foreground text-sm">No coupons yet.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Code</TableHead>
                <TableHead>Discount</TableHead>
                <TableHead>Redeemed</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {coupons.map((coupon) => (
                <TableRow key={coupon.id}>
                  <TableCell className="font-mono text-sm font-medium">{coupon.code}</TableCell>
                  <TableCell>
                    {coupon.percentOff
                      ? `${coupon.percentOff}% off`
                      : coupon.amountOff
                        ? `$${(coupon.amountOff / 100).toFixed(2)} off`
                        : "—"}
                  </TableCell>
                  <TableCell>
                    {coupon.timesRedeemed}
                    {coupon.maxRedemptions ? ` / ${coupon.maxRedemptions}` : ""}
                  </TableCell>
                  <TableCell>
                    <Badge variant={coupon.isActive ? "success" : "secondary"}>
                      {coupon.isActive ? "active" : "disabled"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={toggle.isPending}
                      onClick={() => toggle.mutate({ id: coupon.id, isActive: !coupon.isActive })}
                    >
                      {coupon.isActive ? "Disable" : "Enable"}
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </section>
    </div>
  );
}
