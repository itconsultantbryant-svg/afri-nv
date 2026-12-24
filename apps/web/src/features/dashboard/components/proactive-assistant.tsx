"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { AlertTriangle, ArrowRight, Lightbulb, ShieldAlert, Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useActionInsights } from "@/features/dashboard/hooks/use-dashboard";
import type { ActionInsight } from "@/features/dashboard/types";
import { cn } from "@/lib/utils/cn";

const DISMISS_KEY = "novixa-proactive-dismissed";
const SHOWN_DAY_KEY = "novixa-proactive-shown-day";
/** Give the dashboard insights a moment to load before surfacing a tip. */
const INITIAL_DELAY_MS = 4_000;

function todayKey(): string {
  const date = new Date();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

function readDismissed(): string[] {
  try {
    const raw = window.localStorage.getItem(DISMISS_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed.map(String).slice(-100) : [];
  } catch {
    return [];
  }
}

function hasShownToday(): boolean {
  try {
    return window.localStorage.getItem(SHOWN_DAY_KEY) === todayKey();
  } catch {
    return false;
  }
}

function markShownToday(): void {
  try {
    window.localStorage.setItem(SHOWN_DAY_KEY, todayKey());
  } catch {
    // storage can be unavailable; the in-memory state still prevents repeats
  }
}

const SEVERITY_STYLE = {
  critical: {
    icon: ShieldAlert,
    ring: "border-rose-300",
    chip: "bg-rose-100 text-rose-700",
    label: "Needs you now",
  },
  warning: {
    icon: AlertTriangle,
    ring: "border-amber-300",
    chip: "bg-amber-100 text-amber-800",
    label: "Worth your attention",
  },
  info: {
    icon: Lightbulb,
    ring: "border-primary/40",
    chip: "bg-accent text-primary",
    label: "AI suggestion",
  },
} as const;

/**
 * Non-blocking proactive assistant. Uses real workspace insights and surfaces
 * at most one actionable tip per day (never repeatedly in a session).
 */
export function ProactiveAssistant() {
  const pathname = usePathname();
  const { data: items = [] } = useActionInsights();
  const [dismissed, setDismissed] = useState<string[]>([]);
  const [visible, setVisible] = useState<ActionInsight | null>(null);
  const [shownThisMount, setShownThisMount] = useState(false);

  useEffect(() => {
    setDismissed(readDismissed());
    if (hasShownToday()) setShownThisMount(true);
  }, []);

  const section = pathname.split("/").filter(Boolean)[0] ?? "dashboard";
  const itemKey = items.map((item) => item.id).join(",");
  const queue = useMemo(
    () => items.filter((item) => !dismissed.includes(item.id)),
    [items, dismissed],
  );

  // Show one tip per day after a short delay. Prefer insight for current section.
  useEffect(() => {
    if (shownThisMount || visible || queue.length === 0) return;
    if (hasShownToday()) {
      setShownThisMount(true);
      return;
    }
    const timer = window.setTimeout(() => {
      if (document.visibilityState === "hidden") return;
      if (hasShownToday()) {
        setShownThisMount(true);
        return;
      }
      const dismissedNow = readDismissed();
      const available = items.filter((item) => !dismissedNow.includes(item.id));
      const pick = available.find((item) => item.section === section) ?? available[0] ?? null;
      if (!pick) return;
      markShownToday();
      setShownThisMount(true);
      setVisible(pick);
    }, INITIAL_DELAY_MS);
    return () => window.clearTimeout(timer);
    // Re-arm only when the insight queue or route actually changes.
  }, [itemKey, items, queue.length, section, shownThisMount, visible]);

  const dismiss = useCallback((item: ActionInsight) => {
    markShownToday();
    setDismissed((current) => {
      const next = Array.from(new Set([...current, item.id])).slice(-100);
      try {
        window.localStorage.setItem(DISMISS_KEY, JSON.stringify(next));
      } catch {
        // storage can be unavailable; keep the in-memory dismissal
      }
      return next;
    });
    setVisible(null);
  }, []);

  if (!visible) return null;
  const style = SEVERITY_STYLE[visible.severity];
  const Icon = style.icon;
  return (
    <aside
      className={cn(
        "bg-card fixed bottom-24 right-4 z-40 w-[min(22rem,calc(100vw-2rem))] rounded-2xl border p-4 shadow-2xl md:bottom-4",
        style.ring,
      )}
      role="status"
      aria-live="polite"
    >
      <div className="flex items-start gap-3">
        <span
          className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-xl", style.chip)}
        >
          <Icon className="h-[18px] w-[18px]" aria-hidden />
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-primary flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider">
            <Sparkles className="h-3 w-3" aria-hidden />
            AI Chief of Staff · {style.label}
          </p>
          <p className="mt-1 text-sm font-semibold">{visible.title}</p>
          <p className="text-muted-foreground mt-0.5 text-xs leading-relaxed">{visible.message}</p>
          <div className="mt-3 flex items-center gap-2">
            <Button asChild size="sm">
              <Link href={visible.href} onClick={() => dismiss(visible)}>
                {visible.action}
                <ArrowRight className="h-3.5 w-3.5" aria-hidden />
              </Link>
            </Button>
            <Button size="sm" variant="ghost" onClick={() => dismiss(visible)}>
              Later
            </Button>
          </div>
        </div>
        <button
          type="button"
          aria-label="Dismiss suggestion"
          onClick={() => dismiss(visible)}
          className="text-muted-foreground hover:text-foreground shrink-0"
        >
          <X className="h-4 w-4" aria-hidden />
        </button>
      </div>
    </aside>
  );
}
