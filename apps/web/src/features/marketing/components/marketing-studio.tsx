"use client";

import { useState } from "react";
import {
  Check,
  Copy,
  ExternalLink,
  KeyRound,
  Loader2,
  Megaphone,
  MessageCircle,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { DEFAULT_TRIAL } from "@/config/plans";
import {
  useCampaigns,
  useConnectSocial,
  useCreateFacebookAd,
  useDisconnectSocial,
  useFacebookAds,
  useGenerateMarketingAsset,
  useMarketingAssets,
  useMetaOAuthStatus,
  usePublishSocialPost,
  useRefreshFacebookAd,
  useSocialConnections,
  useSocialPosts,
  useStartMetaOAuth,
  useUpdateFacebookAd,
} from "@/features/marketing/hooks/use-marketing";
import { useMarketingStore } from "@/features/marketing/stores/marketing-store";
import {
  ASSET_TYPE_LABELS,
  META_SOCIAL_PLATFORMS,
  TONE_LABELS,
  type FacebookAd,
  type MarketingAssetType,
  type MarketingTone,
  type MetaPlatform,
} from "@/features/marketing/types";
import { getErrorMessage } from "@/lib/api/errors";
import { formatNumber, formatRelative } from "@/lib/utils/format";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <Button
      type="button"
      size="sm"
      variant="outline"
      onClick={async () => {
        await navigator.clipboard.writeText(text);
        setCopied(true);
        window.setTimeout(() => setCopied(false), 1500);
      }}
    >
      {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
      {copied ? "Copied" : "Copy"}
    </Button>
  );
}

function GeneratorForm() {
  const type = useMarketingStore((s) => s.type);
  const prompt = useMarketingStore((s) => s.prompt);
  const tone = useMarketingStore((s) => s.tone);
  const setType = useMarketingStore((s) => s.setType);
  const setPrompt = useMarketingStore((s) => s.setPrompt);
  const setTone = useMarketingStore((s) => s.setTone);
  const generate = useGenerateMarketingAsset();

  return (
    <form
      className="border-border bg-card space-y-4 rounded-xl border p-4 md:p-6"
      onSubmit={(event) => {
        event.preventDefault();
        if (!prompt.trim()) return;
        generate.mutate({ type, prompt: prompt.trim(), tone });
      }}
    >
      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="asset-type">Type</Label>
          <Select
            id="asset-type"
            value={type}
            onChange={(e) => setType(e.target.value as MarketingAssetType)}
          >
            {(Object.keys(ASSET_TYPE_LABELS) as MarketingAssetType[]).map((key) => (
              <option key={key} value={key}>
                {ASSET_TYPE_LABELS[key]}
              </option>
            ))}
          </Select>
        </div>
        <div className="space-y-2">
          <Label htmlFor="asset-tone">Tone</Label>
          <Select
            id="asset-tone"
            value={tone}
            onChange={(e) => setTone(e.target.value as MarketingTone)}
          >
            {(Object.keys(TONE_LABELS) as MarketingTone[]).map((key) => (
              <option key={key} value={key}>
                {TONE_LABELS[key]}
              </option>
            ))}
          </Select>
        </div>
      </div>
      <div className="space-y-2">
        <Label htmlFor="asset-prompt">Prompt</Label>
        <Textarea
          id="asset-prompt"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Describe the audience, offer, and goal…"
          className="min-h-[120px]"
          required
        />
      </div>
      <Button type="submit" disabled={generate.isPending || !prompt.trim()}>
        {generate.isPending ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <Sparkles className="h-4 w-4" />
        )}
        Generate
      </Button>
    </form>
  );
}

function AssetGallery() {
  const { data = [], isLoading, isError, refetch } = useMarketingAssets();

  if (isLoading) {
    return (
      <div className="space-y-3">
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-36 w-full rounded-xl" />
        ))}
      </div>
    );
  }

  if (isError) {
    return (
      <EmptyState
        icon={Megaphone}
        title="Couldn’t load assets"
        description="Try again shortly."
        actionLabel="Retry"
        onAction={() => void refetch()}
      />
    );
  }

  if (data.length === 0) {
    return (
      <EmptyState
        icon={Megaphone}
        title="No generated content yet"
        description="Use the generator to create your first asset."
      />
    );
  }

  return (
    <ul className="space-y-3">
      {data.map((asset) => (
        <li key={asset.id} className="border-border bg-card rounded-xl border p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-foreground font-medium">{asset.title}</h3>
              <Badge variant="secondary">{ASSET_TYPE_LABELS[asset.type]}</Badge>
              {asset.tone ? <Badge variant="outline">{TONE_LABELS[asset.tone]}</Badge> : null}
            </div>
            <div className="flex items-center gap-2">
              <span className="text-muted-foreground text-xs">
                {formatRelative(asset.createdAt)}
              </span>
              <CopyButton text={asset.content} />
            </div>
          </div>
          <pre className="bg-muted/40 text-foreground whitespace-pre-wrap rounded-lg p-3 text-sm leading-relaxed">
            {asset.content}
          </pre>
        </li>
      ))}
    </ul>
  );
}

function CampaignsList() {
  const { data = [], isLoading, isError, refetch } = useCampaigns();

  if (isLoading) {
    return <Skeleton className="h-40 w-full rounded-xl" />;
  }

  if (isError) {
    return (
      <EmptyState
        icon={Megaphone}
        title="Couldn’t load campaigns"
        description="Try again shortly."
        actionLabel="Retry"
        onAction={() => void refetch()}
      />
    );
  }

  if (data.length === 0) {
    return (
      <EmptyState
        icon={Megaphone}
        title="No campaigns"
        description="Campaigns will appear here once created."
      />
    );
  }

  return (
    <ul className="space-y-3">
      {data.map((campaign) => (
        <li
          key={campaign.id}
          className="border-border bg-card flex flex-col gap-2 rounded-xl border p-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-medium">{campaign.name}</h3>
              <Badge
                variant={
                  campaign.status === "active"
                    ? "success"
                    : campaign.status === "paused"
                      ? "warning"
                      : "secondary"
                }
              >
                {campaign.status}
              </Badge>
            </div>
            <p className="text-muted-foreground mt-1 text-sm">
              {campaign.channel ?? "Channel TBD"}
              {campaign.startDate ? ` · ${campaign.startDate}` : ""}
              {campaign.endDate ? ` → ${campaign.endDate}` : ""}
            </p>
          </div>
          <p className="text-muted-foreground text-xs">
            Updated {formatRelative(campaign.updatedAt)}
          </p>
        </li>
      ))}
    </ul>
  );
}

function SocialConnectionsPanel() {
  const { data = [], isLoading } = useSocialConnections();
  const metaStatus = useMetaOAuthStatus();
  const startMeta = useStartMetaOAuth();
  const connect = useConnectSocial();
  const disconnect = useDisconnectSocial();
  const [startMessage, setStartMessage] = useState<string | null>(null);
  const [platform, setPlatform] = useState<MetaPlatform>("facebook");
  const [accountName, setAccountName] = useState("");
  const [accountId, setAccountId] = useState("");
  const [accessToken, setAccessToken] = useState("");

  const status = metaStatus.data;

  function handleMetaConnect() {
    setStartMessage(null);
    startMeta.mutate(undefined, {
      onSuccess: (result) => {
        if (result.oauthUrl) {
          window.location.assign(result.oauthUrl);
          return;
        }
        setStartMessage(
          result.message || "Meta sign-in is not configured on this API deployment yet.",
        );
      },
      onError: (error) => setStartMessage(getErrorMessage(error)),
    });
  }

  return (
    <div className="space-y-4">
      <div className="border-border bg-card space-y-3 rounded-xl border p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="max-w-2xl">
            <p className="text-foreground flex items-center gap-2 text-sm font-semibold">
              <MessageCircle className="text-primary h-4 w-4" aria-hidden />
              Connect your own Meta / WhatsApp account
            </p>
            <p className="text-muted-foreground mt-1 text-sm">
              Authorize your Facebook Pages, Instagram Business accounts, and WhatsApp Business
              phone numbers with Meta sign-in. Access tokens are stored encrypted, and live posts go
              only to the assets you approve.
            </p>
          </div>
          <Button
            type="button"
            onClick={handleMetaConnect}
            disabled={!status?.configured || startMeta.isPending}
          >
            {startMeta.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
            ) : (
              <ExternalLink className="h-4 w-4" aria-hidden />
            )}
            Connect Meta / WhatsApp
          </Button>
        </div>

        {metaStatus.isLoading ? (
          <p className="text-muted-foreground text-xs">Checking Meta sign-in configuration…</p>
        ) : null}

        {status && !status.configured ? (
          <div
            role="status"
            className="rounded-lg border border-amber-300/60 bg-amber-50 px-3 py-2 text-xs leading-relaxed text-amber-900 dark:border-amber-400/30 dark:bg-amber-400/10 dark:text-amber-100"
          >
            Meta sign-in is not configured yet on this deployment. Set{" "}
            <code className="font-mono">
              {status.missing.length ? status.missing.join(", ") : "META_APP_ID, META_APP_SECRET"}
            </code>{" "}
            on the API, register the redirect URI{" "}
            <code className="break-all font-mono">{status.redirectUri}</code> in the Meta app, then
            reload this page. You can still connect a verified account with an existing Graph token
            below.
          </div>
        ) : null}

        {status && status.configured ? (
          <p className="text-muted-foreground text-xs">
            Redirect URI registered in your Meta app:{" "}
            <code className="break-all font-mono">{status.redirectUri}</code>
          </p>
        ) : null}

        {startMessage ? (
          <p
            role="alert"
            className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:bg-rose-500/10 dark:text-rose-200"
          >
            {startMessage}
          </p>
        ) : null}
      </div>

      {isLoading ? (
        <Skeleton className="h-24 w-full rounded-xl" />
      ) : data.length === 0 ? (
        <EmptyState
          icon={Megaphone}
          title="No Meta or WhatsApp accounts connected"
          description="Use Connect Meta / WhatsApp to authorize your Pages, Instagram account, and WhatsApp phone numbers."
        />
      ) : (
        <ul className="space-y-2">
          {data.map((conn) => {
            const live = Boolean(conn.metadata?.live_graph);
            return (
              <li
                key={conn.id}
                className="border-border bg-card flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-3"
              >
                <div>
                  <p className="text-foreground flex items-center gap-2 font-medium">
                    {conn.accountName}
                    <Badge variant="secondary">{conn.platform}</Badge>
                    {live ? (
                      <Badge variant="outline" className="gap-1">
                        <ShieldCheck className="h-3 w-3" aria-hidden />
                        Live Graph
                      </Badge>
                    ) : null}
                  </p>
                  <p className="text-muted-foreground mt-0.5 text-xs">
                    {conn.status}
                    {conn.accountId ? ` · ID ${conn.accountId}` : ""}
                    {conn.metadata?.source ? ` · ${String(conn.metadata.source)}` : ""}
                  </p>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => disconnect.mutate(conn.id)}
                  disabled={disconnect.isPending}
                >
                  Disconnect
                </Button>
              </li>
            );
          })}
        </ul>
      )}

      <details className="border-border bg-card rounded-xl border p-4">
        <summary className="text-foreground cursor-pointer text-sm font-medium">
          Advanced: connect with an existing Graph token
        </summary>
        <p className="text-muted-foreground mt-2 text-xs leading-relaxed">
          For operators with a long-lived Page, Instagram, or WhatsApp token. Novixa verifies the
          token against Meta Graph before saving it; placeholder tokens are rejected.
        </p>
        <form
          className="mt-3 space-y-3"
          onSubmit={(event) => {
            event.preventDefault();
            if (!accountId.trim() || !accessToken.trim()) return;
            connect.mutate(
              {
                platform,
                accountName: accountName.trim() || undefined,
                accountId: accountId.trim(),
                accessToken: accessToken.trim(),
              },
              {
                onSuccess: () => {
                  setAccountName("");
                  setAccountId("");
                  setAccessToken("");
                },
              },
            );
          }}
        >
          <div className="grid gap-3 md:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="social-platform">Platform</Label>
              <Select
                id="social-platform"
                value={platform}
                onChange={(e) => setPlatform(e.target.value as MetaPlatform)}
              >
                {META_SOCIAL_PLATFORMS.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="social-account">Account / page name (optional)</Label>
              <Input
                id="social-account"
                value={accountName}
                onChange={(e) => setAccountName(e.target.value)}
                placeholder="e.g. Novixa HQ"
              />
            </div>
            <div className="space-y-1.5 md:col-span-2">
              <Label htmlFor="social-account-id">
                {platform === "whatsapp"
                  ? "WhatsApp phone number ID"
                  : platform === "instagram"
                    ? "Instagram Business account ID"
                    : "Facebook Page ID"}
              </Label>
              <Input
                id="social-account-id"
                value={accountId}
                onChange={(e) => setAccountId(e.target.value)}
                placeholder="Numeric Meta asset ID"
                autoComplete="off"
                required
              />
            </div>
            <div className="space-y-1.5 md:col-span-2">
              <Label htmlFor="social-token">Meta Graph access token</Label>
              <Input
                id="social-token"
                type="password"
                value={accessToken}
                onChange={(e) => setAccessToken(e.target.value)}
                placeholder="Real Graph API token (validated before saving)"
                autoComplete="off"
                required
              />
            </div>
          </div>
          <Button
            type="submit"
            variant="outline"
            disabled={connect.isPending || !accountId.trim() || !accessToken.trim()}
          >
            {connect.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
            ) : (
              <KeyRound className="h-4 w-4" aria-hidden />
            )}
            Verify &amp; connect token
          </Button>
        </form>
      </details>
    </div>
  );
}

function usd(value: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(value);
}

function FacebookAdCard({ ad }: { ad: FacebookAd }) {
  const refresh = useRefreshFacebookAd();
  const update = useUpdateFacebookAd();
  const [externalId, setExternalId] = useState(ad.externalAdId || ad.metrics.external_ad_id || "");
  const isLive = ad.metrics.performance === "live";
  const isUnavailable =
    ad.metrics.performance === "unavailable" || Boolean(ad.metrics.unavailable_reason);

  return (
    <li className="border-border bg-card space-y-3 rounded-xl border p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-medium">{ad.name}</h3>
          <Badge variant="secondary">{ad.status}</Badge>
          {ad.automationEnabled ? <Badge variant="outline">Automation</Badge> : null}
          <Badge variant={isLive ? "success" : isUnavailable ? "warning" : "secondary"}>
            {isLive ? "Live Meta metrics" : isUnavailable ? "Metrics unavailable" : "Not synced"}
          </Badge>
        </div>
      </div>
      <pre className="bg-muted/40 whitespace-pre-wrap rounded-lg p-3 text-sm">{ad.caption}</pre>

      {isLive ? (
        <div className="text-muted-foreground grid grid-cols-2 gap-2 text-xs sm:grid-cols-6">
          <span>Reach: {formatNumber(ad.metrics.reach ?? 0)}</span>
          <span>Impressions: {formatNumber(ad.metrics.impressions ?? 0)}</span>
          <span>Clicks: {formatNumber(ad.metrics.clicks ?? 0)}</span>
          <span>Leads: {formatNumber(ad.metrics.leads ?? 0)}</span>
          <span>Spend: {usd(ad.metrics.spend ?? 0)}</span>
          <span>Budget used: {ad.metrics.progress ?? 0}%</span>
        </div>
      ) : isUnavailable ? (
        <p
          role="status"
          className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-800 dark:text-amber-200"
        >
          {ad.metrics.unavailable_reason ||
            "Live Meta insights are unavailable for this ad. No metrics were fabricated."}
        </p>
      ) : (
        <p className="text-muted-foreground text-xs">
          Metrics have not been synced from Meta yet. Link the Meta Ads Manager ad ID and refresh to
          load live insights.
        </p>
      )}

      {isLive && ad.metrics.updated_at ? (
        <p className="text-muted-foreground text-xs">
          Last synced {formatRelative(ad.metrics.updated_at)}
        </p>
      ) : null}

      <div className="border-border flex flex-wrap items-end gap-2 border-t pt-3">
        <div className="min-w-[220px] flex-1 space-y-1">
          <Label htmlFor={`ad-external-${ad.id}`} className="text-xs">
            Meta Ads Manager ad ID
          </Label>
          <Input
            id={`ad-external-${ad.id}`}
            value={externalId}
            onChange={(e) => setExternalId(e.target.value)}
            placeholder="e.g. 120210000000000000"
          />
        </div>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={update.isPending}
          onClick={() => update.mutate({ id: ad.id, payload: { externalAdId: externalId.trim() } })}
        >
          Link ad ID
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={refresh.isPending}
          onClick={() => refresh.mutate(ad.id)}
        >
          {refresh.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Refresh metrics
        </Button>
      </div>
      <p className="text-muted-foreground text-[11px]">
        Live reach, clicks, and leads come from Meta Graph insights and require a connected Facebook
        Page with the ads_read permission.
      </p>
    </li>
  );
}

function FacebookAdsPanel() {
  const { data = [], isLoading } = useFacebookAds();
  const createAd = useCreateFacebookAd();
  const [name, setName] = useState("");
  const [captionPrompt, setCaptionPrompt] = useState("");
  const [target, setTarget] = useState("");
  const [externalAdId, setExternalAdId] = useState("");
  const [automation, setAutomation] = useState(true);

  return (
    <div className="space-y-4">
      <form
        className="border-border bg-card space-y-3 rounded-xl border p-4"
        onSubmit={(e) => {
          e.preventDefault();
          if (!captionPrompt.trim()) return;
          createAd.mutate(
            {
              name: name.trim() || "Facebook Ad",
              captionPrompt: captionPrompt.trim(),
              targetAudience: target.trim(),
              automationEnabled: automation,
              status: "scheduled",
              externalAdId: externalAdId.trim() || undefined,
            },
            {
              onSuccess: () => {
                setName("");
                setCaptionPrompt("");
                setTarget("");
                setExternalAdId("");
              },
            },
          );
        }}
      >
        <p className="text-muted-foreground text-sm">
          Generate ad captions with AI and schedule campaigns. Performance metrics are read from
          Meta Graph only when a Meta ad ID and connected Page token are available; otherwise they
          are shown as unavailable.
        </p>
        <div className="grid gap-3 md:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="ad-name">Ad name</Label>
            <Input id="ad-name" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="ad-target">Target audience</Label>
            <Input
              id="ad-target"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              placeholder="SMBs in West Africa, 25–45"
            />
          </div>
          <div className="space-y-1.5 md:col-span-2">
            <Label htmlFor="ad-external">Meta Ads Manager ad ID (optional)</Label>
            <Input
              id="ad-external"
              value={externalAdId}
              onChange={(e) => setExternalAdId(e.target.value)}
              placeholder="120210000000000000"
            />
            <p className="text-muted-foreground text-xs">
              Needed to fetch live insights from Meta Graph for this ad.
            </p>
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="ad-prompt">Caption prompt</Label>
          <Textarea
            id="ad-prompt"
            value={captionPrompt}
            onChange={(e) => setCaptionPrompt(e.target.value)}
            placeholder={`Promote our ${DEFAULT_TRIAL.days}-day trial…`}
            required
          />
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={automation}
            onChange={(e) => setAutomation(e.target.checked)}
          />
          Enable automation & lead capture
        </label>
        <Button type="submit" disabled={createAd.isPending || !captionPrompt.trim()}>
          {createAd.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Create Facebook ad
        </Button>
      </form>

      {isLoading ? (
        <Skeleton className="h-32 w-full rounded-xl" />
      ) : data.length === 0 ? (
        <EmptyState
          icon={Megaphone}
          title="No Facebook ads yet"
          description="Create an ad with a caption prompt to get started."
        />
      ) : (
        <ul className="space-y-3">
          {data.map((ad) => (
            <FacebookAdCard key={ad.id} ad={ad} />
          ))}
        </ul>
      )}
    </div>
  );
}

function PublishPanel() {
  const { data = [], isLoading } = useSocialPosts();
  const publish = usePublishSocialPost();
  const [content, setContent] = useState("");
  const [platforms, setPlatforms] = useState<string[]>(["facebook", "instagram", "whatsapp"]);
  const [includeWhatsapp, setIncludeWhatsapp] = useState(true);
  const [mediaUrl, setMediaUrl] = useState("");
  const [whatsappTo, setWhatsappTo] = useState("");

  const selected = new Set(platforms);
  if (includeWhatsapp) selected.add("whatsapp");
  const needsImage = selected.has("instagram");
  const needsRecipient = selected.has("whatsapp");
  const canSubmit =
    content.trim().length > 0 &&
    selected.size > 0 &&
    (!needsImage || mediaUrl.trim().length > 0) &&
    (!needsRecipient || whatsappTo.trim().length > 0);

  function togglePlatform(id: string) {
    setPlatforms((prev) => (prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]));
  }

  return (
    <div className="space-y-4">
      <form
        className="border-border bg-card space-y-3 rounded-xl border p-4"
        onSubmit={(e) => {
          e.preventDefault();
          if (!canSubmit) return;
          publish.mutate(
            {
              content: content.trim(),
              platforms,
              includeWhatsapp,
              mediaUrls: mediaUrl.trim() ? [mediaUrl.trim()] : [],
              whatsappTo: whatsappTo.trim(),
            },
            { onSuccess: () => setContent("") },
          );
        }}
      >
        <p className="text-muted-foreground text-sm">
          Publish to your connected Meta / WhatsApp channels. Each channel reports the real Graph
          result; failures are shown and never simulated.
        </p>
        <div className="space-y-1.5">
          <Label htmlFor="post-content">Content</Label>
          <Textarea
            id="post-content"
            value={content}
            onChange={(e) => setContent(e.target.value)}
            className="min-h-[120px]"
            required
          />
        </div>
        <div className="space-y-1.5">
          <span className="text-sm font-medium">Channels</span>
          <div className="flex flex-wrap gap-2">
            {META_SOCIAL_PLATFORMS.map((p) => (
              <Button
                key={p.id}
                type="button"
                size="sm"
                variant={platforms.includes(p.id) ? "default" : "outline"}
                aria-pressed={platforms.includes(p.id)}
                onClick={() => togglePlatform(p.id)}
              >
                {p.label}
              </Button>
            ))}
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={includeWhatsapp}
            onChange={(e) => setIncludeWhatsapp(e.target.checked)}
          />
          Also send to WhatsApp Business
        </label>
        {needsImage ? (
          <div className="space-y-1.5">
            <Label htmlFor="post-media-url">Public image URL for Instagram</Label>
            <Input
              id="post-media-url"
              type="url"
              value={mediaUrl}
              onChange={(e) => setMediaUrl(e.target.value)}
              placeholder="https://cdn.example.com/post.png"
              required
            />
            <p className="text-muted-foreground text-xs">
              Instagram requires a publicly reachable image URL.
            </p>
          </div>
        ) : null}
        {needsRecipient ? (
          <div className="space-y-1.5">
            <Label htmlFor="post-whatsapp-to">WhatsApp recipient phone number</Label>
            <Input
              id="post-whatsapp-to"
              value={whatsappTo}
              onChange={(e) => setWhatsappTo(e.target.value)}
              placeholder="+231770000000"
              inputMode="tel"
              required
            />
            <p className="text-muted-foreground text-xs">
              Use international format. Meta only allows free-form text within the 24-hour customer
              service window; outside it, use an approved template in Meta Business Manager.
            </p>
          </div>
        ) : null}
        <Button type="submit" disabled={publish.isPending || !canSubmit}>
          {publish.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Publish now
        </Button>
      </form>

      {isLoading ? (
        <Skeleton className="h-24 w-full rounded-xl" />
      ) : data.length === 0 ? (
        <EmptyState
          icon={Megaphone}
          title="No posts yet"
          description="Publish once to see per-channel delivery results."
        />
      ) : (
        <ul className="space-y-3">
          {data.map((post) => (
            <li key={post.id} className="border-border bg-card rounded-xl border p-4">
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <Badge variant={post.status === "published" ? "default" : "secondary"}>
                  {post.status}
                </Badge>
                <span className="text-muted-foreground text-xs">
                  {post.platforms.join(", ")}
                  {post.publishedAt ? ` · ${formatRelative(post.publishedAt)}` : ""}
                </span>
              </div>
              <pre className="whitespace-pre-wrap text-sm">{post.content}</pre>
              {Object.keys(post.results).length > 0 ? (
                <ul className="mt-3 space-y-1.5">
                  {Object.entries(post.results).map(([channel, result]) => (
                    <li key={channel} className="bg-muted/40 rounded-lg px-3 py-2 text-xs">
                      <span className="text-foreground font-semibold">{channel}:</span>{" "}
                      {result.ok ? (
                        <span className="text-emerald-700 dark:text-emerald-300">Published</span>
                      ) : (
                        <span className="text-rose-700 dark:text-rose-300">
                          {result.error || "failed"}
                        </span>
                      )}
                      {result.accounts?.map((account, index) => (
                        <span
                          key={`${channel}-${account.accountId || index}`}
                          className="text-muted-foreground mt-1 block"
                        >
                          {account.account || account.accountId || `Account ${index + 1}`}:{" "}
                          {account.ok
                            ? `id ${account.externalId || "returned"}`
                            : `${account.error || "failed"}${
                                account.detail ? ` — ${account.detail}` : ""
                              }`}
                        </span>
                      ))}
                      {!result.accounts?.length && result.detail ? (
                        <span className="text-muted-foreground mt-1 block">{result.detail}</span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function MarketingStudio() {
  return (
    <div>
      <PageHeader
        title="Marketing Studio"
        description="Connect your own Meta Pages, Instagram Business account, and WhatsApp Business number, publish with real per-channel results, and generate channel-ready copy."
      />
      <Tabs defaultValue="social">
        <TabsList className="flex h-auto flex-wrap gap-1">
          <TabsTrigger value="social">Social connect</TabsTrigger>
          <TabsTrigger value="facebook">Facebook ads</TabsTrigger>
          <TabsTrigger value="publish">Publish</TabsTrigger>
          <TabsTrigger value="generate">Generate</TabsTrigger>
          <TabsTrigger value="assets">Assets</TabsTrigger>
          <TabsTrigger value="campaigns">Campaigns</TabsTrigger>
        </TabsList>
        <TabsContent value="social" className="space-y-6">
          <SocialConnectionsPanel />
        </TabsContent>
        <TabsContent value="facebook" className="space-y-6">
          <FacebookAdsPanel />
        </TabsContent>
        <TabsContent value="publish" className="space-y-6">
          <PublishPanel />
        </TabsContent>
        <TabsContent value="generate" className="space-y-6">
          <GeneratorForm />
          <AssetGallery />
        </TabsContent>
        <TabsContent value="assets">
          <AssetGallery />
        </TabsContent>
        <TabsContent value="campaigns">
          <CampaignsList />
        </TabsContent>
      </Tabs>
    </div>
  );
}
