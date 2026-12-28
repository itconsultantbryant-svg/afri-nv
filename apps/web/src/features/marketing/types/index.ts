export type MarketingAssetType =
  | "facebook"
  | "instagram"
  | "linkedin"
  | "twitter"
  | "blog"
  | "seo"
  | "email"
  | "landing_page"
  | "product_description"
  | "ads";

export type MarketingTone = "professional" | "friendly" | "bold" | "playful" | "urgent";

export type MarketingAsset = {
  id: string;
  type: MarketingAssetType;
  title: string;
  content: string;
  prompt?: string;
  tone?: MarketingTone;
  createdAt: string;
};

export type MarketingCampaign = {
  id: string;
  name: string;
  status: "draft" | "active" | "paused" | "completed";
  channel?: string;
  startDate?: string | null;
  endDate?: string | null;
  createdAt: string;
  updatedAt: string;
};

export type GenerateMarketingInput = {
  type: MarketingAssetType;
  prompt: string;
  tone: MarketingTone;
};

export type SocialPlatform =
  "facebook" | "instagram" | "linkedin" | "twitter" | "tiktok" | "youtube" | "whatsapp";

/** Channels with live Meta Graph / WhatsApp Cloud publishing support. */
export type MetaPlatform = "facebook" | "instagram" | "whatsapp";

export type SocialConnection = {
  id: string;
  platform: SocialPlatform | string;
  accountName: string;
  accountId?: string;
  status: string;
  metadata?: Record<string, unknown>;
  createdAt: string;
};

export type MetaOAuthStatus = {
  configured: boolean;
  missing: string[];
  redirectUri: string;
  scopes: string[];
  message: string;
};

export type MetaOAuthStart = {
  configured: boolean;
  oauthUrl: string;
  redirectUri: string;
  message: string;
};

export type MetaOAuthResult = {
  connectedCount: number;
  connections: SocialConnection[];
  warnings: string[];
  longLivedToken: boolean;
  message: string;
};

export type PublishChannelAccountResult = {
  ok: boolean;
  liveGraph?: boolean;
  account?: string;
  accountId?: string;
  externalId?: string;
  publishedAt?: string;
  error?: string;
  detail?: string;
};

export type PublishChannelResult = {
  ok: boolean;
  liveGraph?: boolean;
  accounts?: PublishChannelAccountResult[];
  error?: string;
  detail?: string;
};

export type FacebookAdMetrics = {
  reach?: number;
  leads?: number;
  impressions?: number;
  clicks?: number;
  spend?: number;
  progress?: number;
  performance?: string;
  unavailable_reason?: string;
  external_ad_id?: string | null;
  updated_at?: string;
};

export type FacebookAd = {
  id: string;
  name: string;
  captionPrompt: string;
  caption: string;
  status: string;
  scheduledAt?: string | null;
  automationEnabled: boolean;
  targetAudience: Record<string, unknown>;
  budgetCents: number;
  currency: string;
  externalAdId: string;
  metrics: FacebookAdMetrics;
  createdAt: string;
  updatedAt: string;
};

export type FacebookAdRefreshResult = {
  ad: FacebookAd;
  available: boolean;
  reason?: string;
};

export type UpdateFacebookAdInput = {
  externalAdId?: string;
  name?: string;
  status?: string;
};

export type SocialPost = {
  id: string;
  content: string;
  platforms: string[];
  includeWhatsapp: boolean;
  status: string;
  results: Record<string, PublishChannelResult>;
  publishedAt?: string | null;
  createdAt: string;
};

export type ConnectSocialInput = {
  platform: MetaPlatform;
  accountName?: string;
  accountId: string;
  accessToken: string;
};

export type CreateFacebookAdInput = {
  name: string;
  captionPrompt: string;
  targetAudience?: string;
  budgetCents?: number;
  automationEnabled?: boolean;
  scheduledAt?: string;
  status?: string;
  externalAdId?: string;
};

export type PublishSocialPostInput = {
  content: string;
  platforms: string[];
  includeWhatsapp?: boolean;
  mediaUrls?: string[];
  whatsappTo?: string;
};

export const ASSET_TYPE_LABELS: Record<MarketingAssetType, string> = {
  facebook: "Facebook",
  instagram: "Instagram",
  linkedin: "LinkedIn",
  twitter: "Twitter / X",
  blog: "Blog",
  seo: "SEO",
  email: "Email",
  landing_page: "Landing Page",
  product_description: "Product Description",
  ads: "Ads",
};

export const TONE_LABELS: Record<MarketingTone, string> = {
  professional: "Professional",
  friendly: "Friendly",
  bold: "Bold",
  playful: "Playful",
  urgent: "Urgent",
};

export const SOCIAL_PLATFORMS: { id: SocialPlatform; label: string }[] = [
  { id: "facebook", label: "Facebook" },
  { id: "instagram", label: "Instagram" },
  { id: "linkedin", label: "LinkedIn" },
  { id: "twitter", label: "X / Twitter" },
  { id: "tiktok", label: "TikTok" },
  { id: "youtube", label: "YouTube" },
  { id: "whatsapp", label: "WhatsApp Business" },
];

/** Channels that can be connected and published live through Meta. */
export const META_SOCIAL_PLATFORMS: { id: MetaPlatform; label: string }[] = [
  { id: "facebook", label: "Facebook Page" },
  { id: "instagram", label: "Instagram Business" },
  { id: "whatsapp", label: "WhatsApp Business" },
];
