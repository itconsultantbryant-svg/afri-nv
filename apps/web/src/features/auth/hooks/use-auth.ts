"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  completeGithubOAuth,
  completeGoogleOAuth,
  completeGoogleOAuthCode,
  confirmTwoFactorRequest,
  createDemoAuthResponse,
  disableTwoFactorRequest,
  enableTwoFactorRequest,
  fetchSessions,
  fetchTwoFactorStatus,
  forgotPasswordRequest,
  loginRequest,
  logoutRequest,
  registerRequest,
  requestPhoneOtp,
  resetPasswordRequest,
  revokeSessionRequest,
  verifyEmailRequest,
  verifyPhoneOtp,
  verifyTwoFactorRequest,
} from "@/features/auth/api/auth-api";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { useOrganizationsStore } from "@/features/organizations/stores/organizations-store";
import type { LoginCredentials, RegisterCredentials } from "@/features/auth/types";
import type { ForgotPasswordInput, ResetPasswordInput } from "@/lib/validations/auth";
import { ApiError, getErrorMessage } from "@/lib/api/errors";
import { APP_URL, isDemoMode, ROUTES } from "@/lib/constants";
import { trackPublicEvent } from "@/lib/public-analytics";
import type { AuthResponse } from "@/types/api";

export const authKeys = {
  all: ["auth"] as const,
  twoFactor: () => [...authKeys.all, "two-factor"] as const,
  sessions: () => [...authKeys.all, "sessions"] as const,
};

function applySession(response: AuthResponse) {
  useAuthStore.getState().setSession({
    user: response.user,
    organization: response.organization,
    accessToken: response.tokens.access,
    refreshToken: response.tokens.refresh,
  });
  if (response.organization?.id) {
    useOrganizationsStore.getState().setActiveOrganizationId(response.organization.id);
  }
}

async function withDemoFallback<T>(request: () => Promise<T>, demo: () => T): Promise<T> {
  // Never invent demo JWTs against a live API — those cause widespread 401s.
  if (!isDemoMode()) {
    return request();
  }
  try {
    return await request();
  } catch (error) {
    if (error instanceof TypeError || (error instanceof ApiError && error.status >= 500)) {
      return demo();
    }
    throw error;
  }
}

function handleTwoFactorRequired(error: unknown, router: ReturnType<typeof useRouter>): boolean {
  if (error instanceof ApiError && error.code === "two_factor_required") {
    const token =
      typeof error.details?.twoFactorToken === "string" ? error.details.twoFactorToken : null;
    useAuthStore.getState().setPendingTwoFactorToken(token);
    router.push(ROUTES.twoFactor);
    return true;
  }
  return false;
}

function postAuthRoute(data: AuthResponse): string {
  if (data.user.isStaff || data.user.isSuperuser) return ROUTES.admin;
  return ROUTES.onboarding;
}

/**
 * Build the OAuth callback URL from the origin the user is actually on.
 *
 * Production is served from the canonical domain, while `NEXT_PUBLIC_APP_URL`
 * can lag behind it (or point at an alias that redirects). Google requires the
 * exact registered redirect URI, so trusting the runtime origin prevents
 * `redirect_uri_mismatch` errors after a domain change.
 */
const CANONICAL_OAUTH_ORIGIN = "https://www.novixaai.site";

/** Hosts that mirror the canonical site; Google only has the canonical URI registered. */
const OAUTH_ORIGIN_ALIASES = new Set(["https://novixaai.site", "https://novixa-web.vercel.app"]);

export function oauthRedirectUri(path: string): string {
  if (typeof window !== "undefined" && window.location.origin) {
    const origin = OAUTH_ORIGIN_ALIASES.has(window.location.origin)
      ? CANONICAL_OAUTH_ORIGIN
      : window.location.origin;
    return `${origin.replace(/\/$/, "")}${path}`;
  }
  return `${APP_URL.replace(/\/$/, "")}${path}`;
}

export const GOOGLE_OAUTH_STORAGE_KEYS = {
  state: "novixa-google-oauth-state",
  nonce: "novixa-google-oauth-nonce",
  verifier: "novixa-google-oauth-verifier",
  redirectUri: "novixa-google-oauth-redirect-uri",
  planCode: "novixa-google-oauth-plan",
} as const;

function toBase64Url(bytes: Uint8Array): string {
  return btoa(String.fromCharCode(...bytes))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

function randomBase64Url(byteLength: number): string {
  const bytes = new Uint8Array(byteLength);
  window.crypto.getRandomValues(bytes);
  return toBase64Url(bytes);
}

async function sha256Base64Url(value: string): Promise<string> {
  const digest = await window.crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return toBase64Url(new Uint8Array(digest));
}

function currentPlanCode(): string {
  const fromUrl = new URLSearchParams(window.location.search).get("plan");
  if (fromUrl) return fromUrl;
  try {
    return window.sessionStorage.getItem("novixa-selected-plan") ?? "";
  } catch {
    return "";
  }
}

function safeNextPath(next?: string | null): string | null {
  if (!next) return null;
  if (!next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\")) return null;
  return next;
}

type AuthRedirectOptions = {
  /** Internal path to return to after auth (e.g. an invite link). */
  next?: string | null;
};

export function useLogin(options?: AuthRedirectOptions) {
  const router = useRouter();

  return useMutation({
    mutationFn: async (credentials: LoginCredentials) =>
      withDemoFallback(
        () => loginRequest(credentials),
        () => createDemoAuthResponse(credentials.email),
      ),
    onSuccess: (data) => {
      applySession(data);
      toast.success("Welcome back");
      router.push(safeNextPath(options?.next) ?? postAuthRoute(data));
    },
    onError: (error) => {
      if (handleTwoFactorRequired(error, router)) return;
      toast.error(getErrorMessage(error));
    },
  });
}

export function useRegister(options?: AuthRedirectOptions) {
  const router = useRouter();

  return useMutation({
    mutationFn: async (credentials: RegisterCredentials) => {
      trackPublicEvent("registration_started", { planCode: credentials.planCode });
      return withDemoFallback(
        () => registerRequest(credentials),
        () =>
          createDemoAuthResponse(
            credentials.email,
            credentials.fullName,
            credentials.organizationName ?? "",
          ),
      );
    },
    onSuccess: (data, variables) => {
      applySession(data);
      trackPublicEvent("registration_completed", { planCode: variables.planCode });
      toast.success("Account created");
      const nextPath = safeNextPath(options?.next);
      if (nextPath) {
        router.push(nextPath);
        return;
      }
      const route = postAuthRoute(data);
      router.push(
        variables.planCode ? `${route}?plan=${encodeURIComponent(variables.planCode)}` : route,
      );
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
  });
}

export function useLogout() {
  const router = useRouter();
  const logout = useAuthStore((state) => state.logout);

  return useMutation({
    mutationFn: logoutRequest,
    onSettled: () => {
      logout();
      router.push(ROUTES.login);
    },
  });
}

export function useForgotPassword() {
  return useMutation({
    mutationFn: (values: ForgotPasswordInput) => forgotPasswordRequest(values.email),
    onSuccess: (data) => {
      toast.success(data.detail ?? "If that email exists, a reset link is on its way.");
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
  });
}

export function useResetPassword() {
  const router = useRouter();

  return useMutation({
    mutationFn: (values: ResetPasswordInput) =>
      resetPasswordRequest({ token: values.token, password: values.password }),
    onSuccess: (data) => {
      toast.success(data.detail ?? "Password updated. You can sign in now.");
      router.push(ROUTES.login);
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
  });
}

export function useVerifyEmail() {
  return useMutation({
    mutationFn: (payload: { token: string }) => verifyEmailRequest(payload.token),
  });
}

export function useVerifyTwoFactor() {
  const router = useRouter();

  return useMutation({
    mutationFn: (payload: { code: string; twoFactorToken?: string }) =>
      verifyTwoFactorRequest(payload),
    onSuccess: (data) => {
      applySession(data);
      toast.success("Verified");
      router.push(postAuthRoute(data));
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
  });
}

export function useTwoFactorStatus() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: authKeys.twoFactor(),
    enabled: isAuthenticated,
    queryFn: fetchTwoFactorStatus,
  });
}

export function useEnableTwoFactor() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: enableTwoFactorRequest,
    onSuccess: () => {
      toast.success("Scan the setup code, then confirm with a 6-digit code.");
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: authKeys.twoFactor() });
    },
  });
}

export function useConfirmTwoFactor() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (code: string) => confirmTwoFactorRequest(code),
    onSuccess: () => {
      toast.success("Two-factor authentication enabled");
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: authKeys.twoFactor() });
    },
  });
}

export function useDisableTwoFactor() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { password: string; code: string }) => disableTwoFactorRequest(payload),
    onSuccess: () => {
      toast.success("Two-factor authentication disabled");
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: authKeys.twoFactor() });
    },
  });
}

export function useSessions() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: authKeys.sessions(),
    enabled: isAuthenticated,
    queryFn: fetchSessions,
  });
}

export function useRevokeSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: string) => revokeSessionRequest(sessionId),
    onSuccess: () => {
      toast.success("Session revoked");
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: authKeys.sessions() });
    },
  });
}

export function useSocialAuth() {
  const router = useRouter();

  return useMutation({
    mutationFn: async (provider: "google" | "github") => {
      if (isDemoMode()) {
        return createDemoAuthResponse(`demo+${provider}@novixa.app`, "Demo User");
      }

      if (provider === "google") {
        const clientId =
          process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID?.trim() ||
          process.env.NEXT_PUBLIC_GOOGLE_OAUTH_CLIENT_ID?.trim();
        if (!clientId) {
          throw new ApiError(
            "Google sign-in is not configured yet. Add NEXT_PUBLIC_GOOGLE_CLIENT_ID to the web app and GOOGLE_OAUTH_CLIENT_ID to the API.",
            {
              status: 503,
              code: "oauth_not_configured",
            },
          );
        }
        const redirectUri = oauthRedirectUri("/auth/callback/google");
        const state = randomBase64Url(24);
        const nonce = randomBase64Url(24);
        const verifier = randomBase64Url(64);
        const challenge = await sha256Base64Url(verifier);
        const planCode = currentPlanCode();

        try {
          window.sessionStorage.setItem(GOOGLE_OAUTH_STORAGE_KEYS.state, state);
          window.sessionStorage.setItem(GOOGLE_OAUTH_STORAGE_KEYS.nonce, nonce);
          window.sessionStorage.setItem(GOOGLE_OAUTH_STORAGE_KEYS.verifier, verifier);
          window.sessionStorage.setItem(GOOGLE_OAUTH_STORAGE_KEYS.redirectUri, redirectUri);
          if (planCode) {
            window.sessionStorage.setItem(GOOGLE_OAUTH_STORAGE_KEYS.planCode, planCode);
            window.sessionStorage.setItem("novixa-selected-plan", planCode);
          }
        } catch {
          throw new ApiError("Google sign-in could not start in this browser.", {
            status: 503,
            code: "oauth_unavailable",
          });
        }

        const params = new URLSearchParams({
          client_id: clientId,
          redirect_uri: redirectUri,
          response_type: "code",
          scope: "openid email profile",
          state,
          nonce,
          code_challenge: challenge,
          code_challenge_method: "S256",
          prompt: "select_account",
        });
        window.location.href = `https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`;
        return null;
      }

      const clientId =
        process.env.NEXT_PUBLIC_GITHUB_CLIENT_ID?.trim() ||
        process.env.NEXT_PUBLIC_GITHUB_OAUTH_CLIENT_ID?.trim();
      if (!clientId) {
        throw new ApiError("GitHub sign-in is not configured.", {
          status: 503,
          code: "oauth_not_configured",
        });
      }
      const redirectUri = oauthRedirectUri("/auth/callback/github");
      const params = new URLSearchParams({
        client_id: clientId,
        redirect_uri: redirectUri,
        scope: "user:email",
      });
      window.location.href = `https://github.com/login/oauth/authorize?${params.toString()}`;
      return null;
    },
    onSuccess: (data) => {
      if (!data) return;
      applySession(data);
      toast.success("Welcome");
      router.push(postAuthRoute(data));
    },
    onError: (error) => {
      toast.error(getErrorMessage(error));
    },
  });
}

/** Re-export OAuth completers for callback pages that already import from hooks if needed. */
export { completeGoogleOAuth, completeGoogleOAuthCode, completeGithubOAuth };

/** Destination after an OAuth response, shared by the callback page and GIS flow. */
export function oauthDestination(response: AuthResponse): string {
  const base =
    response.user.isStaff || response.user.isSuperuser
      ? ROUTES.admin
      : response.isNewUser || !response.organization
        ? ROUTES.onboarding
        : ROUTES.dashboard;
  return response.selectedPlanCode && base === ROUTES.onboarding
    ? `${ROUTES.onboarding}?plan=${encodeURIComponent(response.selectedPlanCode)}`
    : base;
}

export function useAuth() {
  return useAuthStore();
}
export function useRequestPhoneOtp() {
  return useMutation({
    mutationFn: ({ phone, fullName }: { phone: string; fullName?: string }) =>
      requestPhoneOtp(phone, fullName ?? ""),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useVerifyPhoneOtp() {
  const router = useRouter();
  return useMutation({
    mutationFn: ({ phone, code }: { phone: string; code: string }) => verifyPhoneOtp(phone, code),
    onSuccess: (data) => {
      applySession(data);
      toast.success("Welcome");
      router.replace(oauthDestination(data));
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
