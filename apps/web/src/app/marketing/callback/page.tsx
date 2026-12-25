"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2, ShieldAlert, XCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { completeMetaOAuth } from "@/features/marketing/api/marketing-api";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { getErrorMessage } from "@/lib/api/errors";
import { ROUTES } from "@/lib/constants";

type Status = "working" | "done" | "empty" | "error";

export default function MarketingCallbackPage() {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<Status>("working");
  const [message, setMessage] = useState(
    "Completing Meta authorization and discovering your Pages, Instagram account, and WhatsApp numbers…",
  );
  const [warnings, setWarnings] = useState<string[]>([]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get("code") ?? "";
    const state = params.get("state") ?? "";
    const oauthError = params.get("error");
    if (oauthError) {
      setStatus("error");
      setMessage(params.get("error_description") || "Meta authorization was cancelled or denied.");
      return;
    }
    const token = useAuthStore.getState().accessToken;
    if (!token) {
      setStatus("error");
      setMessage("Sign in first, then connect Meta / WhatsApp again from Marketing Studio.");
      return;
    }
    if (!code || !state) {
      setStatus("error");
      setMessage(
        "The Meta authorization response was incomplete. Start the connection again from Marketing Studio.",
      );
      return;
    }
    let cancelled = false;
    void (async () => {
      try {
        const result = await completeMetaOAuth({ code, state });
        if (cancelled) return;
        setWarnings(result.warnings);
        setMessage(result.message || "Meta authorization completed.");
        setStatus(result.connectedCount > 0 ? "done" : "empty");
        void queryClient.invalidateQueries({ queryKey: ["marketing"] });
      } catch (error) {
        if (cancelled) return;
        setStatus("error");
        setMessage(getErrorMessage(error));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [queryClient]);

  const heading =
    status === "done"
      ? "Meta accounts connected"
      : status === "empty"
        ? "No Meta business assets found"
        : status === "error"
          ? "Could not connect Meta / WhatsApp"
          : "Connecting Meta / WhatsApp";

  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <div className="border-border bg-card w-full max-w-lg rounded-2xl border p-8 text-center">
        {status === "working" ? (
          <Loader2 className="text-primary mx-auto h-8 w-8 animate-spin" aria-hidden />
        ) : status === "done" ? (
          <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-600" aria-hidden />
        ) : status === "empty" ? (
          <ShieldAlert className="mx-auto h-8 w-8 text-amber-600" aria-hidden />
        ) : (
          <XCircle className="text-destructive mx-auto h-8 w-8" aria-hidden />
        )}
        <h1 className="mt-4 text-lg font-semibold">{heading}</h1>
        <p className="text-muted-foreground mt-2 text-sm leading-relaxed" role="status">
          {message}
        </p>
        {warnings.length > 0 ? (
          <ul className="bg-muted/50 text-muted-foreground mt-4 space-y-1 rounded-xl p-3 text-left text-xs">
            {warnings.map((warning, index) => (
              <li key={`${warning}-${index}`}>· {warning}</li>
            ))}
          </ul>
        ) : null}
        {status !== "working" ? (
          <Button asChild variant="outline" className="mt-5">
            <Link href={ROUTES.marketing}>Back to Marketing Studio</Link>
          </Button>
        ) : null}
      </div>
    </main>
  );
}
