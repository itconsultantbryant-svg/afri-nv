import Link from "next/link";
import { Mail, MessageCircle } from "lucide-react";
import { Logo } from "@/components/shared/logo";
import { siteConfig } from "@/config/site";
import { ROUTES } from "@/lib/constants";

const columns = [
  {
    title: "Product",
    links: [
      { href: "/#product", label: "Outcomes" },
      { href: "/#how-it-works", label: "How it works" },
      { href: "/#demo", label: "Interactive demo" },
      { href: "/pricing", label: "Pricing" },
    ],
  },
  {
    title: "Company",
    links: [
      { href: ROUTES.about, label: "About" },
      { href: "/#setup", label: "Assisted setup" },
      { href: "/#faq", label: "FAQ" },
      { href: "/security-and-data", label: "Security & Data" },
    ],
  },
  {
    title: "Account",
    links: [
      { href: ROUTES.login, label: "Sign in" },
      { href: ROUTES.register, label: "Start free trial" },
      { href: ROUTES.billing, label: "Billing" },
      { href: ROUTES.settings, label: "Settings" },
    ],
  },
  {
    title: "Legal",
    links: [
      { href: "/privacy", label: "Privacy" },
      { href: "/terms", label: "Terms" },
      { href: "/refund-policy", label: "Refunds" },
    ],
  },
] as const;

export function Footer() {
  const year = new Date().getFullYear();
  const whatsappUrl = `https://wa.me/${siteConfig.support.whatsappNumber}`;

  return (
    <footer className="border-border bg-muted/80 border-t">
      <div className="mx-auto max-w-6xl px-5 py-12 sm:px-8">
        <div className="grid gap-10 md:grid-cols-[1.3fr_2fr]">
          <div className="max-w-sm space-y-4">
            <Logo size="md" />
            <p className="text-muted-foreground text-sm leading-relaxed">
              {siteConfig.description}
            </p>
            <p className="text-muted-foreground text-xs leading-relaxed">
              Built in Liberia for teams everywhere. USD pricing; local payment options appear when
              available.
            </p>
            <div className="flex flex-wrap gap-2">
              <a
                href={`mailto:${siteConfig.support.email}`}
                className="border-border bg-card text-foreground hover:border-foreground/40 focus-visible:ring-ring inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
              >
                <Mail className="text-primary h-3.5 w-3.5" aria-hidden />
                {siteConfig.support.email}
              </a>
              <a
                href={whatsappUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="border-border bg-card text-foreground hover:border-foreground/40 focus-visible:ring-ring inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
              >
                <MessageCircle className="text-primary h-3.5 w-3.5" aria-hidden />
                WhatsApp {siteConfig.support.whatsappDisplay}
              </a>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-4">
            {columns.map((column) => (
              <div key={column.title}>
                <p className="text-muted-foreground text-xs font-semibold uppercase tracking-[0.16em]">
                  {column.title}
                </p>
                <ul className="mt-3 space-y-2">
                  {column.links.map((link) => (
                    <li key={`${column.title}-${link.label}`}>
                      <Link
                        href={link.href}
                        className="text-muted-foreground hover:text-foreground focus-visible:ring-ring rounded-sm text-sm transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
                      >
                        {link.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </div>
      <div className="border-border border-t">
        <div className="text-muted-foreground mx-auto flex max-w-6xl flex-col gap-2 px-5 py-4 text-xs sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <p>
            © {year} {siteConfig.name}. All rights reserved.
          </p>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <a
              href="https://www.afrimindtech.com"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-foreground focus-visible:ring-ring rounded-sm underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2"
            >
              Powered By: AfriMind Tech &amp; AI Consulting Agency (AfriMind)
            </a>
            <a
              href={`mailto:${siteConfig.support.email}`}
              className="hover:text-foreground focus-visible:ring-ring rounded-sm underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2"
            >
              {siteConfig.support.email}
            </a>
            <a
              href={whatsappUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-foreground focus-visible:ring-ring rounded-sm underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2"
            >
              WhatsApp {siteConfig.support.whatsappDisplay}
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}
