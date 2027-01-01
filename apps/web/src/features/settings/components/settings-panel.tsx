"use client";

import { useEffect, useRef, useState } from "react";
import { useTheme } from "next-themes";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { PageHeader } from "@/components/shared/page-header";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import {
  changePasswordRequest,
  updateProfileRequest,
  uploadAvatarRequest,
} from "@/features/auth/api/auth-api";
import { SecuritySettings } from "@/features/auth/components/security-settings";
import { AiUsageSection } from "@/features/settings/components/ai-usage-section";
import { FinanceControls } from "@/features/settings/components/finance-controls";
import { InviteForm } from "@/features/organizations/components/invite-form";
import { MembersList } from "@/features/organizations/components/members-list";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { organizationKeys } from "@/features/organizations/hooks/use-organizations";
import { useSettingsStore } from "@/features/settings/stores/settings-store";
import { useMounted } from "@/hooks/use-mounted";
import { getErrorMessage } from "@/lib/api/errors";

export function SettingsPanel() {
  const mounted = useMounted();
  const { theme, setTheme } = useTheme();
  const user = useAuthStore((state) => state.user);
  const setUser = useAuthStore((state) => state.setUser);
  const organization = useAuthStore((state) => state.organization);
  const { preferences, setPreferences } = useSettingsStore();
  const fileRef = useRef<HTMLInputElement>(null);

  const [firstName, setFirstName] = useState(user?.firstName ?? "");
  const [lastName, setLastName] = useState(user?.lastName ?? "");
  const [savingProfile, setSavingProfile] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);

  useEffect(() => {
    if (!user) return;
    setFirstName(user.firstName ?? user.fullName.split(" ")[0] ?? "");
    setLastName(user.lastName ?? user.fullName.split(" ").slice(1).join(" "));
  }, [user]);

  const initials =
    user?.fullName
      ?.split(" ")
      .map((part) => part[0])
      .join("")
      .slice(0, 2)
      .toUpperCase() || "U";

  return (
    <div>
      <PageHeader
        title="Settings"
        description="Manage your profile, security (2FA), business details, appearance, and notifications."
      />

      <div className="mx-auto max-w-2xl space-y-8">
        <AiUsageSection />

        {organization?.id ? (
          <section
            id="team-access"
            className="border-border bg-card scroll-mt-24 space-y-5 rounded-xl border p-6"
          >
            <div>
              <h2 className="font-display text-lg font-semibold">Team &amp; access</h2>
              <p className="text-muted-foreground text-sm">
                Add staff, assign roles, and manage who can sign in to this workspace.
              </p>
            </div>
            <Separator />
            <InviteForm organizationId={organization.id} />
            <MembersList organizationId={organization.id} />
          </section>
        ) : null}

        {organization?.id ? <FinanceControls organizationId={organization.id} /> : null}

        <SecuritySettings />

        <section className="border-border bg-card space-y-4 rounded-xl border p-6">
          <div>
            <h2 className="font-display text-lg font-semibold">Profile</h2>
            <p className="text-muted-foreground text-sm">
              Update your name and profile photo. Email is managed by your account login.
            </p>
          </div>
          <Separator />
          <div className="flex flex-wrap items-center gap-4">
            <Avatar className="h-16 w-16">
              {user?.avatarUrl ? <AvatarImage src={user.avatarUrl} alt={user.fullName} /> : null}
              <AvatarFallback>{initials}</AvatarFallback>
            </Avatar>
            <div className="space-y-2">
              <input
                ref={fileRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={async (event) => {
                  const file = event.target.files?.[0];
                  if (!file) return;
                  setUploadingAvatar(true);
                  try {
                    const updated = await uploadAvatarRequest(file);
                    setUser(updated);
                    toast.success("Profile photo updated");
                  } catch (error) {
                    toast.error(getErrorMessage(error));
                  } finally {
                    setUploadingAvatar(false);
                    event.target.value = "";
                  }
                }}
              />
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={uploadingAvatar}
                onClick={() => fileRef.current?.click()}
              >
                {uploadingAvatar ? "Uploading…" : "Upload photo"}
              </Button>
              <p className="text-muted-foreground text-xs">{user?.email}</p>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="first-name">First name</Label>
              <Input
                id="first-name"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="last-name">Last name</Label>
              <Input
                id="last-name"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
              />
            </div>
            <div className="sm:col-span-2">
              <p className="text-muted-foreground text-xs uppercase tracking-wide">Organization</p>
              <p className="mt-1 text-sm font-medium">{organization?.name ?? "—"}</p>
            </div>
          </div>
          <Button
            type="button"
            disabled={savingProfile}
            onClick={async () => {
              setSavingProfile(true);
              try {
                const updated = await updateProfileRequest({ firstName, lastName });
                setUser(updated);
                toast.success("Profile saved");
              } catch (error) {
                toast.error(getErrorMessage(error));
              } finally {
                setSavingProfile(false);
              }
            }}
          >
            {savingProfile ? "Saving…" : "Save profile"}
          </Button>
        </section>

        <section className="border-border bg-card space-y-4 rounded-xl border p-6">
          <div>
            <h2 className="font-display text-lg font-semibold">Password</h2>
            <p className="text-muted-foreground text-sm">
              Change the password for this account. Admins can also reset other users from Admin.
            </p>
          </div>
          <Separator />
          <div className="grid gap-4">
            <div className="space-y-2">
              <Label htmlFor="current-password">Current password</Label>
              <Input
                id="current-password"
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                autoComplete="current-password"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="new-password">New password</Label>
              <Input
                id="new-password"
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                autoComplete="new-password"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="confirm-password">Confirm new password</Label>
              <Input
                id="confirm-password"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                autoComplete="new-password"
              />
            </div>
          </div>
          <Button
            type="button"
            disabled={
              savingPassword ||
              !currentPassword ||
              newPassword.length < 8 ||
              newPassword !== confirmPassword
            }
            onClick={async () => {
              if (newPassword !== confirmPassword) {
                toast.error("New passwords do not match");
                return;
              }
              setSavingPassword(true);
              try {
                await changePasswordRequest({
                  currentPassword,
                  newPassword,
                });
                setCurrentPassword("");
                setNewPassword("");
                setConfirmPassword("");
                toast.success("Password updated");
              } catch (error) {
                toast.error(getErrorMessage(error));
              } finally {
                setSavingPassword(false);
              }
            }}
          >
            {savingPassword ? "Updating…" : "Update password"}
          </Button>
        </section>

        <section className="border-border bg-card space-y-4 rounded-xl border p-6">
          <div>
            <h2 className="font-display text-lg font-semibold">Appearance</h2>
            <p className="text-muted-foreground text-sm">Choose how Novixa looks on this device.</p>
          </div>
          <Separator />
          <div className="flex flex-wrap gap-2" role="group" aria-label="Theme">
            {(["light", "dark", "system"] as const).map((value) => (
              <Button
                key={value}
                type="button"
                variant={mounted && theme === value ? "default" : "outline"}
                size="sm"
                onClick={() => {
                  setTheme(value);
                  setPreferences({ theme: value });
                  toast.success(`Theme set to ${value === "system" ? "system" : value}`);
                }}
                aria-pressed={mounted && theme === value}
              >
                {value.charAt(0).toUpperCase() + value.slice(1)}
              </Button>
            ))}
          </div>
        </section>

        <section className="border-border bg-card space-y-4 rounded-xl border p-6">
          <div>
            <h2 className="font-display text-lg font-semibold">Notifications</h2>
            <p className="text-muted-foreground text-sm">Control email updates from Novixa.</p>
          </div>
          <Separator />
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-4">
              <div className="space-y-0.5">
                <Label htmlFor="email-notifications">Email notifications</Label>
                <p className="text-muted-foreground text-sm">
                  Alerts for failed runs and approval requests.
                </p>
              </div>
              <Switch
                id="email-notifications"
                checked={preferences.emailNotifications}
                onCheckedChange={(checked) => setPreferences({ emailNotifications: checked })}
                aria-label="Toggle email notifications"
              />
            </div>
            <div className="flex items-center justify-between gap-4">
              <div className="space-y-0.5">
                <Label htmlFor="weekly-digest">Weekly digest</Label>
                <p className="text-muted-foreground text-sm">
                  A summary of workflow and automation activity.
                </p>
              </div>
              <Switch
                id="weekly-digest"
                checked={preferences.weeklyDigest}
                onCheckedChange={(checked) => setPreferences({ weeklyDigest: checked })}
                aria-label="Toggle weekly digest"
              />
            </div>
          </div>
        </section>

        {organization ? <BusinessProfileSection organizationId={organization.id} /> : null}
      </div>
    </div>
  );
}

function BusinessProfileSection({ organizationId }: { organizationId: string }) {
  const queryClient = useQueryClient();
  const setOrganization = useAuthStore((state) => state.setOrganization);
  const organization = useAuthStore((state) => state.organization);
  const logoRef = useRef<HTMLInputElement>(null);
  const [description, setDescription] = useState(organization?.description ?? "");
  const [industry, setIndustry] = useState(organization?.industry ?? "");
  const [website, setWebsite] = useState(organization?.website ?? "");
  const [phone, setPhone] = useState(organization?.phone ?? "");
  const [address, setAddress] = useState(organization?.address ?? "");
  const [country, setCountry] = useState(organization?.country ?? "Liberia");
  const [baseCurrency, setBaseCurrency] = useState(organization?.baseCurrency ?? "USD");
  const [orgTimezone, setOrgTimezone] = useState(organization?.timezone ?? "Africa/Monrovia");
  const [fyStartMonth, setFyStartMonth] = useState(
    String(organization?.financialYearStartMonth ?? 1),
  );
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setDescription(organization?.description ?? "");
    setIndustry(organization?.industry ?? "");
    setWebsite(organization?.website ?? "");
    setPhone(organization?.phone ?? "");
    setAddress(organization?.address ?? "");
    setCountry(organization?.country ?? "Liberia");
    setBaseCurrency(organization?.baseCurrency ?? "USD");
    setOrgTimezone(organization?.timezone ?? "Africa/Monrovia");
    setFyStartMonth(String(organization?.financialYearStartMonth ?? 1));
  }, [organization]);

  return (
    <section className="border-border bg-card space-y-4 rounded-xl border p-6">
      <div>
        <h2 className="font-display text-lg font-semibold">Business profile</h2>
        <p className="text-muted-foreground text-sm">
          Upload logo and company details so AI agents, marketing, and automations run on your real
          business context.
        </p>
        <p className="mt-2 text-xs font-medium">
          Profile status:{" "}
          <span
            className={organization?.onboardingCompleted ? "text-emerald-600" : "text-amber-600"}
          >
            {organization?.onboardingCompleted ? "Complete" : "Needs required details and logo"}
          </span>
        </p>
      </div>
      <Separator />
      <div className="space-y-3">
        <div className="space-y-2">
          <Label htmlFor="biz-industry">Industry</Label>
          <Input
            id="biz-industry"
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            placeholder="Retail, SaaS, Healthcare…"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="biz-website">Website</Label>
          <Input
            id="biz-website"
            value={website}
            onChange={(e) => setWebsite(e.target.value)}
            placeholder="https://"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="biz-phone">Phone</Label>
          <Input id="biz-phone" value={phone} onChange={(e) => setPhone(e.target.value)} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="biz-address">Address</Label>
          <Input id="biz-address" value={address} onChange={(e) => setAddress(e.target.value)} />
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="biz-country">Country</Label>
            <Input
              id="biz-country"
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              list="biz-country-options"
              placeholder="Liberia"
            />
            <datalist id="biz-country-options">
              {[
                "Liberia",
                "Ghana",
                "Nigeria",
                "Sierra Leone",
                "Kenya",
                "South Africa",
                "United States",
                "United Kingdom",
              ].map((name) => (
                <option key={name} value={name} />
              ))}
            </datalist>
          </div>
          <div className="space-y-2">
            <Label htmlFor="biz-currency">Base currency</Label>
            <Select
              id="biz-currency"
              value={baseCurrency}
              onChange={(e) => setBaseCurrency(e.target.value)}
            >
              {[
                ["USD", "US Dollar (USD)"],
                ["LRD", "Liberian Dollar (LRD)"],
                ["GHS", "Ghanaian Cedi (GHS)"],
                ["NGN", "Nigerian Naira (NGN)"],
                ["SLE", "Sierra Leonean Leone (SLE)"],
                ["KES", "Kenyan Shilling (KES)"],
                ["ZAR", "South African Rand (ZAR)"],
              ].map(([code, label]) => (
                <option key={code} value={code}>
                  {label}
                </option>
              ))}
            </Select>
            <p className="text-muted-foreground text-xs">
              Used as the default currency for new records. Subscription billing stays in USD.
            </p>
          </div>
          <div className="space-y-2">
            <Label htmlFor="biz-timezone">Timezone</Label>
            <Select
              id="biz-timezone"
              value={orgTimezone}
              onChange={(e) => setOrgTimezone(e.target.value)}
            >
              {[
                "Africa/Monrovia",
                "Africa/Accra",
                "Africa/Lagos",
                "Africa/Freetown",
                "Africa/Nairobi",
                "Africa/Johannesburg",
                "UTC",
                "Europe/London",
                "America/New_York",
              ].map((zone) => (
                <option key={zone} value={zone}>
                  {zone}
                </option>
              ))}
              {![
                "Africa/Monrovia",
                "Africa/Accra",
                "Africa/Lagos",
                "Africa/Freetown",
                "Africa/Nairobi",
                "Africa/Johannesburg",
                "UTC",
                "Europe/London",
                "America/New_York",
              ].includes(orgTimezone) ? (
                <option value={orgTimezone}>{orgTimezone}</option>
              ) : null}
            </Select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="biz-fy-month">Financial year starts</Label>
            <Select
              id="biz-fy-month"
              value={fyStartMonth}
              onChange={(e) => setFyStartMonth(e.target.value)}
            >
              {[
                "January",
                "February",
                "March",
                "April",
                "May",
                "June",
                "July",
                "August",
                "September",
                "October",
                "November",
                "December",
              ].map((month, index) => (
                <option key={month} value={String(index + 1)}>
                  {month}
                </option>
              ))}
            </Select>
          </div>
        </div>
        <div className="space-y-2">
          <Label htmlFor="biz-description">About the business</Label>
          <textarea
            id="biz-description"
            className="border-input bg-background min-h-[100px] w-full rounded-md border px-3 py-2 text-sm"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Products, customers, tone of voice, goals…"
          />
        </div>
        <div className="space-y-2">
          <Label>Logo</Label>
          {organization?.logoUrl ? (
            <div className="border-border flex items-center gap-3 rounded-lg border p-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={organization.logoUrl}
                alt={`${organization.name} logo`}
                className="h-14 w-14 rounded-md object-contain"
              />
              <span className="text-muted-foreground text-sm">Current organization logo</span>
            </div>
          ) : null}
          <input
            ref={logoRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={async (event) => {
              const file = event.target.files?.[0];
              if (!file) return;
              const form = new FormData();
              form.append("logo", file);
              setSaving(true);
              try {
                const { updateOrganizationRequest } =
                  await import("@/features/organizations/api/organizations-api");
                const updated = await updateOrganizationRequest(organizationId, form);
                setOrganization(updated);
                await queryClient.invalidateQueries({ queryKey: organizationKeys.lists() });
                toast.success("Logo uploaded");
              } catch (error) {
                toast.error(getErrorMessage(error));
              } finally {
                setSaving(false);
                event.target.value = "";
              }
            }}
          />
          <Button type="button" variant="outline" onClick={() => logoRef.current?.click()}>
            {saving ? "Uploading…" : "Upload logo"}
          </Button>
        </div>
        <Button
          type="button"
          disabled={saving}
          onClick={async () => {
            setSaving(true);
            try {
              const { updateOrganizationRequest } =
                await import("@/features/organizations/api/organizations-api");
              const updated = await updateOrganizationRequest(organizationId, {
                description,
                industry,
                website,
                phone,
                address,
                country,
                base_currency: baseCurrency,
                timezone: orgTimezone,
                financial_year_start_month: Number(fyStartMonth),
                business_context: {
                  ...(organization?.businessContext ?? {}),
                  summary: description,
                  industry,
                  website,
                  phone,
                  address,
                },
              });
              setOrganization(updated);
              await queryClient.invalidateQueries({ queryKey: organizationKeys.lists() });
              toast.success("Business profile saved");
            } catch (error) {
              toast.error(getErrorMessage(error));
            } finally {
              setSaving(false);
            }
          }}
        >
          {saving ? "Saving…" : "Save business profile"}
        </Button>
      </div>
    </section>
  );
}
