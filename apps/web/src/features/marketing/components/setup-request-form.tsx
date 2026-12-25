"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Loader2, Send } from "lucide-react";
import { submitSetupRequest } from "@/features/marketing/api/public-api";
import { resolvePlans, usePublicCatalog } from "@/features/marketing/hooks/use-public-catalog";
import { trackPublicEvent } from "@/lib/public-analytics";

type FormState = {
  name: string;
  email: string;
  phone: string;
  organizationName: string;
  planCode: string;
  teamSize: "solo" | "small" | "mid" | "large";
  pilotInterest: boolean;
  message: string;
};

const initialState: FormState = {
  name: "",
  email: "",
  phone: "",
  organizationName: "",
  planCode: "",
  teamSize: "solo",
  pilotInterest: false,
  message: "",
};

const fieldClass =
  "h-10 w-full rounded-xl border border-border bg-card px-3 text-sm text-foreground outline-none transition focus:border-primary focus-visible:ring-2 focus-visible:ring-ring";

export function SetupRequestForm() {
  const { data: catalog } = usePublicCatalog();
  const searchParams = useSearchParams();
  const requestedPlan = (searchParams.get("plan") || "").trim().toLowerCase();
  const monthlyPlans = resolvePlans(catalog, "month");
  const [form, setForm] = useState<FormState>(initialState);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Pricing CTAs link to /?plan=business#setup — keep the form in sync with the URL.
  useEffect(() => {
    if (!requestedPlan) return;
    const match = [...resolvePlans(catalog, "month"), ...resolvePlans(catalog, "year")].find(
      (plan) => plan.code === requestedPlan || plan.basePlan === requestedPlan,
    );
    if (!match) return;
    setForm((current) =>
      current.planCode === match.basePlan ? current : { ...current, planCode: match.basePlan },
    );
  }, [requestedPlan, catalog]);

  function update<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (form.name.trim().length < 2) {
      setError("Please add your name.");
      return;
    }
    if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) {
      setError("Please use a valid email address.");
      return;
    }
    setSending(true);
    try {
      await submitSetupRequest({
        name: form.name.trim(),
        email: form.email.trim(),
        phone: form.phone.trim(),
        organization_name: form.organizationName.trim(),
        plan_code: form.planCode,
        team_size: form.teamSize,
        pilot_interest: form.pilotInterest,
        message: form.message.trim(),
        source: "website",
      });
      trackPublicEvent("setup_requested", { planCode: form.planCode, source: "website" });
      setSent(true);
      const retainedPlan = form.planCode;
      setForm({ ...initialState, planCode: retainedPlan });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setSending(false);
    }
  }

  if (sent) {
    return (
      <div className="border-border bg-card flex h-full flex-col items-start justify-center rounded-[1.75rem] border p-6 sm:p-7">
        <CheckCircle2 className="h-8 w-8 text-emerald-600 dark:text-emerald-400" aria-hidden />
        <h3 className="text-foreground mt-4 text-xl font-semibold tracking-tight">
          Request received.
        </h3>
        <p className="text-muted-foreground mt-2 max-w-md text-sm leading-relaxed">
          We saved your request and will reply on WhatsApp or email within 1 business day. Nothing
          was charged and no workspace was created.
        </p>
        <button
          type="button"
          onClick={() => setSent(false)}
          className="focus-visible:ring-ring mt-6 rounded-full text-sm font-semibold text-emerald-700 underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 dark:text-emerald-300"
        >
          Send another request
        </button>
      </div>
    );
  }

  return (
    <form
      onSubmit={onSubmit}
      className="border-border bg-card/95 rounded-[1.75rem] border p-5 shadow-sm sm:p-6"
      aria-label="Request assisted setup"
    >
      <div className="grid gap-3.5 sm:grid-cols-2">
        <Field label="Your name" htmlFor="setup-name">
          <input
            id="setup-name"
            value={form.name}
            onChange={(event) => update("name", event.target.value)}
            autoComplete="name"
            required
            className={fieldClass}
          />
        </Field>
        <Field label="Work email" htmlFor="setup-email">
          <input
            id="setup-email"
            type="email"
            value={form.email}
            onChange={(event) => update("email", event.target.value)}
            autoComplete="email"
            required
            className={fieldClass}
          />
        </Field>
        <Field label="Organization (optional)" htmlFor="setup-org">
          <input
            id="setup-org"
            value={form.organizationName}
            onChange={(event) => update("organizationName", event.target.value)}
            autoComplete="organization"
            className={fieldClass}
          />
        </Field>
        <Field label="Phone / WhatsApp (optional)" htmlFor="setup-phone">
          <input
            id="setup-phone"
            value={form.phone}
            onChange={(event) => update("phone", event.target.value)}
            autoComplete="tel"
            inputMode="tel"
            className={fieldClass}
          />
        </Field>
        <Field label="Plan of interest" htmlFor="setup-plan">
          <select
            id="setup-plan"
            value={form.planCode}
            onChange={(event) => update("planCode", event.target.value)}
            className={fieldClass}
          >
            <option value="">Not sure yet</option>
            {monthlyPlans.map((plan) => (
              <option key={plan.code} value={plan.code}>
                {plan.name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Team size" htmlFor="setup-team">
          <select
            id="setup-team"
            value={form.teamSize}
            onChange={(event) => update("teamSize", event.target.value as FormState["teamSize"])}
            className={fieldClass}
          >
            <option value="solo">Just me</option>
            <option value="small">2-10 people</option>
            <option value="mid">11-50 people</option>
            <option value="large">51+ people</option>
          </select>
        </Field>
      </div>

      <label
        htmlFor="setup-pilot"
        className="border-border bg-muted/50 has-[:focus-visible]:ring-ring mt-3.5 flex cursor-pointer items-start gap-3 rounded-xl border px-3 py-2.5 has-[:focus-visible]:ring-2"
      >
        <input
          id="setup-pilot"
          type="checkbox"
          checked={form.pilotInterest}
          onChange={(event) => update("pilotInterest", event.target.checked)}
          className="accent-primary border-border mt-0.5 h-4 w-4 shrink-0 rounded focus-visible:outline-none"
        />
        <span>
          <span className="text-foreground block text-sm font-medium">
            3-month pilot / onboarding
          </span>
          <span className="text-muted-foreground block text-xs leading-relaxed">
            Guided kickoff, setup, and check-ins for teams that want a supported start.
          </span>
        </span>
      </label>

      <div className="mt-3.5">
        <Field label="What should we help set up?" htmlFor="setup-message">
          <textarea
            id="setup-message"
            value={form.message}
            onChange={(event) => update("message", event.target.value)}
            rows={2}
            placeholder="e.g. import our client list, set up follow-ups, and train the team"
            className="border-border bg-card text-foreground focus:border-primary focus-visible:ring-ring w-full resize-y rounded-xl border px-3 py-2.5 text-sm outline-none transition focus-visible:ring-2"
          />
        </Field>
      </div>

      {error ? (
        <p
          className="mt-3.5 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:bg-rose-500/10 dark:text-rose-200"
          role="alert"
        >
          {error}
        </p>
      ) : null}

      <button
        type="submit"
        disabled={sending}
        className="focus-visible:ring-offset-background mt-4 inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-slate-900 px-5 text-sm font-semibold text-white transition hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-indigo-600 dark:hover:bg-indigo-700"
      >
        {sending ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
            Sending request…
          </>
        ) : (
          <>
            <Send className="h-4 w-4" aria-hidden />
            Request assisted setup
          </>
        )}
      </button>
      <p className="text-muted-foreground mt-3 text-center text-xs leading-relaxed">
        Replies on WhatsApp or email within 1 business day. No account needed — we only use these
        details to reply to your request.
      </p>
    </form>
  );
}

function Field({
  label,
  htmlFor,
  children,
}: {
  label: string;
  htmlFor: string;
  children: React.ReactNode;
}) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={htmlFor} className="text-foreground text-xs font-medium">
        {label}
      </label>
      {children}
    </div>
  );
}
