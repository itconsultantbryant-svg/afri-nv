"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { completeGoogleOAuth } from "@/features/auth/api/auth-api";
import {
  GOOGLE_OAUTH_STORAGE_KEYS,
  oauthDestination,
  oauthRedirectUri,
} from "@/features/auth/hooks/use-auth";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { useOrganizationsStore } from "@/features/organizations/stores/organizations-store";
import { ROUTES } from "@/lib/constants";
import { getErrorMessage } from "@/lib/api/errors";

function readHashParams(): URLSearchParams {
  if (typeof window === "undefined") return new URLSearchParams();
  const hash = window.location.hash.startsWith("#")
    ? window.location.hash.slice(1)
    : window.location.hash;
  return new URLSearchParams(hash);
}

function storedValue(key: string): string {
  try {
    return window.sessionStorage.getItem(key) ?? "";
  } catch {
    return "";
  }
}

function clearGoogleOAuthStorage(): void {
  try {
    Object.values(GOOGLE_OAUTH_STORAGE_KEYS).forEach((key) => {
      window.sessionStorage.removeItem(key);
    });
  } catch {
    // Storage may be unavailable in restricted browser contexts.
  }
}

function googleErrorMessage(code: string, description: string, redirectUri: string): string {
  switch (code) {
    case "access_denied":
      return "Google sign-in was cancelled.";
    case "redirect_uri_mismatch":
      return `Google rejected the callback URL. Add ${redirectUri} to the OAuth client's Authorized redirect URIs in Google Cloud Console.`;
    case "origin_mismatch":
      return `Google rejected this site. Add ${window.location.origin} to the OAuth client's Authorized JavaScript origins in Google Cloud Console.`;
    case "invalid_client":
      return "The Google OAuth client is invalid or was deleted. Check the client ID in Google Cloud Console.";
    case "invalid_request":
      return description || "Google rejected the sign-in request. Please try again.";
    default:
      return description
        ? `Google sign-in failed: ${description}`
        : `Google sign-in failed (${code}). Please try again.`;
  }
}

export default function GoogleCallbackPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function run() {
      try {
        const hash = readHashParams();
        const query = new URLSearchParams(window.location.search);
        const redirectUri =
          storedValue(GOOGLE_OAUTH_STORAGE_KEYS.redirectUri) ||
          oauthRedirectUri("/auth/callback/google");
        const oauthError = query.get("error") || hash.get("error");
        if (oauthError) {
          const description = query.get("error_description") || hash.get("error_description") || "";
          throw new Error(googleErrorMessage(oauthError, description, redirectUri));
        }

        const code = query.get("code");
        const state = query.get("state") ?? "";
        const expectedState = storedValue(GOOGLE_OAUTH_STORAGE_KEYS.state);
        const verifier = storedValue(GOOGLE_OAUTH_STORAGE_KEYS.verifier);
        const nonce = storedValue(GOOGLE_OAUTH_STORAGE_KEYS.nonce);
        const planCode = storedValue(GOOGLE_OAUTH_STORAGE_KEYS.planCode);
        const idToken = hash.get("id_token") || query.get("id_token");
        const accessToken = hash.get("access_token") || query.get("access_token");

        if (expectedState && state !== expectedState) {
          throw new Error("Google sign-in state did not match. Please try again.");
        }
        if (!code && !idToken && !accessToken) {
          throw new Error("Missing Google authorization response. Please try again.");
        }
        if (code && (!verifier || !redirectUri)) {
          throw new Error("Google PKCE details were lost. Please sign in again.");
        }

        const response = await completeGoogleOAuth({
          code,
          codeVerifier: verifier,
          redirectUri,
          nonce,
          idToken,
          accessToken,
          planCode: planCode || undefined,
        });
        clearGoogleOAuthStorage();
        if (cancelled) return;

        useAuthStore.getState().setSession({
          user: response.user,
          organization: response.organization,
          accessToken: response.tokens.access,
          refreshToken: response.tokens.refresh,
        });
        if (response.organization?.id) {
          useOrganizationsStore.getState().setActiveOrganizationId(response.organization.id);
        }

        const destination = oauthDestination(response);
        router.replace(destination);
      } catch (err) {
        clearGoogleOAuthStorage();
        if (!cancelled) setError(getErrorMessage(err));
      }
    }

    void run();
    return () => {
      cancelled = true;
    };
  }, [router]);

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6 text-center">
      {error ? (
        <>
          <p className="text-destructive max-w-md text-sm" role="alert">
            {error}
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 text-sm font-medium">
            <Link href={ROUTES.login} className="text-primary hover:underline">
              Back to sign in
            </Link>
            <Link href={ROUTES.register} className="text-primary hover:underline">
              Create account
            </Link>
          </div>
        </>
      ) : (
        <>
          <Loader2 className="text-primary h-6 w-6 animate-spin" aria-hidden />
          <p className="text-muted-foreground text-sm">Completing Google sign-in…</p>
        </>
      )}
    </main>
  );
}
