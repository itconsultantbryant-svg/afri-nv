"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { getErrorMessage } from "@/lib/api/errors";
import { withOrg } from "@/lib/api/org";

type FinanceSettings = {
  maker_checker: boolean;
  admin_auto_approve_limit: string;
  default_maker_checker: boolean;
  default_admin_auto_approve_limit: string;
};

export function FinanceControls({ organizationId }: { organizationId: string }) {
  const role = useAuthStore((state) => state.organization?.role);
  const canManage = role === "owner" || role === "admin";
  const [settings, setSettings] = useState<FinanceSettings | null>(null);
  const [makerChecker, setMakerChecker] = useState(true);
  const [limit, setLimit] = useState("1000.00");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!canManage) return;
    let active = true;
    api
      .get<FinanceSettings>(withOrg(API_ENDPOINTS.finance.settings, organizationId))
      .then((data) => {
        if (!active) return;
        setSettings(data);
        setMakerChecker(Boolean(data.maker_checker));
        setLimit(data.admin_auto_approve_limit || "1000.00");
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [canManage, organizationId]);

  if (!canManage || !settings) return null;

  async function save() {
    setSaving(true);
    try {
      const updated = await api.patch<FinanceSettings>(
        withOrg(API_ENDPOINTS.finance.settings, organizationId),
        {
          maker_checker: makerChecker,
          admin_auto_approve_limit: limit.trim() === "" ? null : limit.trim(),
        },
      );
      setSettings(updated);
      setMakerChecker(Boolean(updated.maker_checker));
      setLimit(updated.admin_auto_approve_limit || "");
      toast.success("Finance controls saved");
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setSaving(false);
    }
  }

  return (
    <section
      id="finance-controls"
      className="border-border bg-card scroll-mt-24 space-y-4 rounded-xl border p-6"
    >
      <div>
        <h2 className="font-display text-lg font-semibold">Finance controls</h2>
        <p className="text-muted-foreground text-sm">
          Maker-checker keeps a second person in the loop for financial records. Owners and admins
          can auto-approve entries up to the limit below; accountants and members always require
          approval.
        </p>
      </div>
      <div className="flex items-center justify-between gap-4">
        <div className="space-y-0.5">
          <Label htmlFor="maker-checker">Require maker-checker approval</Label>
          <p className="text-muted-foreground text-sm">
            Enabled by default. When off, owners/admins can post without a second approver.
          </p>
        </div>
        <Switch
          id="maker-checker"
          checked={makerChecker}
          onCheckedChange={setMakerChecker}
          aria-label="Toggle maker-checker approval"
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="auto-approve-limit">Owner/admin auto-approval limit (USD)</Label>
        <Input
          id="auto-approve-limit"
          inputMode="decimal"
          value={limit}
          onChange={(event) => setLimit(event.target.value)}
        />
        <p className="text-muted-foreground text-xs">
          Entries above this amount need a second approver. Approvers (or another owner/admin)
          decide requests in Approvals.
        </p>
      </div>
      <Button type="button" disabled={saving} onClick={() => void save()}>
        {saving ? "Saving…" : "Save finance controls"}
      </Button>
    </section>
  );
}
