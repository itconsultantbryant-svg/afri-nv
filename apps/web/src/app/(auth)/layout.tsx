import Link from "next/link";
import { Logo } from "@/components/shared/logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { siteConfig } from "@/config/site";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="bg-background relative min-h-screen overflow-hidden">
      <div
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_80%_60%_at_20%_-10%,rgba(129,140,248,0.28),transparent_60%),radial-gradient(ellipse_60%_50%_at_90%_10%,rgba(196,181,253,0.3),transparent_55%)]"
        aria-hidden
      />
      <div
        className="pointer-events-none absolute inset-0 bg-[linear-gradient(to_right,rgba(15,23,42,0.04)_1px,transparent_1px),linear-gradient(to_bottom,rgba(15,23,42,0.04)_1px,transparent_1px)] bg-[size:44px_44px] [mask-image:radial-gradient(ellipse_70%_60%_at_50%_10%,black,transparent)]"
        aria-hidden
      />

      <div className="relative z-10 flex min-h-screen flex-col">
        <header className="container flex h-16 items-center justify-between">
          <Logo />
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="text-muted-foreground hover:text-foreground hidden text-sm font-medium sm:inline"
            >
              Back to site
            </Link>
            <ThemeToggle />
          </div>
        </header>

        <main className="container flex flex-1 items-center justify-center py-10">
          <div className="w-full max-w-5xl">{children}</div>
        </main>

        <footer className="text-muted-foreground container py-6 text-center text-xs">
          <Link
            href="/"
            className="focus-visible:ring-ring underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2"
          >
            {siteConfig.name}
          </Link>
          <span aria-hidden> · </span>
          Secure accounts, clear plan terms, cancel anytime.
        </footer>
      </div>
    </div>
  );
}
