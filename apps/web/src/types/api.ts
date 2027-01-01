export type PaginatedResponse<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type ApiMessage = {
  detail?: string;
  message?: string;
  code?: string;
};

export type User = {
  id: string;
  email: string;
  fullName: string;
  firstName?: string;
  lastName?: string;
  avatarUrl?: string | null;
  isStaff?: boolean;
  isSuperuser?: boolean;
  isActive?: boolean;
  createdAt: string;
  updatedAt: string;
};

export type OrganizationRole = "owner" | "admin" | "member" | "accountant" | "approver" | "viewer";

export type Organization = {
  id: string;
  name: string;
  slug: string;
  role?: OrganizationRole;
  createdAt: string;
  description?: string;
  industry?: string;
  website?: string;
  phone?: string;
  address?: string;
  logoUrl?: string | null;
  businessContext?: Record<string, unknown>;
  onboardingCompleted?: boolean;
  onboardingCompletedAt?: string | null;
  plan?: string;
  country?: string;
  baseCurrency?: string;
  timezone?: string;
  financialYearStartMonth?: number;
};

export type AuthTokens = {
  access: string;
  refresh: string;
};

export type AuthResponse = {
  user: User;
  organization: Organization | null;
  tokens: AuthTokens;
  provider?: string;
  isNewUser?: boolean;
  selectedPlanCode?: string;
};

export type NotificationItem = {
  id: string;
  title: string;
  body?: string;
  href?: string | null;
  read: boolean;
  createdAt: string;
};

export type OrganizationMember = {
  id: string;
  userId: string;
  email?: string;
  fullName: string;
  role: string;
};

export type Workflow = {
  id: string;
  name: string;
  description?: string | null;
  status: "draft" | "active" | "paused" | "archived";
  updatedAt: string;
  createdAt: string;
  runCount?: number;
};

export type Automation = {
  id: string;
  name: string;
  description?: string | null;
  enabled: boolean;
  triggerType: string;
  updatedAt: string;
  createdAt: string;
  lastRunAt?: string | null;
  workflowId?: string;
};

export type DashboardStats = {
  workflowsActive: number;
  automationsRunning: number;
  runsToday: number;
  successRate: number;
};

export type ActivityItem = {
  id: string;
  type: string;
  title: string;
  description?: string;
  createdAt: string;
};
