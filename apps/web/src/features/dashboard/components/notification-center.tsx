"use client";

import { useEffect, useRef } from "react";
import { toast } from "sonner";
import { useNotifications } from "@/features/dashboard/hooks/use-dashboard";

const SEEN_KEY = "novixa-seen-notifications";

/**
 * Foreground real-time notifications. New alerts are polled from the API and
 * shown in-app plus as a native OS notification when the user allows it (works
 * on desktop browsers and Android; iOS shows the in-app toast).
 */
export function NotificationCenter() {
  const { data: notifications = [] } = useNotifications();
  const seen = useRef<Set<string> | null>(null);

  useEffect(() => {
    let stored: string[] = [];
    try {
      const raw = window.localStorage.getItem(SEEN_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      stored = Array.isArray(parsed) ? parsed.map(String) : [];
    } catch {
      stored = [];
    }
    seen.current = new Set(stored);
  }, []);

  useEffect(() => {
    if (!seen.current) return;
    const fresh = notifications.filter((item) => !item.read && !seen.current?.has(item.id));
    if (fresh.length === 0) return;
    for (const item of fresh.slice(0, 3)) {
      toast(item.title, { description: (item.body ?? "").slice(0, 160) });
      if (typeof Notification !== "undefined" && Notification.permission === "granted") {
        try {
          new Notification(item.title, {
            body: (item.body ?? "").slice(0, 180),
            tag: item.id,
            icon: "/logo.svg",
          });
        } catch {
          // Native notifications can fail on some platforms; the toast remains.
        }
      }
      seen.current.add(item.id);
    }
    try {
      const recent = Array.from(seen.current).slice(-200);
      window.localStorage.setItem(SEEN_KEY, JSON.stringify(recent));
    } catch {
      // storage is optional
    }
  }, [notifications]);

  // Ask once per device, without blocking the page.
  useEffect(() => {
    if (typeof Notification === "undefined" || Notification.permission !== "default") return;
    const timer = window.setTimeout(() => {
      toast("Turn on notifications?", {
        description: "Get alerts on this device when a task, payment, or approval needs you.",
        duration: 12000,
        action: {
          label: "Allow",
          onClick: () => void Notification.requestPermission(),
        },
      });
    }, 8000);
    return () => window.clearTimeout(timer);
  }, []);

  return null;
}
