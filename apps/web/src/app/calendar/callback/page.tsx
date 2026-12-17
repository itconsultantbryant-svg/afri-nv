"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { getErrorMessage } from "@/lib/api/errors";
import { useAuthStore } from "@/features/auth/stores/auth-store";

type Status = "working" | "done" | "error";

export default function CalendarCallbackPage() {
  const router = useRouter();
  const [status, setStatus] = useState<Status>("working");
  const [message, setMessage] = useState("Completing calendar authorization…");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get("code") ?? "";
    const state = params.get("state") ?? "";
    const oauthError = params.get("error");
    if (oauthError) {
      setStatus("error");
      setMessage(
        params.get("error_description") || "Calendar authorization was cancelled or denied.",
      );
      return;
    }
    const [organizationId, , providerRaw, serviceRaw] = state.split(":");
    const provider = providerRaw === "microsoft" ? "microsoft" : "google";
    const service = serviceRaw === "gmail" ? "gmail" : "calendar";
    const token = useAuthStore.getState().accessToken;
    if (!token) {
      setStatus("error");
      setMessage("Sign in first, then connect your calendar again.");
      return;
    }
    if (!code || !organizationId) {
      setStatus("error");
      setMessage("The authorization response was incomplete. Try connecting again.");
      return;
    }
    let cancelled = false;
    void (async () => {
      try {
        if (service === "gmail") {
          await api.post(API_ENDPOINTS.email.gmailCallback, {
            organization_id: organizationId,
            code,
          });
        } else {
          await api.post(API_ENDPOINTS.meetings.calendarCallback, {
            organization_id: organizationId,
            provider,
            code,
          });
        }
        if (cancelled) return;
        setStatus("done");
        setMessage(
          service === "gmail"
            ? "Gmail connected."
            : `${provider === "google" ? "Google" : "Microsoft"} Calendar connected.`,
        );
        window.setTimeout(() => router.replace(service === "gmail" ? "/email" : "/meetings"), 1600);
      } catch (error) {
        if (cancelled) return;
        setStatus("error");
        setMessage(getErrorMessage(error));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [router]);

  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <div className="border-border bg-card w-full max-w-md rounded-2xl border p-8 text-center">
        {status === "working" ? (
          <Loader2 className="text-primary mx-auto h-8 w-8 animate-spin" aria-hidden />
        ) : status === "done" ? (
          <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-600" aria-hidden />
        ) : (
          <XCircle className="text-destructive mx-auto h-8 w-8" aria-hidden />
        )}
        <h1 className="mt-4 text-lg font-semibold">
          {status === "done"
            ? "Calendar connected"
            : status === "error"
              ? "Could not connect calendar"
              : "Connecting calendar"}
        </h1>
        <p className="text-muted-foreground mt-2 text-sm" role="status">
          {message}
        </p>
        {status !== "working" ? (
          <Button asChild variant="outline" className="mt-5">
            <Link href="/meetings">Back to meetings</Link>
          </Button>
        ) : null}
      </div>
    </main>
  );
}
