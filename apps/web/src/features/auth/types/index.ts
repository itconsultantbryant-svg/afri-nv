import type { User, Organization } from "@/types/api";

export type AuthUser = User;
export type AuthOrganization = Organization;

export type LoginCredentials = {
  email: string;
  password: string;
};

export type RegisterCredentials = {
  fullName: string;
  email: string;
  organizationName?: string;
  planCode?: string;
  password: string;
};

export type PhoneOtpRequestResult = {
  sent: boolean;
  /** Masked number, e.g. +231 77***486. */
  phone: string;
  expiresIn: number;
  status: string;
};
