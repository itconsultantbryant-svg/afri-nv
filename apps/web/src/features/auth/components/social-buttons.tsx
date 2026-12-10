"use client";

import { useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useGoogleCredentialAuth, useSocialAuth } from "@/features/auth/hooks/use-auth";
import { googleIdentity, loadGoogleIdentity } from "@/features/auth/lib/google-identity";
import { isDemoMode } from "@/lib/constants";

type GoogleButtonState = "loading" | "ready" | "unavailable";

function createNonce(): string {
  if (typeof window === "undefined") return "";
  const bytes = new Uint8Array(24);
  window.crypto.getRandomValues(bytes);
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export function SocialButtons() {
  const social = useSocialAuth();
  const credentialAuth = useGoogleCredentialAuth();
  const [activeProvider, setActiveProvider] = useState<"google" | null>(null);
  const [googleButton, setGoogleButton] = useState<GoogleButtonState>("loading");
  const googleButtonRef = useRef<HTMLDivElement>(null);
  const nonceRef = useRef("");
  const googleClientId =
    process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID?.trim() ||
    process.env.NEXT_PUBLIC_GOOGLE_OAUTH_CLIENT_ID?.trim();

  useEffect(() => {
    if (!social.isPending) setActiveProvider(null);
  }, [social.isPending]);

  // Prefer Google Identity Services (ID token): it needs only the authorized
  // JavaScript origin, so it keeps working when redirect URIs are stale.
  useEffect(() => {
    if (!googleClientId || isDemoMode()) {
      setGoogleButton("unavailable");
      return;
    }
    let cancelled = false;
    nonceRef.current = createNonce();
    loadGoogleIdentity()
      .then(() => {
        if (cancelled) return;
        const identity = googleIdentity();
        if (!identity) {
          setGoogleButton("unavailable");
          return;
        }
        try {
          identity.initialize({
            client_id: googleClientId,
            nonce: nonceRef.current,
            ux_mode: "popup",
            callback: (response) => {
              if (!response.credential) return;
              credentialAuth.mutate({
                credential: response.credential,
                nonce: nonceRef.current,
              });
            },
          });
          setGoogleButton("ready");
        } catch {
          setGoogleButton("unavailable");
        }
      })
      .catch(() => {
        if (!cancelled) setGoogleButton("unavailable");
      });
    return () => {
      cancelled = true;
    };
    // `mutate` is stable across renders in React Query.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [googleClientId]);

  // Render Google's official button once the container exists.
  useEffect(() => {
    if (googleButton !== "ready") return;
    const identity = googleIdentity();
    const parent = googleButtonRef.current;
    if (!identity || !parent || parent.childElementCount > 0) return;
    identity.renderButton(parent, {
      type: "standard",
      theme: "outline",
      size: "large",
      text: "continue_with",
      shape: "pill",
      logo_alignment: "left",
      width: Math.min(parent.clientWidth || 320, 380),
    });
  }, [googleButton]);

  function startGoogle() {
    setActiveProvider("google");
    social.mutate("google");
  }

  const busy = social.isPending || credentialAuth.isPending;
  const showFallback = googleButton !== "ready";

  return (
    <div className="space-y-3">
      <div className="relative">
        <div className="absolute inset-0 flex items-center">
          <span className="border-border w-full border-t" />
        </div>
        <div className="relative flex justify-center text-xs uppercase">
          <span className="bg-card text-muted-foreground px-2">Or continue with</span>
        </div>
      </div>

      {googleClientId && !isDemoMode() && googleButton !== "unavailable" ? (
        <div ref={googleButtonRef} className="flex min-h-10 justify-center" />
      ) : null}

      {showFallback ? (
        <Button
          type="button"
          variant="outline"
          className="w-full"
          disabled={busy}
          onClick={startGoogle}
          aria-label="Continue with Google"
          title={googleClientId ? undefined : "Google sign-in is not configured yet"}
        >
          {activeProvider === "google" ? (
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
          ) : (
            <GoogleIcon />
          )}
          Continue with Google
        </Button>
      ) : (
        <button
          type="button"
          onClick={startGoogle}
          className="text-muted-foreground hover:text-foreground mx-auto block text-xs underline underline-offset-4"
        >
          Having trouble? Use the redirect sign-in
        </button>
      )}
    </div>
  );
}

function GoogleIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden>
      <path
        fill="currentColor"
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
      />
      <path
        fill="currentColor"
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
      />
      <path
        fill="currentColor"
        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
      />
      <path
        fill="currentColor"
        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
      />
    </svg>
  );
}
