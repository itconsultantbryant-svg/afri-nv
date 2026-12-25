"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Copy, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useInviteMember } from "@/features/organizations/hooks/use-organizations";
import { inviteMemberSchema, type InviteMemberInput } from "@/lib/validations/auth";

type InviteFormProps = {
  organizationId: string | null;
};

export function InviteForm({ organizationId }: InviteFormProps) {
  const invite = useInviteMember(organizationId);
  const [created, setCreated] = useState<{ email: string; inviteUrl: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<InviteMemberInput>({
    resolver: zodResolver(inviteMemberSchema),
    defaultValues: {
      email: "",
      fullName: "",
      role: "member",
    },
  });

  function onSubmit(values: InviteMemberInput) {
    invite.mutate(values, {
      onSuccess: (invitation) => {
        reset({ email: "", fullName: "", role: "member" });
        if (invitation.inviteUrl) {
          setCopied(false);
          setCreated({
            email: invitation.email || values.email,
            inviteUrl: invitation.inviteUrl,
          });
        } else {
          setCreated(null);
        }
      },
    });
  }

  return (
    <div className="space-y-4">
      <form
        onSubmit={handleSubmit(onSubmit)}
        className="space-y-4"
        noValidate
        aria-label="Add team member"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="staff-email">Email</Label>
            <Input
              id="staff-email"
              type="email"
              placeholder="colleague@company.com"
              aria-invalid={!!errors.email}
              aria-describedby={errors.email ? "staff-email-error" : undefined}
              {...register("email")}
            />
            {errors.email ? (
              <p id="staff-email-error" className="text-destructive text-sm" role="alert">
                {errors.email.message}
              </p>
            ) : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="staff-name">Full name</Label>
            <Input id="staff-name" placeholder="Jane Doe" {...register("fullName")} />
          </div>

          <div className="space-y-2">
            <Label htmlFor="staff-role">Access level</Label>
            <select
              id="staff-role"
              className="border-input bg-background ring-offset-background focus-visible:ring-ring flex h-10 w-full rounded-md border px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2"
              {...register("role")}
            >
              <option value="member">Member — operations</option>
              <option value="accountant">Accountant — finance records</option>
              <option value="approver">Approver — maker-checker decisions</option>
              <option value="viewer">Viewer — read-only</option>
              <option value="admin">Admin — full workspace</option>
            </select>
            <p className="text-muted-foreground text-xs">
              Admins manage staff, billing, and settings. Members work across modules. Accountants
              record finance data, Approvers decide maker-checker requests, and Viewers can only
              read workspace data.
            </p>
          </div>

          <div className="flex items-end">
            <Button type="submit" disabled={!organizationId || invite.isPending} className="w-full">
              {invite.isPending ? (
                <>
                  <Loader2 className="animate-spin" aria-hidden />
                  Sending…
                </>
              ) : (
                "Send invite"
              )}
            </Button>
          </div>
        </div>
      </form>

      {created ? (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
          <p className="font-semibold">Invite link created for {created.email}</p>
          <p className="mt-1 text-xs">
            Share this single-use link (valid for 7 days). They can sign in or create an account
            with {created.email}, then accept the invitation:
          </p>
          <div className="mt-2 flex items-center gap-2">
            <code className="flex-1 truncate rounded bg-white px-2 py-1 font-mono text-xs">
              {created.inviteUrl}
            </code>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={async () => {
                await navigator.clipboard.writeText(created.inviteUrl);
                setCopied(true);
              }}
            >
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy"}
            </Button>
          </div>
          <p className="mt-2 text-xs">
            The link is single-use and only works for this email address.
          </p>
        </div>
      ) : null}
    </div>
  );
}
