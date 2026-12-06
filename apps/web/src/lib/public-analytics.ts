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

const SESSION_KEY = "novixa-public-session";
const base = API_URL.replace(/\/+$/, "");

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

function payload(name: PublicEventName, props: EventProps = {}) {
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

/** Fire-and-forget, anonymous product analytics. Never pass PII. */
export function trackPublicEvent(name: PublicEventName, props: EventProps = {}): void {
  if (typeof window === "undefined") return;

  try {
    const body = JSON.stringify(payload(name, props));
    const endpoint = `${base}/analytics/events/`;
    // sendBeacon cannot complete a CORS preflight; only use it same-origin.
    let sameOrigin = base.startsWith("/");
    if (!sameOrigin) {
      try {
        sameOrigin = new URL(base).origin === window.location.origin;
      } catch {
        sameOrigin = false;
      }
    }
    if (sameOrigin && navigator.sendBeacon) {
      const blob = new Blob([body], { type: "application/json" });
      if (navigator.sendBeacon(endpoint, blob)) return;
    }
    void fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      keepalive: true,
    }).catch(() => undefined);
  } catch {
    // Analytics must never block the user journey.
  }
}
