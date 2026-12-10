"use client";

import {
  Activity,
  Bot,
  Building2,
  CreditCard,
  Database,
  Landmark,
  Shield,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react";
import type { AdminOverview, AdminTab } from "@/features/admin/types";
import { cn } from "@/lib/utils/cn";

function money(cents: number | undefined): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format((cents ?? 0) / 100);
}

const TILES = [
  { key: "users", label: "Users", icon: Users, tab: "users" as AdminTab },
  {
    key: "organizations",
    label: "Organizations",
    icon: Building2,
    tab: "organizations" as AdminTab,
  },
  {
    key: "activeSubscriptions",
    label: "Active subscriptions",
    icon: CreditCard,
    tab: "subscriptions" as AdminTab,
  },
  { key: "staffUsers", label: "Staff users", icon: Shield, tab: "users" as AdminTab },
] as const;

const MODULES: { tab: AdminTab; title: string; description: string; icon: typeof Users }[] = [
  {
    tab: "users",
    title: "User operations",
    description: "Create accounts, grant staff access, reset passwords, deactivate users.",
    icon: Users,
  },
  {
    tab: "organizations",
    title: "Tenant monitoring",
    description: "Review organizations, plans, and membership counts.",
    icon: Building2,
  },
  {
    tab: "subscriptions",
    title: "Subscriptions",
    description: "Track MRR, plan status, and renewals.",
    icon: CreditCard,
  },
  {
    tab: "payments",
    title: "Payments & invoices",
    description: "Review manual payments, invoices, and receipts.",
    icon: Landmark,
  },
  {
    tab: "ai-usage",
    title: "AI usage",
    description: "Monitor token consumption across tenants.",
    icon: Bot,
  },
  {
    tab: "audit-logs",
    title: "Audit logs",
    description: "Inspect platform activity and security events.",
    icon: Activity,
  },
  {
    tab: "settings",
    title: "Platform settings",
    description: "Control global flags and operational defaults.",
    icon: Database,
  },
];

export function AdminDashboardHero({
  overview,
  onNavigate,
}: {
  overview: AdminOverview | undefined;
  onNavigate: (tab: AdminTab) => void;
}) {
  return (
    <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-[#070b14] p-6 text-slate-100">
      <div className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-violet-600/20 blur-3xl" />
      <div className="relative">
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-violet-300">
          NovaPulse · Platform Admin
        </p>
        <h2 className="font-display mt-1 text-2xl font-semibold tracking-tight text-white">
          Control tower
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          Live platform health, revenue, and tenant activity across every workspace.
        </p>

        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {TILES.map((tile) => (
            <button
              key={tile.key}
              type="button"
              onClick={() => onNavigate(tile.tab)}
              className="rounded-xl border border-white/10 bg-white/[0.03] p-4 text-left transition hover:bg-white/[0.06]"
            >
              <div className="flex items-center justify-between">
                <p className="text-xs uppercase tracking-wider text-slate-400">{tile.label}</p>
                <tile.icon className="h-4 w-4 text-violet-300" />
              </div>
              <p className="font-display mt-2 text-2xl font-semibold text-white">
                {String(overview?.[tile.key] ?? 0)}
              </p>
            </button>
          ))}
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
            <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-slate-400">
              <TrendingUp className="h-4 w-4 text-emerald-300" /> MRR
            </div>
            <p className="font-display mt-2 text-2xl font-semibold text-emerald-300">
              {money(overview?.mrrCents)}
            </p>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
            <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-slate-400">
              <Landmark className="h-4 w-4 text-violet-300" /> Revenue
            </div>
            <p className="font-display mt-2 text-2xl font-semibold text-white">
              {money(overview?.revenueCents)}
            </p>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
            <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-slate-400">
              <Sparkles className="h-4 w-4 text-amber-300" /> AI tokens
            </div>
            <p className="font-display mt-2 text-2xl font-semibold text-white">
              {(overview?.aiTokens ?? 0).toLocaleString()}
            </p>
          </div>
        </div>

        <div className="mt-5">
          <p className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-400">
            Modules
          </p>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {MODULES.map((module) => (
              <button
                key={module.tab}
                type="button"
                onClick={() => onNavigate(module.tab)}
                className={cn(
                  "flex items-start gap-2 rounded-lg border border-white/5 bg-white/[0.02] p-3 text-left transition hover:border-violet-500/40 hover:bg-white/[0.05]",
                )}
              >
                <module.icon className="mt-0.5 h-4 w-4 shrink-0 text-violet-300" />
                <div>
                  <p className="text-sm font-medium text-slate-100">{module.title}</p>
                  <p className="text-[11px] leading-snug text-slate-400">{module.description}</p>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
