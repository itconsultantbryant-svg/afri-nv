import Link from "next/link";
import { Logo } from "@/components/shared/logo";
import { siteConfig } from "@/config/site";
import { ROUTES } from "@/lib/constants";

const columns = [
  {
    title: "Product",
    links: [
      { href: "/#product", label: "Features" },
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
      { href: "mailto:hello@novixa.ai", label: "Contact" },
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

  return (
    <footer className="border-t border-border/80 bg-muted/80">
      <div className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <div className="grid gap-10 md:grid-cols-[1.3fr_2fr]">
          <div className="max-w-sm space-y-4">
            <Logo size="md" />
            <p className="text-sm leading-relaxed text-muted-foreground">{siteConfig.description}</p>
            <p className="text-xs text-muted-foreground">
              Built in Liberia for teams everywhere. USD pricing; local payment options appear when
              available.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-4">
            {columns.map((column) => (
              <div key={column.title}>
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
                  {column.title}
                </p>
                <ul className="mt-3 space-y-2">
                  {column.links.map((link) => (
                    <li key={`${column.title}-${link.label}`}>
                      <Link
                        href={link.href}
                        className="text-sm text-muted-foreground transition hover:text-foreground"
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
      <div className="border-t border-border/80">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-5 py-5 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <p>
            © {year} {siteConfig.name}. All rights reserved.
          </p>
          <p>Founded by Samson Bryant · AI business operating system</p>
        </div>
      </div>
    </footer>
  );
}
