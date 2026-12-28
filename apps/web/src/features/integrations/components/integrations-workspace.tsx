"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import {
  Activity,
  CheckCircle2,
  ExternalLink,
  Loader2,
  Plug,
  RefreshCw,
  Search,
  ShieldCheck,
  Unplug,
  X,
} from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  humanize,
} from "@/features/finance/components/finance-ui";
import {
  useConnectIntegration,
  useDisconnectIntegration,
  useIntegrationEvents,
  useIntegrationsCatalog,
  useTestIntegration,
} from "@/features/integrations/hooks";
import type { Integration } from "@/features/integrations/types";
import { cn } from "@/lib/utils/cn";

function fieldLabel(field: string): string {
  return humanize(field.replace(/_/g, " "));
}

export function IntegrationsWorkspace() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [tab, setTab] = useState<"all" | "connected" | "featured">("all");
  const [selected, setSelected] = useState<Integration | null>(null);
  const [config, setConfig] = useState<Record<string, string>>({});
  const [credentials, setCredentials] = useState<Record<string, string>>({});

  const catalog = useIntegrationsCatalog();
  const events = useIntegrationEvents();
  const connect = useConnectIntegration();
  const test = useTestIntegration();
  const disconnect = useDisconnectIntegration();

  const items = useMemo(() => {
    let list = catalog.data?.integrations ?? [];
    if (tab === "connected") list = list.filter((item) => item.connected);
    if (tab === "featured") list = list.filter((item) => item.featured);
    if (category) list = list.filter((item) => item.category === category);
    const query = search.trim().toLowerCase();
    if (query) {
      list = list.filter(
        (item) =>
          item.name.toLowerCase().includes(query) ||
          item.description.toLowerCase().includes(query) ||
          item.provider.toLowerCase().includes(query),
      );
    }
    return list;
  }, [catalog.data, tab, category, search]);

  function openConnect(item: Integration) {
    setSelected(item);
    const nextConfig: Record<string, string> = {};
    for (const field of item.required_fields ?? []) {
      const existing = item.connection?.config?.[field];
      nextConfig[field] = typeof existing === "string" ? existing : "";
    }
    setConfig(nextConfig);
    setCredentials({});
  }

  function submitConnect() {
    if (!selected) return;
    connect.mutate(
      {
        provider: selected.provider,
        config,
        credentials,
      },
      { onSuccess: () => setSelected(null) },
    );
  }

  if (catalog.isError) {
    return (
      <div>
        <PageHeader
          title="Integrations Marketplace"
          description="Connect your tools and keep data flowing."
        />
        <ErrorState message="Could not load the integration catalog. Check your organization permissions." />
      </div>
    );
  }

  const connectedCount = catalog.data?.connected_count ?? 0;
  const totalCount = catalog.data?.integrations.length ?? 0;
  const byCategory = new Map<string, number>();
  for (const item of catalog.data?.integrations ?? []) {
    byCategory.set(item.category, (byCategory.get(item.category) ?? 0) + 1);
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Integrations Marketplace"
        description="Connect productivity, accounting, automation, communication, and AI providers. Organization credentials are encrypted at rest and never returned by the API."
        actions={
          <Badge variant="outline" className="gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" /> Encrypted credentials
          </Badge>
        }
      />

      <div className="grid gap-4 sm:grid-cols-3">
        {catalog.isLoading ? (
          Array.from({ length: 3 }).map((_, index) => <Skeleton key={index} className="h-28" />)
        ) : (
          <>
            <KpiCard
              label="Connected"
              value={connectedCount}
              hint={`${totalCount} available providers`}
              icon={Plug}
              tone="positive"
            />
            <KpiCard label="Categories" value={byCategory.size} icon={Activity} />
            <KpiCard
              label="Recent events"
              value={events.data?.length ?? 0}
              hint="Connection audit trail"
              icon={RefreshCw}
            />
          </>
        )}
      </div>

      {selected ? (
        <div className="border-primary/40 bg-card space-y-4 rounded-xl border-2 p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="font-display text-lg font-semibold">
                {selected.connection ? "Update" : "Connect"} {selected.name}
              </h2>
              <p className="text-muted-foreground text-sm">{selected.description}</p>
            </div>
            <Button variant="ghost" size="icon" onClick={() => setSelected(null)}>
              <X className="h-4 w-4" />
            </Button>
          </div>
          {selected.mode === "native" ? (
            <p className="bg-muted/50 text-muted-foreground rounded-lg p-3 text-sm">
              This is a native Novixa integration. Enable it here to track workspace status, then
              open the dedicated module to complete provider authorization.
            </p>
          ) : null}
          {selected.mode === "oauth" ? (
            <p className="bg-muted/50 text-muted-foreground rounded-lg p-3 text-sm">
              Provide the organization identifiers Novixa needs to link this provider. Any
              provider-side authorization is completed through its OAuth flow.
            </p>
          ) : null}
          <div className="grid gap-4 md:grid-cols-2">
            {(selected.required_fields ?? []).map((field) => (
              <div key={field} className="space-y-1.5">
                <Label>
                  {fieldLabel(field)} <span className="text-destructive">*</span>
                </Label>
                <Input
                  value={config[field] ?? ""}
                  onChange={(e) => setConfig({ ...config, [field]: e.target.value })}
                  placeholder={fieldLabel(field)}
                />
              </div>
            ))}
            {(selected.secret_fields ?? []).map((field) => (
              <div key={field} className="space-y-1.5">
                <Label>{fieldLabel(field)}</Label>
                <Input
                  type="password"
                  autoComplete="new-password"
                  value={credentials[field] ?? ""}
                  onChange={(e) => setCredentials({ ...credentials, [field]: e.target.value })}
                  placeholder={
                    selected.connection?.has_credentials
                      ? "Stored — enter to replace"
                      : `Enter ${fieldLabel(field).toLowerCase()}`
                  }
                />
              </div>
            ))}
          </div>
          {selected.scopes.length ? (
            <div className="flex flex-wrap gap-1.5">
              {selected.scopes.map((scope) => (
                <Badge key={scope} variant="secondary" className="text-[10px]">
                  {scope}
                </Badge>
              ))}
            </div>
          ) : null}
          <div className="flex flex-wrap gap-2">
            <Button onClick={submitConnect} disabled={connect.isPending}>
              {connect.isPending ? <Loader2 className="mr-1.5 h-4 w-4 animate-spin" /> : null}
              {selected.mode === "native"
                ? "Enable integration"
                : selected.mode === "oauth"
                  ? "Save configuration"
                  : "Connect"}
            </Button>
            {selected.route ? (
              <Link href={selected.route}>
                <Button variant="outline">
                  <ExternalLink className="mr-1.5 h-4 w-4" /> Open module
                </Button>
              </Link>
            ) : null}
          </div>
        </div>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="border-border bg-card rounded-xl border p-4 lg:col-span-2">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative min-w-[220px] flex-1">
              <Search className="text-muted-foreground absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2" />
              <Input
                className="pl-9"
                placeholder="Search providers…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <Select className="w-44" value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="">All categories</option>
              {(catalog.data?.categories ?? []).map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </Select>
            <div className="bg-muted flex rounded-lg p-1">
              {(["all", "featured", "connected"] as const).map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setTab(item)}
                  className={cn(
                    "rounded-md px-3 py-1.5 text-xs font-medium capitalize transition-colors",
                    tab === item
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground",
                  )}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          {catalog.isLoading ? (
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              {Array.from({ length: 6 }).map((_, index) => (
                <Skeleton key={index} className="h-40" />
              ))}
            </div>
          ) : items.length === 0 ? (
            <div className="mt-4">
              <EmptyState
                title="No integrations match"
                description="Try a different search, category, or filter."
              />
            </div>
          ) : (
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              {items.map((item) => (
                <div
                  key={item.provider}
                  className={cn(
                    "border-border flex flex-col rounded-xl border p-4",
                    item.connected && "border-emerald-500/30",
                  )}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-medium">{item.name}</p>
                      <p className="text-muted-foreground text-xs">
                        {item.category} · {humanize(item.mode)}
                      </p>
                    </div>
                    {item.connected ? (
                      <StatusPill status="active" />
                    ) : item.connection?.status ? (
                      <StatusPill status={item.connection.status} />
                    ) : (
                      <Badge variant="outline" className="text-xs">
                        Available
                      </Badge>
                    )}
                  </div>
                  <p className="text-muted-foreground mt-2 flex-1 text-xs">{item.description}</p>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {item.capabilities.slice(0, 3).map((capability) => (
                      <span
                        key={capability}
                        className="bg-muted text-muted-foreground rounded px-1.5 py-0.5 text-[10px]"
                      >
                        {capability}
                      </span>
                    ))}
                  </div>
                  {item.connection?.last_error ? (
                    <p className="text-destructive mt-2 text-xs">{item.connection.last_error}</p>
                  ) : null}
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {item.connected ? (
                      <>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => test.mutate({ provider: item.provider, name: item.name })}
                          disabled={test.isPending}
                        >
                          <RefreshCw className="mr-1 h-3 w-3" /> Test
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => openConnect(item)}>
                          Configure
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() =>
                            disconnect.mutate({ provider: item.provider, name: item.name })
                          }
                          disabled={disconnect.isPending}
                        >
                          <Unplug className="mr-1 h-3 w-3" /> Disconnect
                        </Button>
                      </>
                    ) : (
                      <Button size="sm" onClick={() => openConnect(item)}>
                        <Plug className="mr-1 h-3 w-3" /> Connect
                      </Button>
                    )}
                    {item.route ? (
                      <Link
                        href={item.route}
                        className="text-primary ml-auto inline-flex items-center gap-1 self-center text-xs font-medium hover:underline"
                      >
                        Open <ExternalLink className="h-3 w-3" />
                      </Link>
                    ) : null}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border-border bg-card h-fit rounded-xl border p-4">
          <h2 className="font-display mb-3 flex items-center gap-2 text-sm font-semibold">
            <Activity className="h-4 w-4" /> Connection activity
          </h2>
          {events.isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : (events.data ?? []).length === 0 ? (
            <p className="text-muted-foreground text-sm">
              No integration events yet. Connect a provider to start the audit trail.
            </p>
          ) : (
            <div className="space-y-3">
              {(events.data ?? []).slice(0, 12).map((event) => (
                <div key={event.id} className="flex items-start gap-2 text-xs">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                  <div className="min-w-0 flex-1">
                    <p className="font-medium">
                      {humanize(event.provider)} · {humanize(event.event_type)}
                    </p>
                    <p className="text-muted-foreground">{event.message}</p>
                    <p className="text-muted-foreground/70">
                      {new Date(event.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
