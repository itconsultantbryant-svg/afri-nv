import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/errors";
import { unwrapList } from "@/lib/api/org";
import { toSameOriginAssetUrl } from "@/lib/constants";
import type {
  CustomRole,
  OrganizationInvitation,
  OrganizationMember,
} from "@/features/organizations/types";
import type { Organization, PaginatedResponse } from "@/types/api";

function notAvailable(feature: string, error: unknown): never {
  if (error instanceof ApiError && error.status === 404) {
    throw new ApiError(`${feature} is not available yet.`, {
      status: 404,
      code: "not_found",
    });
  }
  throw error;
}

function pickString(raw: Record<string, unknown>, ...keys: string[]): string {
  for (const key of keys) {
    const value = raw[key];
    if (typeof value === "string" && value.length > 0) return value;
  }
  return "";
}

export function normalizeOrganization(raw: Record<string, unknown>): Organization {
  const businessContext =
    raw.business_context && typeof raw.business_context === "object"
      ? (raw.business_context as Record<string, unknown>)
      : raw.businessContext && typeof raw.businessContext === "object"
        ? (raw.businessContext as Record<string, unknown>)
        : {};
  return {
    id: String(raw.id ?? ""),
    name: String(raw.name ?? "Organization"),
    slug: String(raw.slug ?? ""),
    role: (raw.role as Organization["role"]) || undefined,
    createdAt: String(raw.created_at ?? raw.createdAt ?? new Date().toISOString()),
    description: pickString(raw, "description") || undefined,
    industry: pickString(raw, "industry") || undefined,
    website: pickString(raw, "website") || undefined,
    phone: pickString(raw, "phone") || undefined,
    address: pickString(raw, "address") || undefined,
    logoUrl: toSameOriginAssetUrl(pickString(raw, "logo_url", "logoUrl")) || null,
    businessContext,
    onboardingCompleted: Boolean(raw.onboarding_completed ?? raw.onboardingCompleted),
    onboardingCompletedAt:
      pickString(raw, "onboarding_completed_at", "onboardingCompletedAt") || null,
    plan: pickString(raw, "plan") || undefined,
    country: pickString(raw, "country") || undefined,
    baseCurrency: pickString(raw, "base_currency", "baseCurrency") || undefined,
    timezone: pickString(raw, "timezone") || undefined,
    financialYearStartMonth:
      typeof raw.financial_year_start_month === "number"
        ? raw.financial_year_start_month
        : typeof raw.financialYearStartMonth === "number"
          ? raw.financialYearStartMonth
          : undefined,
  };
}

export type BootstrapState = {
  organization: Organization | null;
  subscriptionStatus: string;
  trialEnd: string | null;
  paymentMethodReady: boolean;
  entitlementActive: boolean;
  profileComplete: boolean;
  nextStep: "organization" | "trial" | "profile" | "dashboard";
};

export async function fetchBootstrapState(organizationId?: string | null): Promise<BootstrapState> {
  const suffix = organizationId ? `?organization_id=${encodeURIComponent(organizationId)}` : "";
  const raw = await api.get<Record<string, unknown>>(
    `${API_ENDPOINTS.organizations.bootstrap}${suffix}`,
  );
  const organizationRaw =
    raw.organization && typeof raw.organization === "object"
      ? (raw.organization as Record<string, unknown>)
      : null;
  return {
    organization: organizationRaw ? normalizeOrganization(organizationRaw) : null,
    subscriptionStatus: pickString(raw, "subscription_status") || "none",
    trialEnd: pickString(raw, "trial_end") || null,
    paymentMethodReady: Boolean(raw.payment_method_ready),
    entitlementActive: Boolean(raw.entitlement_active),
    profileComplete: Boolean(raw.profile_complete),
    nextStep: (pickString(raw, "next_step") as BootstrapState["nextStep"]) || "organization",
  };
}

export async function completeOnboardingRequest(organizationId: string): Promise<Organization> {
  const raw = await api.post<Record<string, unknown>>(
    API_ENDPOINTS.organizations.completeOnboarding(organizationId),
    {},
  );
  const organizationRaw =
    raw.organization && typeof raw.organization === "object"
      ? (raw.organization as Record<string, unknown>)
      : raw;
  return normalizeOrganization(organizationRaw);
}

const ORG_ROLES = ["owner", "admin", "member", "accountant", "approver", "viewer"] as const;

function normalizeRole(value: string): OrganizationMember["role"] {
  return (ORG_ROLES as readonly string[]).includes(value)
    ? (value as OrganizationMember["role"])
    : "member";
}

export function normalizeMembership(raw: Record<string, unknown>): OrganizationMember {
  const first = pickString(raw, "first_name", "firstName");
  const last = pickString(raw, "last_name", "lastName");
  const fullName =
    pickString(raw, "full_name", "fullName", "name") ||
    [first, last].filter(Boolean).join(" ").trim() ||
    pickString(raw, "user_email", "email") ||
    "Member";
  const role = pickString(raw, "role") || "member";
  return {
    id: String(raw.id ?? ""),
    userId: String(raw.user_id ?? raw.userId ?? ""),
    email: pickString(raw, "user_email", "email"),
    fullName,
    role: normalizeRole(role),
  };
}

export function normalizeInvitation(raw: Record<string, unknown>): OrganizationInvitation {
  const role = pickString(raw, "role") || "member";
  const rawStatus = pickString(raw, "status") || "pending";
  return {
    id: String(raw.id ?? ""),
    email: pickString(raw, "email"),
    fullName: pickString(raw, "full_name", "fullName"),
    role: normalizeRole(role),
    status: (rawStatus === "accepted" || rawStatus === "expired"
      ? rawStatus
      : "pending") as OrganizationInvitation["status"],
    expiresAt: pickString(raw, "expires_at", "expiresAt"),
    inviteUrl: pickString(raw, "invite_url", "inviteUrl") || undefined,
  };
}

export async function fetchOrganizations(): Promise<PaginatedResponse<Organization>> {
  return api.get<PaginatedResponse<Organization>>(API_ENDPOINTS.organizations.list);
}

export async function fetchOrganization(id: string): Promise<Organization> {
  return api.get<Organization>(API_ENDPOINTS.organizations.detail(id));
}

export async function createOrganizationRequest(payload: {
  name: string;
  slug: string;
}): Promise<Organization> {
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.organizations.create, payload);
  return normalizeOrganization(raw);
}

export async function updateOrganizationRequest(
  organizationId: string,
  payload: FormData | Record<string, unknown>,
): Promise<Organization> {
  const raw = await api.patch<Record<string, unknown>>(
    API_ENDPOINTS.organizations.update(organizationId),
    payload,
  );
  return normalizeOrganization(raw);
}

export async function fetchMemberships(organizationId: string): Promise<OrganizationMember[]> {
  try {
    const payload = await api.get<unknown>(API_ENDPOINTS.organizations.memberships(organizationId));
    const results = unwrapList(
      payload as OrganizationMember[] | { results?: OrganizationMember[] },
    );
    return results.map((item) => normalizeMembership(item as unknown as Record<string, unknown>));
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return [];
    }
    throw error;
  }
}

export async function inviteMemberRequest(
  organizationId: string,
  payload: { email: string; role: string; fullName?: string },
): Promise<OrganizationInvitation> {
  try {
    const raw = await api.post<Record<string, unknown>>(
      API_ENDPOINTS.organizations.invites(organizationId),
      {
        email: payload.email,
        role: payload.role,
        full_name: payload.fullName ?? "",
      },
    );
    return normalizeInvitation(raw);
  } catch (error) {
    notAvailable("Team invitations", error);
  }
}

export async function fetchInvitationDetail(
  token: string,
): Promise<OrganizationInvitation & { organizationName?: string }> {
  const raw = await api.get<Record<string, unknown>>(
    API_ENDPOINTS.organizations.inviteDetail(token),
  );
  return {
    ...normalizeInvitation(raw),
    organizationName: pickString(raw, "organization_name", "organizationName") || undefined,
  };
}

export async function removeMembershipRequest(
  organizationId: string,
  membershipId: string,
): Promise<void> {
  try {
    await api.delete(API_ENDPOINTS.organizations.membershipDetail(organizationId, membershipId));
  } catch (error) {
    notAvailable("Member removal", error);
  }
}

export async function updateMembershipRequest(
  organizationId: string,
  membershipId: string,
  payload: { role?: string; customRoleId?: string | null },
): Promise<OrganizationMember> {
  try {
    const raw = await api.patch<Record<string, unknown>>(
      API_ENDPOINTS.organizations.membershipDetail(organizationId, membershipId),
      {
        ...(payload.role ? { role: payload.role } : {}),
        ...(payload.customRoleId !== undefined ? { custom_role_id: payload.customRoleId } : {}),
      },
    );
    return normalizeMembership(raw);
  } catch (error) {
    notAvailable("Access changes", error);
  }
}

export async function fetchCustomRoles(
  organizationId: string,
): Promise<{ roles: CustomRole[]; availablePermissions: string[] }> {
  try {
    const raw = await api.get<Record<string, unknown>>(`/organizations/${organizationId}/roles/`);
    const roles = ((raw.roles as Record<string, unknown>[]) ?? []).map((r) => ({
      id: String(r.id ?? ""),
      organizationId: String(r.organization_id ?? organizationId),
      name: String(r.name ?? ""),
      key: String(r.key ?? ""),
      description: String(r.description ?? ""),
      permissions: Array.isArray(r.permissions) ? (r.permissions as string[]) : [],
      isSystem: Boolean(r.is_system),
    }));
    const availablePermissions = Array.isArray(raw.available_permissions)
      ? (raw.available_permissions as string[])
      : [];
    return { roles, availablePermissions };
  } catch (error) {
    notAvailable("Custom roles", error);
  }
}

export async function createCustomRoleRequest(
  organizationId: string,
  payload: { name: string; key?: string; description?: string; permissions: string[] },
): Promise<CustomRole> {
  try {
    const raw = await api.post<Record<string, unknown>>(
      `/organizations/${organizationId}/roles/`,
      payload,
    );
    return {
      id: String(raw.id ?? ""),
      organizationId,
      name: String(raw.name ?? payload.name),
      key: String(raw.key ?? ""),
      description: String(raw.description ?? ""),
      permissions: Array.isArray(raw.permissions) ? (raw.permissions as string[]) : [],
    };
  } catch (error) {
    notAvailable("Custom role creation", error);
  }
}

export async function acceptInviteRequest(token: string): Promise<Organization | null> {
  try {
    const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.organizations.acceptInvite, {
      token,
    });
    if (raw && typeof raw === "object" && ("id" in raw || "organization" in raw)) {
      const orgRaw =
        raw.organization && typeof raw.organization === "object"
          ? (raw.organization as Record<string, unknown>)
          : raw;
      return normalizeOrganization(orgRaw);
    }
    return null;
  } catch (error) {
    notAvailable("Invite acceptance", error);
  }
}
