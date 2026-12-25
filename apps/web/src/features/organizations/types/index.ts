import type { Organization, OrganizationRole } from "@/types/api";

export type OrganizationMember = {
  id: string;
  userId?: string;
  email: string;
  fullName: string;
  role: OrganizationRole;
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
