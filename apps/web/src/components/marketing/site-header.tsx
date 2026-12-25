"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowRight, Menu } from "lucide-react";
import { Logo } from "@/components/shared/logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { cn } from "@/lib/utils/cn";
import { ROUTES } from "@/lib/constants";

const links = [
  { href: "/#product", label: "Product" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "/pricing", label: "Pricing" },
  { href: ROUTES.about, label: "About" },
] as const;

type MarketingHeaderProps = {
  variant?: "default" | "overlay";
};

export function MarketingHeader({ variant = "default" }: MarketingHeaderProps) {
  const pathname = usePathname();
  const overlay = variant === "overlay";
  const [open, setOpen] = useState(false);

  function isActive(href: string) {
    if (href === ROUTES.about) return pathname === ROUTES.about;
    if (href === "/pricing") return pathname === "/pricing";
    return false;
  }

  return (
    <header
      className={cn(
        "z-40 w-full",
        overlay
          ? "absolute inset-x-0 top-0"
          : "border-border/70 bg-card/80 sticky top-0 border-b backdrop-blur-xl",
      )}
    >
      <a
        href="#main-content"
        className="bg-foreground text-background sr-only rounded-full px-4 py-2 text-sm font-semibold focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50"
      >
        Skip to content
      </a>
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-5 sm:px-8">
        <Logo size="md" href={ROUTES.home} />
        <nav className="hidden items-center gap-1 md:flex" aria-label="Marketing">
          {links.map((link) => {
            const active = isActive(link.href);
            return (
              <Link
                key={link.href}
                href={link.href}
                className={cn(
                  "focus-visible:ring-ring focus-visible:ring-offset-background rounded-full px-3.5 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
                  active
                    ? "bg-foreground text-background"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )}
                aria-current={active ? "page" : undefined}
              >
                {link.label}
              </Link>
            );
          })}
        </nav>
        <div className="flex items-center gap-1.5 sm:gap-2">
          <ThemeToggle />
          <Link
            href={ROUTES.login}
            className="text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:ring-ring focus-visible:ring-offset-background hidden rounded-full px-3.5 py-2 text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 sm:inline-flex"
          >
            Sign in
          </Link>
          <Link
            href={ROUTES.register}
            className="hidden h-10 items-center gap-1.5 rounded-full bg-indigo-600 px-4 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 sm:inline-flex"
          >
            Start free trial
            <ArrowRight className="h-3.5 w-3.5" aria-hidden />
          </Link>

          <Sheet open={open} onOpenChange={setOpen}>
            <SheetTrigger asChild>
              <button
                type="button"
                className="hover:bg-muted text-foreground focus-visible:ring-ring focus-visible:ring-offset-background inline-flex h-10 w-10 items-center justify-center rounded-full transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 md:hidden"
                aria-label="Open menu"
              >
                <Menu className="h-5 w-5" aria-hidden />
              </button>
            </SheetTrigger>
            <SheetContent side="right" className="w-[min(100%,21rem)]">
              <SheetHeader>
                <SheetTitle>Novixa</SheetTitle>
                <SheetDescription>Product, pricing, and account.</SheetDescription>
              </SheetHeader>
              <nav className="mt-8 flex flex-col gap-1" aria-label="Mobile marketing">
                {links.map((link) => (
                  <Link
                    key={link.href}
                    href={link.href}
                    onClick={() => setOpen(false)}
                    className={cn(
                      "focus-visible:ring-ring focus-visible:ring-offset-background rounded-xl px-3 py-3 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
                      isActive(link.href)
                        ? "bg-foreground text-background"
                        : "text-muted-foreground hover:bg-muted hover:text-foreground",
                    )}
                  >
                    {link.label}
                  </Link>
                ))}
              </nav>
              <div className="mt-8 flex flex-col gap-2">
                <Link
                  href={ROUTES.login}
                  onClick={() => setOpen(false)}
                  className="border-border text-foreground focus-visible:ring-ring focus-visible:ring-offset-background inline-flex h-11 items-center justify-center rounded-full border text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
                >
                  Sign in
                </Link>
                <Link
                  href={ROUTES.register}
                  onClick={() => setOpen(false)}
                  className="focus-visible:ring-ring focus-visible:ring-offset-background inline-flex h-11 items-center justify-center rounded-full bg-indigo-600 text-sm font-semibold text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
                >
                  Start free trial
                </Link>
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  );
}
