import { API_URL } from "@/lib/constants";

export type PublicEventName =
  | "page_view"
  | "demo_started"
  | "demo_step_completed"
  | "demo_completed"
  | "plan_selected"
  | "registration_started"
  | "registration_completed"
  | "setup_requested"
  | "upgrade_started";

type EventProps = {
  planCode?: string;
  step?: number | string;
  source?: string;
};

type PublicEventPayload = {
  name: PublicEventName;
  path: string;
  plan_code: string;
  session_id: string;
  referrer_host: string;
  metadata: Record<string, string | number>;
};

const SESSION_KEY = "novixa-public-session";
const FLUSH_DELAY_MS = 2500;
const MAX_BATCH = 25;
const base = API_URL.replace(/\/+$/, "");
const endpoint = `${base}/analytics/events/`;

const queue: PublicEventPayload[] = [];
let flushTimer: ReturnType<typeof setTimeout> | null = null;
let listenersBound = false;
let lastPageView = { path: "", at: 0 };

function sessionId(): string {
  if (typeof window === "undefined") return "";
  try {
    const existing = window.sessionStorage.getItem(SESSION_KEY);
    if (existing) return existing;
    const generated =
      typeof crypto !== "undefined" && "randomUUID" in crypto
        ? crypto.randomUUID()
        : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
    window.sessionStorage.setItem(SESSION_KEY, generated);
    return generated;
  } catch {
    return "";
  }
}

function payload(name: PublicEventName, props: EventProps = {}): PublicEventPayload {
  const metadata: Record<string, string | number> = {};
  if (props.step !== undefined) metadata.step = props.step;
  if (props.source) metadata.source = props.source.slice(0, 40);
  return {
    name,
    path: typeof window !== "undefined" ? window.location.pathname.slice(0, 255) : "",
    plan_code: (props.planCode ?? "").slice(0, 64),
    session_id: sessionId(),
    referrer_host:
      typeof document !== "undefined" && document.referrer
        ? new URL(document.referrer).hostname.slice(0, 255)
        : "",
    metadata,
  };
}

function isSameOrigin(): boolean {
  if (base.startsWith("/")) return true;
  try {
    return new URL(base).origin === window.location.origin;
  } catch {
    return false;
  }
}

function flush(): void {
  if (flushTimer) {
    clearTimeout(flushTimer);
    flushTimer = null;
  }
  if (queue.length === 0) return;

  const events = queue.splice(0, MAX_BATCH);
  const body = JSON.stringify({ events });

  try {
    if (isSameOrigin() && navigator.sendBeacon) {
      const blob = new Blob([body], { type: "application/json" });
      if (navigator.sendBeacon(endpoint, blob)) return;
    }
  } catch {
    // Fall through to fetch.
  }

  void fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
    keepalive: true,
  }).catch(() => undefined);
}

function schedule(): void {
  if (flushTimer) return;
  flushTimer = setTimeout(flush, FLUSH_DELAY_MS);
}

function bindFlushListeners(): void {
  if (listenersBound || typeof window === "undefined") return;
  listenersBound = true;
  window.addEventListener("pagehide", flush);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") flush();
  });
}

/**
 * Fire-and-forget, anonymous product analytics. Events are batched briefly so
 * a page with several interactions makes one API request rather than many,
 * which keeps the serverless API from being saturated. Never pass PII.
 */
export function trackPublicEvent(name: PublicEventName, props: EventProps = {}): void {
  if (typeof window === "undefined") return;

  try {
    const event = payload(name, props);
    if (name === "page_view") {
      const now = Date.now();
      if (event.path === lastPageView.path && now - lastPageView.at < 2000) return;
      lastPageView = { path: event.path, at: now };
    }

    queue.push(event);
    bindFlushListeners();
    if (queue.length >= MAX_BATCH) {
      flush();
    } else {
      schedule();
    }
  } catch {
    // Analytics must never block the user journey.
  }
}
