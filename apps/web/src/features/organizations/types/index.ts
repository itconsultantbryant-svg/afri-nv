import type { Organization, OrganizationRole } from "@/types/api";

export type OrganizationMember = {
  id: string;
  userId?: string;
  email: string;
  fullName: string;
  role: OrganizationRole;
  customRoleId?: string | null;
  customRoleName?: string | null;
};

export type CustomRole = {
  id: string;
  organizationId: string;
  name: string;
  key: string;
  description?: string;
  permissions: string[];
  isSystem?: boolean;
};

export type OrganizationInvitation = {
  id: string;
  email: string;
  fullName: string;
  role: OrganizationRole;
  status: "pending" | "accepted" | "expired";
  expiresAt: string;
  /** Present only in the response that created the invitation. */
  inviteUrl?: string;
};

export type OrganizationDetail = Organization & {
  members?: OrganizationMember[];
};
