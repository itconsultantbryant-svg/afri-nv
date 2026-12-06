"use client";

import { useState } from "react";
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
  message: string;
};

const initialState: FormState = {
  name: "",
  email: "",
  phone: "",
  organizationName: "",
  planCode: "",
  teamSize: "solo",
  message: "",
};

export function SetupRequestForm() {
  const { data: catalog } = usePublicCatalog();
  const plans = resolvePlans(catalog);
  const [form, setForm] = useState<FormState>(initialState);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
        message: form.message.trim(),
        source: "website",
      });
      trackPublicEvent("setup_requested", { planCode: form.planCode, source: "website" });
      setSent(true);
      setForm(initialState);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setSending(false);
    }
  }

  if (sent) {
    return (
      <div className="flex h-full flex-col items-start justify-center rounded-[1.75rem] border border-emerald-200 bg-emerald-50/70 p-7">
        <CheckCircle2 className="h-8 w-8 text-emerald-600" aria-hidden />
        <h3 className="mt-4 text-xl font-semibold tracking-tight text-slate-900">
          Request received.
        </h3>
        <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-600">
          We saved your request and will contact you at the email you provided. Nothing was charged
          and no workspace was created.
        </p>
        <button
          type="button"
          onClick={() => setSent(false)}
          className="mt-6 text-sm font-semibold text-emerald-700 underline-offset-4 hover:underline"
        >
          Send another request
        </button>
      </div>
    );
  }

  return (
    <form
      onSubmit={onSubmit}
      className="rounded-[1.75rem] border border-slate-200/80 bg-white/95 p-6 shadow-sm sm:p-7"
      aria-label="Request assisted setup"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Your name" htmlFor="setup-name">
          <input
            id="setup-name"
            value={form.name}
            onChange={(event) => update("name", event.target.value)}
            autoComplete="name"
            required
            className="h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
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
            className="h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
        </Field>
        <Field label="Organization (optional)" htmlFor="setup-org">
          <input
            id="setup-org"
            value={form.organizationName}
            onChange={(event) => update("organizationName", event.target.value)}
            autoComplete="organization"
            className="h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
        </Field>
        <Field label="Phone / WhatsApp (optional)" htmlFor="setup-phone">
          <input
            id="setup-phone"
            value={form.phone}
            onChange={(event) => update("phone", event.target.value)}
            autoComplete="tel"
            inputMode="tel"
            className="h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
        </Field>
        <Field label="Plan of interest" htmlFor="setup-plan">
          <select
            id="setup-plan"
            value={form.planCode}
            onChange={(event) => update("planCode", event.target.value)}
            className="h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          >
            <option value="">Not sure yet</option>
            {plans.map((plan) => (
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
            className="h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          >
            <option value="solo">Just me</option>
            <option value="small">2-10 people</option>
            <option value="mid">11-50 people</option>
            <option value="large">51+ people</option>
          </select>
        </Field>
      </div>

      <div className="mt-4">
        <Field label="What should we help set up?" htmlFor="setup-message">
          <textarea
            id="setup-message"
            value={form.message}
            onChange={(event) => update("message", event.target.value)}
            rows={3}
            placeholder="e.g. import our client list, set up follow-ups, and train the team"
            className="w-full resize-y rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
        </Field>
      </div>

      {error ? (
        <p className="mt-4 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700" role="alert">
          {error}
        </p>
      ) : null}

      <button
        type="submit"
        disabled={sending}
        className="mt-5 inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-slate-900 px-5 text-sm font-semibold text-white transition hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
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
      <p className="mt-3 text-center text-[11px] leading-relaxed text-slate-500">
        No account needed. We only use these details to reply to your request.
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
      <label htmlFor={htmlFor} className="text-xs font-medium text-slate-700">
        {label}
      </label>
      {children}
    </div>
  );
}
