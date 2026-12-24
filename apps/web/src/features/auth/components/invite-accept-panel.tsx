"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { fetchInvitationDetail } from "@/features/organizations/api/organizations-api";
import { useAcceptInvite } from "@/features/organizations/hooks/use-organizations";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { getErrorMessage } from "@/lib/api/errors";
import { ROUTES } from "@/lib/constants";

type InviteAcceptPanelProps = {
  token: string;
};

type InvitePreview = {
  organizationName?: string;
  email?: string;
  role?: string;
};

export function InviteAcceptPanel({ token }: InviteAcceptPanelProps) {
  const router = useRouter();
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const accept = useAcceptInvite();
  const attemptedRef = useRef(false);
  const [preview, setPreview] = useState<InvitePreview | null>(null);
  const [previewInvalid, setPreviewInvalid] = useState(false);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    fetchInvitationDetail(token)
      .then((detail) => {
        if (cancelled) return;
        if (detail.status !== "pending") {
          setPreviewInvalid(true);
          return;
        }
        setPreview({
          organizationName: detail.organizationName,
          email: detail.email,
          role: detail.role,
        });
      })
      .catch(() => {
        if (!cancelled) setPreviewInvalid(true);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  useEffect(() => {
    if (!token || !isAuthenticated || attemptedRef.current) return;
    attemptedRef.current = true;
    accept.mutate(token, {
      onSuccess: () => {
        router.replace(ROUTES.dashboard);
      },
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, isAuthenticated]);

  if (!token) {
    return (
      <div className="space-y-4 text-center">
        <p className="text-destructive text-sm" role="alert">
          Missing invite token.
        </p>
        <Button asChild variant="outline">
          <Link href={ROUTES.login}>Go to sign in</Link>
        </Button>
      </div>
    );
  }

  if (previewInvalid) {
    return (
      <div className="space-y-4 text-center">
        <p className="text-destructive text-sm" role="alert">
          This invitation is invalid, expired, or has already been used.
        </p>
        <Button asChild variant="outline">
          <Link href={ROUTES.login}>Go to sign in</Link>
        </Button>
      </div>
    );
  }

  if (!isAuthenticated) {
    const next = `${ROUTES.invite}?token=${encodeURIComponent(token)}`;
    return (
      <div className="space-y-4 text-center">
        {preview ? (
          <div className="bg-muted/50 rounded-xl p-3 text-sm">
            <p className="font-medium">
              {preview.organizationName
                ? `Join ${preview.organizationName}`
                : "You have been invited to a workspace"}
            </p>
            {preview.email ? (
              <p className="text-muted-foreground mt-1 text-xs">
                Sign in or create an account with{" "}
                <span className="font-medium">{preview.email}</span> to accept.
              </p>
            ) : null}
          </div>
        ) : null}
        <p className="text-muted-foreground text-sm">
          Sign in or create an account with the invited email address to accept this invitation.
        </p>
        <div className="flex flex-col gap-2 sm:flex-row sm:justify-center">
          <Button asChild>
            <Link href={`${ROUTES.login}?next=${encodeURIComponent(next)}`}>Sign in</Link>
          </Button>
          <Button asChild variant="outline">
            <Link href={`${ROUTES.register}?next=${encodeURIComponent(next)}`}>Create account</Link>
          </Button>
        </div>
      </div>
    );
  }

  if (accept.isError) {
    return (
      <div className="space-y-4 text-center">
        <p className="text-destructive text-sm" role="alert">
          {getErrorMessage(accept.error) ||
            "This invite could not be accepted. It may have expired or was sent to a different email address."}
        </p>
        <Button asChild>
          <Link href={ROUTES.dashboard}>Go to dashboard</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center gap-3 py-6 text-center">
      <Loader2 className="text-primary h-8 w-8 animate-spin" aria-hidden />
      <p className="text-muted-foreground text-sm">Accepting invitation…</p>
    </div>
  );
}
