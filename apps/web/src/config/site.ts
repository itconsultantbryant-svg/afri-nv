import { APP_DESCRIPTION, APP_NAME, APP_URL } from "@/lib/constants";

export const siteConfig = {
  name: APP_NAME,
  description: APP_DESCRIPTION,
  url: APP_URL,
  ogImage: `${APP_URL}/og.png`,
  links: {
    twitter: "https://twitter.com/novixa",
    github: "https://github.com/novixa",
  },
  support: {
    email: process.env.NEXT_PUBLIC_SUPPORT_EMAIL || "contact@novixaai.site",
    whatsappNumber: (process.env.NEXT_PUBLIC_SUPPORT_WHATSAPP || "231775592486").replace(
      /[^\d]/g,
      "",
    ),
    whatsappDisplay: process.env.NEXT_PUBLIC_SUPPORT_WHATSAPP_DISPLAY || "+231 77 559 2486",
  },
  tagline: "Turn more leads into paying clients with AI.",
} as const;

export type SiteConfig = typeof siteConfig;
