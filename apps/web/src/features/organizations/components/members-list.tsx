"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  useCreateCustomRole,
  useCustomRoles,
  useMemberships,
  useRemoveMembership,
  useUpdateMembershipRole,
} from "@/features/organizations/hooks/use-organizations";

type MembersListProps = {
  organizationId: string | null;
};

export function MembersList({ organizationId }: MembersListProps) {
  const { data: members, isLoading } = useMemberships(organizationId);
  const { data: customRolesData } = useCustomRoles(organizationId);
  const remove = useRemoveMembership(organizationId);
  const updateRole = useUpdateMembershipRole(organizationId);
  const createRole = useCreateCustomRole(organizationId);
  const [name, setName] = useState("");
  const [permissions, setPermissions] = useState("finance.read,reports.read");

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

  const customRoles = customRolesData?.roles ?? [];

  return (
    <div className="space-y-4">
      <ul className="divide-border border-border divide-y rounded-xl border">
        {members.map((member) => (
          <li key={member.id} className="flex items-center justify-between gap-3 px-4 py-3">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">{member.fullName}</p>
              <p className="text-muted-foreground truncate text-xs">
                {member.email || member.userId}
              </p>
              {member.customRoleName ? (
                <p className="text-muted-foreground text-xs">
                  Custom role: {member.customRoleName}
                </p>
              ) : null}
            </div>
            <div className="flex items-center gap-2">
              {member.role === "owner" ? (
                <Badge variant="secondary" className="capitalize">
                  owner
                </Badge>
              ) : (
                <>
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
                  <select
                    aria-label={`Custom role for ${member.fullName}`}
                    value={member.customRoleId ?? ""}
                    disabled={updateRole.isPending}
                    onChange={(event) =>
                      updateRole.mutate({
                        membershipId: member.id,
                        customRoleId: event.target.value || null,
                      })
                    }
                    className="border-input bg-background h-8 rounded-md border px-2 text-xs"
                  >
                    <option value="">No custom role</option>
                    {customRoles.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                </>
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

      <div className="rounded-xl border p-4">
        <p className="text-sm font-medium">Custom roles</p>
        <p className="text-muted-foreground mt-1 text-xs">
          Create a permission-based role (comma-separated keys). Assign it to a member to override
          legacy role permissions.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Role name (e.g. Finance Viewer)"
            className="max-w-xs"
          />
          <Input
            value={permissions}
            onChange={(e) => setPermissions(e.target.value)}
            placeholder="finance.read,reports.read"
            className="min-w-[260px] flex-1"
          />
          <Button
            type="button"
            size="sm"
            disabled={createRole.isPending || !name.trim()}
            onClick={() =>
              createRole.mutate(
                {
                  name: name.trim(),
                  permissions: permissions
                    .split(",")
                    .map((p) => p.trim())
                    .filter(Boolean),
                },
                { onSuccess: () => setName("") },
              )
            }
          >
            {createRole.isPending ? "Creating..." : "Create role"}
          </Button>
        </div>
        {customRoles.length > 0 ? (
          <div className="mt-3 flex flex-wrap gap-2">
            {customRoles.map((r) => (
              <Badge key={r.id} variant="outline">
                {r.name} ({r.permissions.length})
              </Badge>
            ))}
          </div>
        ) : (
          <p className="text-muted-foreground mt-3 text-xs">No custom roles yet.</p>
        )}
      </div>
    </div>
  );
}
