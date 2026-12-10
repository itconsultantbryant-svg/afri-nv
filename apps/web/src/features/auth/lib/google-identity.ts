/**
 * Google Identity Services loader.
 *
 * The GIS ID-token flow only depends on the OAuth client's authorized
 * JavaScript origins, not on registered redirect URIs. That makes it the most
 * reliable Google sign-in path when the redirect configuration is stale, and
 * it hands the API a verifiable ID token instead of an authorization code.
 */

type GoogleCredentialResponse = {
  credential?: string;
  select_by?: string;
};

type GoogleIdConfiguration = {
  client_id: string;
  callback: (response: GoogleCredentialResponse) => void;
  nonce?: string;
  ux_mode?: "popup" | "redirect";
  auto_select?: boolean;
  cancel_on_tap_outside?: boolean;
  context?: "signin" | "signup" | "use";
};

type GoogleButtonOptions = {
  type?: "standard" | "icon";
  theme?: "outline" | "filled_blue" | "filled_black";
  size?: "large" | "medium" | "small";
  text?: "signin_with" | "signup_with" | "continue_with" | "signin";
  shape?: "rectangular" | "pill" | "circle" | "square";
  logo_alignment?: "left" | "center";
  width?: number;
  locale?: string;
};

type GoogleAccountsId = {
  initialize: (config: GoogleIdConfiguration) => void;
  renderButton: (parent: HTMLElement, options: GoogleButtonOptions) => void;
  disableAutoSelect: () => void;
  cancel: () => void;
};

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: GoogleAccountsId;
      };
    };
  }
}

const SCRIPT_ID = "google-identity-services";
const SCRIPT_SRC = "https://accounts.google.com/gsi/client";
const LOAD_TIMEOUT_MS = 5000;

let loader: Promise<void> | null = null;

export function googleIdentity(): GoogleAccountsId | null {
  if (typeof window === "undefined") return null;
  return window.google?.accounts?.id ?? null;
}

/** Load the GIS script once; resolves when `window.google.accounts.id` exists. */
export function loadGoogleIdentity(timeoutMs = LOAD_TIMEOUT_MS): Promise<void> {
  if (typeof window === "undefined") return Promise.reject(new Error("no window"));
  if (googleIdentity()) return Promise.resolve();
  if (loader) return loader;

  loader = new Promise<void>((resolve, reject) => {
    const existing = document.getElementById(SCRIPT_ID) as HTMLScriptElement | null;
    const script = existing ?? document.createElement("script");
    let settled = false;
    const finish = (error?: Error) => {
      if (settled) return;
      settled = true;
      window.clearTimeout(timer);
      window.clearInterval(poll);
      if (error) {
        loader = null;
        reject(error);
      } else {
        resolve();
      }
    };
    const timer = window.setTimeout(
      () => finish(new Error("Google Identity Services did not load in time.")),
      timeoutMs,
    );
    // The script's onload can fire before `google.accounts.id` is attached.
    const poll = window.setInterval(() => {
      if (googleIdentity()) finish();
    }, 100);

    script.addEventListener("load", () => {
      if (googleIdentity()) finish();
    });
    script.addEventListener("error", () =>
      finish(new Error("Google Identity Services failed to load.")),
    );
    if (!existing) {
      script.id = SCRIPT_ID;
      script.src = SCRIPT_SRC;
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }
  });
  return loader;
}
