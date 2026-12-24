import type { Organization } from "@/types/api";

export type OrganizationMember = {
  id: string;
  userId?: string;
  email: string;
  fullName: string;
  role: "owner" | "admin" | "member";
};

export type OrganizationInvitation = {
  id: string;
  email: string;
  fullName: string;
  role: "owner" | "admin" | "member";
  status: "pending" | "accepted" | "expired";
  expiresAt: string;
  /** Present only in the response that created the invitation. */
  inviteUrl?: string;
};

export type OrganizationDetail = Organization & {
  members?: OrganizationMember[];
};
