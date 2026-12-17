"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { AlertTriangle, ArrowRight, Lightbulb, ShieldAlert, Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useActionInsights } from "@/features/dashboard/hooks/use-dashboard";
import type { ActionInsight } from "@/features/dashboard/types";
import { cn } from "@/lib/utils/cn";

const STORAGE_KEY = "novixa-proactive-dismissed";
const GLOBAL_REMINDER_MS = 15_000;
const SECTION_REMINDER_MS = 10_000;

function readDismissed(): string[] {
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed.map(String) : [];
  } catch {
    return [];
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
 * Non-blocking proactive assistant. Polls real workspace insights and surfaces
 * one actionable item at a time: a global reminder every 15s, and a section-
 * specific one after 10s on the matching page.
 */
export function ProactiveAssistant() {
  const pathname = usePathname();
  const { data: items = [] } = useActionInsights();
  const [dismissed, setDismissed] = useState<string[]>([]);
  const [visible, setVisible] = useState<ActionInsight | null>(null);
  const itemsRef = useRef<ActionInsight[]>([]);
  itemsRef.current = items;

  useEffect(() => {
    setDismissed(readDismissed());
  }, []);

  const section = pathname.split("/").filter(Boolean)[0] ?? "dashboard";
  const queue = useMemo(
    () => items.filter((item) => !dismissed.includes(item.id)),
    [items, dismissed],
  );
  const queueIds = queue.map((item) => item.id).join(",");

  // Global reminder: every 15 seconds, if nothing is showing.
  useEffect(() => {
    const tick = () => {
      setVisible((current) => {
        if (current) return current;
        const dismissedNow = readDismissed();
        return itemsRef.current.find((item) => !dismissedNow.includes(item.id)) ?? null;
      });
    };
    const timer = window.setInterval(tick, GLOBAL_REMINDER_MS);
    return () => window.clearInterval(timer);
  }, []);

  // Section reminder: 10 seconds after arriving on a section with actions.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      const dismissedNow = readDismissed();
      const sectionItem = itemsRef.current.find(
        (item) => item.section === section && !dismissedNow.includes(item.id),
      );
      if (sectionItem) setVisible(sectionItem);
    }, SECTION_REMINDER_MS);
    return () => window.clearTimeout(timer);
    // Re-arm when the route or the available queue changes.
  }, [pathname, section, queueIds]);

  const dismiss = useCallback((item: ActionInsight) => {
    setDismissed((current) => {
      const next = Array.from(new Set([...current, item.id]));
      try {
        window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(next));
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
