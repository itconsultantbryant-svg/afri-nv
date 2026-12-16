import type { Organization } from "@/types/api";

export type OrganizationMember = {
  id: string;
  userId?: string;
  email: string;
  fullName: string;
  role: "owner" | "admin" | "member";
  /** Present only in the response that created the login. */
  temporaryPassword?: string;
};

export type OrganizationDetail = Organization & {
  members?: OrganizationMember[];
};
