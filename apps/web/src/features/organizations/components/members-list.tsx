"use client";

import { Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  useMemberships,
  useRemoveMembership,
  useUpdateMembershipRole,
} from "@/features/organizations/hooks/use-organizations";

type MembersListProps = {
  organizationId: string | null;
};

export function MembersList({ organizationId }: MembersListProps) {
  const { data: members, isLoading } = useMemberships(organizationId);
  const remove = useRemoveMembership(organizationId);
  const updateRole = useUpdateMembershipRole(organizationId);

  if (!organizationId) {
    return <p className="text-muted-foreground text-sm">Select a workspace to view members.</p>;
  }

  if (isLoading) {
    return (
      <div className="text-muted-foreground flex items-center gap-2 text-sm">
        <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
        Loading members…
      </div>
    );
  }

  if (!members || members.length === 0) {
    return <p className="text-muted-foreground text-sm">No members found yet.</p>;
  }

  return (
    <ul className="divide-border border-border divide-y rounded-xl border">
      {members.map((member) => (
        <li key={member.id} className="flex items-center justify-between gap-3 px-4 py-3">
          <div className="min-w-0">
            <p className="truncate text-sm font-medium">{member.fullName}</p>
            <p className="text-muted-foreground truncate text-xs">
              {member.email || member.userId}
            </p>
          </div>
          <div className="flex items-center gap-2">
            {member.role === "owner" ? (
              <Badge variant="secondary" className="capitalize">
                owner
              </Badge>
            ) : (
              <select
                aria-label={`Access level for ${member.fullName}`}
                value={member.role}
                disabled={updateRole.isPending}
                onChange={(event) =>
                  updateRole.mutate({ membershipId: member.id, role: event.target.value })
                }
                className="border-input bg-background h-8 rounded-md border px-2 text-xs"
              >
                <option value="member">Member</option>
                <option value="accountant">Accountant</option>
                <option value="approver">Approver</option>
                <option value="viewer">Viewer</option>
                <option value="admin">Admin</option>
              </select>
            )}
            {member.role !== "owner" ? (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={remove.isPending}
                onClick={() => remove.mutate(member.id)}
              >
                Remove
              </Button>
            ) : null}
          </div>
        </li>
      ))}
    </ul>
  );
}
