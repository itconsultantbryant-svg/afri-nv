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
  const [created, setCreated] = useState<{ email: string; password: string } | null>(null);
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
      onSuccess: (member) => {
        reset({ email: "", fullName: "", role: "member" });
        if (member.temporaryPassword) {
          setCopied(false);
          setCreated({
            email: member.email || values.email,
            password: member.temporaryPassword,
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
              <option value="member">Member</option>
              <option value="admin">Admin</option>
            </select>
            <p className="text-muted-foreground text-xs">
              Admins manage staff, billing, and approvals. Members work in the modules assigned by
              their role.
            </p>
          </div>

          <div className="flex items-end">
            <Button type="submit" disabled={!organizationId || invite.isPending} className="w-full">
              {invite.isPending ? (
                <>
                  <Loader2 className="animate-spin" aria-hidden />
                  Adding…
                </>
              ) : (
                "Add staff"
              )}
            </Button>
          </div>
        </div>
      </form>

      {created ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <p className="font-semibold">Login created for {created.email}</p>
          <p className="mt-1 text-xs">Share this temporary password securely:</p>
          <div className="mt-1 flex items-center gap-2">
            <code className="flex-1 rounded bg-white px-2 py-1 font-mono text-xs">
              {created.password}
            </code>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={async () => {
                await navigator.clipboard.writeText(created.password);
                setCopied(true);
              }}
            >
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy"}
            </Button>
          </div>
          <p className="mt-2 text-xs">
            They sign in at the normal login page and can change the password in Settings.
          </p>
        </div>
      ) : null}
    </div>
  );
}
