import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg, unwrapList, pickString, pickNumber, pickIso } from "@/lib/api/org";
import { isDemoMode } from "@/lib/constants";
import type {
  Company,
  Contact,
  Lead,
  Opportunity,
  CrmActivity,
  PipelineData,
  PipelineStage,
  CreateCompanyPayload,
  CreateContactPayload,
  CreateLeadPayload,
  CreateOpportunityPayload,
  UpdateOpportunityStagePayload,
  ClientFeedback,
  ClientInsights,
  CreateCallPayload,
  CreateFeedbackPayload,
  CrmRecommendation,
} from "@/features/crm/types";

// ---------------------------------------------------------------------------
// Mappers
// ---------------------------------------------------------------------------

function mapCompany(raw: Record<string, unknown>): Company {
  return {
    id: pickString(raw, "id"),
    name: pickString(raw, "name"),
    domain: pickString(raw, "domain"),
    industry: pickString(raw, "industry"),
    size: pickString(raw, "size"),
    website: pickString(raw, "website"),
    phone: pickString(raw, "phone"),
    address: pickString(raw, "address"),
    createdAt: pickIso(raw, "createdAt", "created_at"),
    updatedAt: pickIso(raw, "updatedAt", "updated_at"),
  };
}

function mapContact(raw: Record<string, unknown>): Contact {
  return {
    id: pickString(raw, "id"),
    firstName: pickString(raw, "firstName", "first_name"),
    lastName: pickString(raw, "lastName", "last_name"),
    email: pickString(raw, "email"),
    phone: pickString(raw, "phone"),
    title: pickString(raw, "title"),
    companyId: (raw.companyId ?? raw.company_id ?? null) as string | null,
    companyName: pickString(raw, "companyName", "company_name", "company"),
    createdAt: pickIso(raw, "createdAt", "created_at"),
    updatedAt: pickIso(raw, "updatedAt", "updated_at"),
  };
}

function mapLead(raw: Record<string, unknown>): Lead {
  return {
    id: pickString(raw, "id"),
    firstName: pickString(raw, "firstName", "first_name"),
    lastName: pickString(raw, "lastName", "last_name"),
    email: pickString(raw, "email"),
    phone: pickString(raw, "phone"),
    company: pickString(raw, "company", "companyName", "company_name"),
    source: pickString(raw, "source"),
    status: pickString(raw, "status") || "new",
    notes: pickString(raw, "notes"),
    convertedAt:
      (raw.convertedAt as string | null | undefined) ??
      (raw.converted_at as string | null | undefined) ??
      null,
    createdAt: pickIso(raw, "createdAt", "created_at"),
    updatedAt: pickIso(raw, "updatedAt", "updated_at"),
  };
}

const VALID_STAGES: PipelineStage[] = [
  "prospecting",
  "qualification",
  "proposal",
  "negotiation",
  "closed_won",
  "closed_lost",
];

const LEGACY_STAGE_MAP: Record<string, PipelineStage> = {
  lead: "prospecting",
  qualified: "qualification",
  won: "closed_won",
  lost: "closed_lost",
};

function toStage(value: unknown): PipelineStage {
  if (typeof value !== "string") return "prospecting";
  if (VALID_STAGES.includes(value as PipelineStage)) {
    return value as PipelineStage;
  }
  return LEGACY_STAGE_MAP[value] ?? "prospecting";
}

function mapOpportunity(raw: Record<string, unknown>): Opportunity {
  return {
    id: pickString(raw, "id"),
    title: pickString(raw, "title", "name"),
    stage: toStage(raw.stage),
    amount: pickNumber(raw, "amount"),
    currency: pickString(raw, "currency") || "USD",
    probability: pickNumber(raw, "probability"),
    companyId: (raw.companyId ?? raw.company_id ?? null) as string | null,
    companyName: pickString(raw, "companyName", "company_name", "company"),
    contactId: (raw.contactId ?? raw.contact_id ?? null) as string | null,
    contactName: pickString(raw, "contactName", "contact_name", "contact"),
    closeDate: pickString(raw, "closeDate", "close_date"),
    description: pickString(raw, "description"),
    createdAt: pickIso(raw, "createdAt", "created_at"),
    updatedAt: pickIso(raw, "updatedAt", "updated_at"),
  };
}

function mapActivity(raw: Record<string, unknown>): CrmActivity {
  return {
    id: pickString(raw, "id"),
    type: pickString(raw, "type") || "task",
    subject: pickString(raw, "subject", "title", "name"),
    notes: pickString(raw, "notes", "description"),
    dueDate: pickString(raw, "dueDate", "due_date"),
    completedAt:
      (raw.completedAt as string | null | undefined) ??
      (raw.completed_at as string | null | undefined) ??
      null,
    opportunityId: (raw.opportunityId ?? raw.opportunity_id ?? null) as string | null,
    contactId: (raw.contactId ?? raw.contact_id ?? null) as string | null,
    contactName: pickString(raw, "contactName", "contact_name", "contact"),
    companyId: (raw.companyId ?? raw.company_id ?? null) as string | null,
    companyName: pickString(raw, "companyName", "company_name", "company"),
    direction: pickString(raw, "direction"),
    outcome: pickString(raw, "outcome"),
    durationMinutes:
      raw.durationMinutes === null || raw.duration_minutes === null
        ? null
        : pickNumber(raw, "durationMinutes", "duration_minutes") || null,
    recordingUrl: pickString(raw, "recordingUrl", "recording_url"),
    transcript: pickString(raw, "transcript"),
    followUpSuggestion: pickString(
      raw,
      "followUpSuggestion",
      "follow_up_suggestion",
      "ai_suggestion",
    ),
    createdAt: pickIso(raw, "createdAt", "created_at"),
    updatedAt: pickIso(raw, "updatedAt", "updated_at"),
  };
}

function mapFeedback(raw: Record<string, unknown>): ClientFeedback {
  const tags = Array.isArray(raw.tags)
    ? raw.tags.filter((item): item is string => typeof item === "string")
    : [];
  return {
    id: pickString(raw, "id"),
    contactId: (raw.contactId ?? raw.contact_id ?? null) as string | null,
    contactName: pickString(raw, "contactName", "contact_name", "contact"),
    companyId: (raw.companyId ?? raw.company_id ?? null) as string | null,
    companyName: pickString(raw, "companyName", "company_name", "company"),
    opportunityId: (raw.opportunityId ?? raw.opportunity_id ?? null) as string | null,
    activityId: (raw.activityId ?? raw.activity_id ?? null) as string | null,
    source: pickString(raw, "source") || "manual",
    rating:
      raw.rating === null || raw.rating === undefined ? null : pickNumber(raw, "rating"),
    sentiment: pickString(raw, "sentiment") || "neutral",
    comment: pickString(raw, "comment", "notes", "description"),
    tags,
    followUpRequired: Boolean(raw.followUpRequired ?? raw.follow_up_required),
    createdAt: pickIso(raw, "createdAt", "created_at"),
    updatedAt: pickIso(raw, "updatedAt", "updated_at"),
  };
}

function mapRecommendation(raw: Record<string, unknown>): CrmRecommendation {
  return {
    type: pickString(raw, "type") || "recommendation",
    priority: pickString(raw, "priority") || "medium",
    score: pickNumber(raw, "score"),
    title: pickString(raw, "title"),
    reason: pickString(raw, "reason", "detail", "description"),
    contactId: (raw.contactId ?? raw.contact_id ?? null) as string | null,
    companyId: (raw.companyId ?? raw.company_id ?? null) as string | null,
    opportunityId: (raw.opportunityId ?? raw.opportunity_id ?? null) as string | null,
    activityId: (raw.activityId ?? raw.activity_id ?? null) as string | null,
    feedbackId: (raw.feedbackId ?? raw.feedback_id ?? null) as string | null,
    dueAt: (raw.dueAt ?? raw.due_at ?? null) as string | null,
  };
}

// ---------------------------------------------------------------------------
// Demo data
// ---------------------------------------------------------------------------

function demoCompanies(): Company[] {
  return [
    {
      id: "c1",
      name: "Acme Corp",
      domain: "acme.com",
      industry: "Technology",
      size: "51-200",
      website: "https://acme.com",
      phone: "+1 555-0100",
      address: "123 Main St, San Francisco, CA",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "c2",
      name: "Globex Inc",
      domain: "globex.com",
      industry: "Manufacturing",
      size: "201-500",
      website: "https://globex.com",
      phone: "+1 555-0200",
      address: "456 Elm St, Chicago, IL",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "c3",
      name: "Initech",
      domain: "initech.com",
      industry: "Finance",
      size: "11-50",
      website: "https://initech.com",
      phone: "+1 555-0300",
      address: "789 Oak Ave, Austin, TX",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
  ];
}

function demoContacts(): Contact[] {
  return [
    {
      id: "ct1",
      firstName: "Alice",
      lastName: "Johnson",
      email: "alice@acme.com",
      phone: "+1 555-1001",
      title: "VP Sales",
      companyId: "c1",
      companyName: "Acme Corp",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "ct2",
      firstName: "Bob",
      lastName: "Smith",
      email: "bob@globex.com",
      phone: "+1 555-2002",
      title: "CTO",
      companyId: "c2",
      companyName: "Globex Inc",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "ct3",
      firstName: "Carol",
      lastName: "Lee",
      email: "carol@initech.com",
      phone: "+1 555-3003",
      title: "CEO",
      companyId: "c3",
      companyName: "Initech",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
  ];
}

function demoLeads(): Lead[] {
  return [
    {
      id: "l1",
      firstName: "Dave",
      lastName: "Wilson",
      email: "dave@startup.io",
      phone: "+1 555-4004",
      company: "Startup IO",
      source: "website",
      status: "new",
      notes: "Interested in enterprise plan",
      convertedAt: null,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "l2",
      firstName: "Eva",
      lastName: "Martinez",
      email: "eva@scaleup.co",
      phone: "+1 555-5005",
      company: "ScaleUp Co",
      source: "referral",
      status: "contacted",
      notes: "Follow up next week",
      convertedAt: null,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
  ];
}

function demoOpportunities(): Opportunity[] {
  return [
    {
      id: "o1",
      title: "Acme Enterprise Deal",
      stage: "proposal",
      amount: 120000,
      currency: "USD",
      probability: 60,
      companyId: "c1",
      companyName: "Acme Corp",
      contactId: "ct1",
      contactName: "Alice Johnson",
      closeDate: "2026-09-30",
      description: "Full suite license",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "o2",
      title: "Globex Pilot",
      stage: "qualification",
      amount: 45000,
      currency: "USD",
      probability: 40,
      companyId: "c2",
      companyName: "Globex Inc",
      contactId: "ct2",
      contactName: "Bob Smith",
      closeDate: "2026-08-15",
      description: "3-month pilot program",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "o3",
      title: "Initech Renewal",
      stage: "negotiation",
      amount: 80000,
      currency: "USD",
      probability: 80,
      companyId: "c3",
      companyName: "Initech",
      contactId: "ct3",
      contactName: "Carol Lee",
      closeDate: "2026-07-31",
      description: "Annual contract renewal",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "o4",
      title: "New Lead Opportunity",
      stage: "prospecting",
      amount: 20000,
      currency: "USD",
      probability: 15,
      companyId: null,
      companyName: "Startup IO",
      contactId: null,
      contactName: "Dave Wilson",
      closeDate: "2026-10-15",
      description: "Inbound from website",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
    {
      id: "o5",
      title: "Mega Corp Win",
      stage: "closed_won",
      amount: 250000,
      currency: "USD",
      probability: 100,
      companyId: null,
      companyName: "Mega Corp",
      contactId: null,
      contactName: "Frank Zhao",
      closeDate: "2026-06-30",
      description: "Closed won last month",
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
  ];
}

function demoActivities(): CrmActivity[] {
  const now = new Date();
  return [
    {
      id: "a1",
      type: "call",
      subject: "Discovery call with Alice",
      notes: "Discussed budget and timeline",
      dueDate: new Date(now.getTime() + 86400000).toISOString(),
      completedAt: null,
      opportunityId: "o1",
      contactId: "ct1",
      contactName: "Alice Johnson",
      companyId: "c1",
      followUpSuggestion: "Send pricing proposal by Friday",
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: "a2",
      type: "email",
      subject: "Follow up: Globex Pilot proposal",
      notes: "Sent deck and contract draft",
      dueDate: new Date(now.getTime() + 172800000).toISOString(),
      completedAt: null,
      opportunityId: "o2",
      contactId: "ct2",
      contactName: "Bob Smith",
      companyId: "c2",
      followUpSuggestion: "Schedule a technical deep-dive",
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: "a3",
      type: "meeting",
      subject: "Initech contract review",
      notes: "Legal terms being finalized",
      dueDate: new Date(now.getTime() - 3600000).toISOString(),
      completedAt: new Date().toISOString(),
      opportunityId: "o3",
      contactId: "ct3",
      contactName: "Carol Lee",
      companyId: "c3",
      followUpSuggestion: "Get signatures by end of week",
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
  ];
}

const demoFeedbackStore: ClientFeedback[] = [
  {
    id: "fb1",
    contactId: "ct1",
    contactName: "Alice Johnson",
    companyId: "c1",
    companyName: "Acme Corp",
    opportunityId: "o1",
    activityId: "a1",
    source: "call",
    rating: 5,
    sentiment: "positive",
    comment: "Clear pricing and a simple start.",
    tags: ["pricing"],
    followUpRequired: false,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  },
  {
    id: "fb2",
    contactId: "ct2",
    contactName: "Bob Smith",
    companyId: "c2",
    companyName: "Globex Inc",
    opportunityId: "o2",
    activityId: "a2",
    source: "meeting",
    rating: 3,
    sentiment: "neutral",
    comment: "Training invite arrived late; wants a revised schedule.",
    tags: ["onboarding"],
    followUpRequired: true,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  },
];

function demoFeedback(): ClientFeedback[] {
  return [...demoFeedbackStore];
}

function demoRecommendations(): CrmRecommendation[] {
  return [
    {
      type: "feedback_recovery",
      priority: "high",
      score: 90,
      title: "Respond to Bob Smith’s onboarding feedback",
      reason: "Training invite arrived late — apologize and send a revised schedule.",
      contactId: "ct2",
      companyId: "c2",
      opportunityId: "o2",
      feedbackId: "fb2",
      dueAt: null,
    },
    {
      type: "positive_feedback",
      priority: "medium",
      score: 72,
      title: "Ask Alice Johnson for a check-in",
      reason: "She rated the last call 5/5 and the proposal is still open.",
      contactId: "ct1",
      companyId: "c1",
      opportunityId: "o1",
      dueAt: null,
    },
  ];
}

function demoPipeline(opportunities: Opportunity[]): PipelineData {
  const grouped = PIPELINE_STAGES_LOCAL.map((stage) => {
    const ops = opportunities.filter((o) => o.stage === stage);
    return {
      stage,
      label: STAGE_LABELS_LOCAL[stage],
      count: ops.length,
      totalAmount: ops.reduce((sum, o) => sum + o.amount, 0),
      currency: "USD",
      opportunities: ops,
    };
  });

  return {
    stages: grouped,
    totalAmount: opportunities.reduce((sum, o) => sum + o.amount, 0),
    totalCount: opportunities.length,
  };
}

const PIPELINE_STAGES_LOCAL: PipelineStage[] = [
  "prospecting",
  "qualification",
  "proposal",
  "negotiation",
  "closed_won",
  "closed_lost",
];

const STAGE_LABELS_LOCAL: Record<PipelineStage, string> = {
  prospecting: "Prospecting",
  qualification: "Qualification",
  proposal: "Proposal",
  negotiation: "Negotiation",
  closed_won: "Closed Won",
  closed_lost: "Closed Lost",
};

function normalizePipelinePayload(payload: unknown): PipelineData | null {
  if (!payload || typeof payload !== "object") return null;

  const obj = payload as Record<string, unknown>;
  if (Array.isArray(obj.stages)) {
    return payload as PipelineData;
  }

  // Backend returns { prospecting: Opportunity[], qualification: [...], ... }
  const grouped = PIPELINE_STAGES_LOCAL.map((stage) => {
    const rawItems = Array.isArray(obj[stage]) ? (obj[stage] as Record<string, unknown>[]) : [];
    const opportunities = rawItems.map(mapOpportunity);
    return {
      stage,
      label: STAGE_LABELS_LOCAL[stage],
      count: opportunities.length,
      totalAmount: opportunities.reduce((sum, o) => sum + o.amount, 0),
      currency: "USD",
      opportunities,
    };
  });

  return {
    stages: grouped,
    totalAmount: grouped.reduce((sum, s) => sum + s.totalAmount, 0),
    totalCount: grouped.reduce((sum, s) => sum + s.count, 0),
  };
}

// ---------------------------------------------------------------------------
// API functions
// ---------------------------------------------------------------------------

export async function fetchCompanies(organizationId?: string | null): Promise<Company[]> {
  if (isDemoMode()) return demoCompanies();
  try {
    const payload = await api.get<unknown>(withOrg(API_ENDPOINTS.crm.companies, organizationId));
    return unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapCompany);
  } catch {
    return [];
  }
}

export async function createCompany(
  payload: CreateCompanyPayload,
  organizationId?: string | null,
): Promise<Company> {
  if (!organizationId) throw new Error("organization_id is required");
  const raw = await api.post<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.crm.companies, organizationId),
    { ...payload, organization_id: organizationId },
  );
  return mapCompany(raw);
}

export async function fetchContacts(organizationId?: string | null): Promise<Contact[]> {
  if (isDemoMode()) return demoContacts();
  try {
    const payload = await api.get<unknown>(withOrg(API_ENDPOINTS.crm.contacts, organizationId));
    return unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapContact);
  } catch {
    return [];
  }
}

export async function createContact(
  payload: CreateContactPayload,
  organizationId?: string | null,
): Promise<Contact> {
  if (!organizationId) throw new Error("organization_id is required");
  const raw = await api.post<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.crm.contacts, organizationId),
    { ...payload, organization_id: organizationId },
  );
  return mapContact(raw);
}

export async function fetchLeads(organizationId?: string | null): Promise<Lead[]> {
  if (isDemoMode()) return demoLeads();
  try {
    const payload = await api.get<unknown>(withOrg(API_ENDPOINTS.crm.leads, organizationId));
    return unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapLead);
  } catch {
    return [];
  }
}

export async function createLead(
  payload: CreateLeadPayload,
  organizationId?: string | null,
): Promise<Lead> {
  if (!organizationId) throw new Error("organization_id is required");
  const raw = await api.post<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.crm.leads, organizationId),
    { ...payload, organization_id: organizationId },
  );
  return mapLead(raw);
}

export async function convertLead(id: string): Promise<Contact> {
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.crm.convertLead(id));
  return mapContact(raw);
}

export async function fetchOpportunities(organizationId?: string | null): Promise<Opportunity[]> {
  if (isDemoMode()) return demoOpportunities();
  try {
    const payload = await api.get<unknown>(
      withOrg(API_ENDPOINTS.crm.opportunities, organizationId),
    );
    return unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapOpportunity);
  } catch {
    return [];
  }
}

export async function createOpportunity(
  payload: CreateOpportunityPayload,
  organizationId?: string | null,
): Promise<Opportunity> {
  if (!organizationId) {
    throw new Error("organization_id is required to create an opportunity");
  }
  if (!payload.company_id) {
    throw new Error("company_id is required to create an opportunity");
  }
  const raw = await api.post<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.crm.opportunities, organizationId),
    {
      organization_id: organizationId,
      name: payload.title,
      stage: payload.stage,
      amount: payload.amount,
      currency: payload.currency ?? "USD",
      probability: payload.probability ?? 10,
      company_id: payload.company_id,
      contact_id: payload.contact_id ?? null,
      close_date: payload.close_date || null,
    },
  );
  return mapOpportunity(raw);
}

export async function updateOpportunityStage(
  id: string,
  payload: UpdateOpportunityStagePayload,
): Promise<Opportunity> {
  const raw = await api.patch<Record<string, unknown>>(API_ENDPOINTS.crm.opportunity(id), payload);
  return mapOpportunity(raw);
}

export async function fetchPipeline(organizationId?: string | null): Promise<PipelineData> {
  if (isDemoMode()) {
    const opps = demoOpportunities();
    return demoPipeline(opps);
  }
  try {
    const payload = await api.get<unknown>(withOrg(API_ENDPOINTS.crm.pipeline, organizationId));
    const normalized = normalizePipelinePayload(payload);
    if (normalized) return normalized;
    const opps = unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapOpportunity);
    return demoPipeline(opps);
  } catch {
    return demoPipeline([]);
  }
}

export async function fetchActivities(organizationId?: string | null): Promise<CrmActivity[]> {
  if (isDemoMode()) return demoActivities();
  try {
    const payload = await api.get<unknown>(withOrg(API_ENDPOINTS.crm.activities, organizationId));
    return unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapActivity);
  } catch {
    return [];
  }
}

export async function triggerFollowUp(id: string): Promise<CrmActivity> {
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.crm.followUp(id));
  return mapActivity(raw);
}

export async function fetchCalls(organizationId?: string | null): Promise<CrmActivity[]> {
  if (isDemoMode()) return demoActivities().filter((item) => item.type === "call");
  try {
    const payload = await api.get<unknown>(withOrg(API_ENDPOINTS.crm.calls, organizationId));
    return unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapActivity);
  } catch {
    return [];
  }
}

export async function createCall(
  payloadInput: CreateCallPayload,
  organizationId?: string | null,
): Promise<CrmActivity> {
  if (isDemoMode()) {
    const now = new Date().toISOString();
    return {
      id: `demo-call-${Date.now()}`,
      type: "call",
      subject: payloadInput.subject || "Client call",
      notes: payloadInput.notes ?? "",
      dueDate: payloadInput.due_at ?? "",
      completedAt: payloadInput.completed_at ?? now,
      opportunityId: payloadInput.opportunity_id ?? null,
      contactId: payloadInput.contact_id ?? null,
      contactName: "",
      companyId: payloadInput.company_id ?? null,
      direction: payloadInput.direction ?? "",
      outcome: payloadInput.outcome ?? "",
      durationMinutes: payloadInput.duration_minutes ?? null,
      recordingUrl: "",
      transcript: "",
      followUpSuggestion: "",
      createdAt: now,
      updatedAt: now,
    };
  }
  if (!organizationId) throw new Error("organization_id is required");
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.crm.calls, {
    organization_id: organizationId,
    type: "call",
    subject: payloadInput.subject || "Client call",
    due_at: payloadInput.due_at || null,
    completed_at: payloadInput.completed_at || null,
    contact_id: payloadInput.contact_id || null,
    company_id: payloadInput.company_id || null,
    opportunity_id: payloadInput.opportunity_id || null,
    direction: payloadInput.direction ?? "",
    outcome: payloadInput.outcome ?? "",
    notes: payloadInput.notes ?? "",
    duration_minutes: payloadInput.duration_minutes ?? null,
  });
  return mapActivity(raw);
}

export async function fetchFeedback(
  organizationId?: string | null,
  contactId?: string | null,
): Promise<ClientFeedback[]> {
  if (isDemoMode()) {
    const items = demoFeedback();
    return contactId ? items.filter((item) => item.contactId === contactId) : items;
  }
  try {
    const base = withOrg(API_ENDPOINTS.crm.feedback, organizationId);
    const path = contactId
      ? `${base}${base.includes("?") ? "&" : "?"}contact_id=${encodeURIComponent(contactId)}`
      : base;
    const payload = await api.get<unknown>(path);
    return unwrapList<Record<string, unknown>>(
      payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] },
    ).map(mapFeedback);
  } catch {
    return [];
  }
}

export async function createFeedback(
  payloadInput: CreateFeedbackPayload,
  organizationId?: string | null,
): Promise<ClientFeedback> {
  if (isDemoMode()) {
    const now = new Date().toISOString();
    const rating = payloadInput.rating ?? null;
    const sentiment =
      payloadInput.sentiment ??
      (rating !== null && rating >= 4
        ? "positive"
        : rating !== null && rating <= 2
          ? "negative"
          : "neutral");
    const item: ClientFeedback = {
      id: `demo-feedback-${Date.now()}`,
      contactId: payloadInput.contact_id ?? null,
      companyId: payloadInput.company_id ?? null,
      opportunityId: payloadInput.opportunity_id ?? null,
      activityId: payloadInput.activity_id ?? null,
      source: payloadInput.source ?? "manual",
      rating,
      sentiment,
      comment: payloadInput.comment,
      tags: payloadInput.tags ?? [],
      followUpRequired:
        payloadInput.follow_up_required ?? (rating !== null && rating <= 3),
      createdAt: now,
      updatedAt: now,
    };
    demoFeedbackStore.unshift(item);
    return item;
  }
  if (!organizationId) throw new Error("organization_id is required");
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.crm.feedback, {
    organization_id: organizationId,
    contact_id: payloadInput.contact_id || null,
    company_id: payloadInput.company_id || null,
    opportunity_id: payloadInput.opportunity_id || null,
    activity_id: payloadInput.activity_id || null,
    source: payloadInput.source ?? "manual",
    rating: payloadInput.rating ?? null,
    sentiment: payloadInput.sentiment,
    comment: payloadInput.comment,
    tags: payloadInput.tags ?? [],
    follow_up_required: payloadInput.follow_up_required,
  });
  return mapFeedback(raw);
}

export async function fetchRecommendations(
  organizationId?: string | null,
): Promise<CrmRecommendation[]> {
  if (isDemoMode()) return demoRecommendations();
  try {
    const payload = await api.get<unknown>(
      withOrg(API_ENDPOINTS.crm.recommendations, organizationId),
    );
    const list = unwrapList(payload as Record<string, unknown>[] | { results?: Record<string, unknown>[] });
    return list.map(mapRecommendation).filter((item) => item.title);
  } catch {
    return [];
  }
}

export async function fetchClientInsights(
  contactId: string,
  organizationId?: string | null,
): Promise<ClientInsights | null> {
  if (!contactId) return null;
  if (isDemoMode()) {
    const contact = demoContacts().find((item) => item.id === contactId) ?? demoContacts()[0];
    const company = demoCompanies().find((item) => item.id === contact.companyId) ?? null;
    const activities = demoActivities().filter(
      (item) => item.contactId === contact.id || item.companyId === contact.companyId,
    );
    const feedback = demoFeedback().filter(
      (item) => item.contactId === contact.id || item.companyId === contact.companyId,
    );
    const opportunities = demoOpportunities().filter(
      (item) => item.contactId === contact.id || item.companyId === contact.companyId,
    );
    const ratings = feedback.flatMap((item) => (item.rating ? [item.rating] : []));
    return {
      contact,
      company,
      healthScore: feedback.some((item) => item.followUpRequired) ? 58 : 82,
      healthLabel: feedback.some((item) => item.followUpRequired) ? "Monitor" : "Healthy",
      lastContactAt: activities[0]?.createdAt ?? null,
      nextDueAt: activities[0]?.dueDate ?? null,
      callCount: activities.filter((item) => item.type === "call").length,
      activityCount: activities.length,
      feedbackCount: feedback.length,
      averageRating: ratings.length ? ratings.reduce((a, b) => a + b, 0) / ratings.length : null,
      openOpportunityCount: opportunities.filter(
        (item) => item.stage !== "closed_won" && item.stage !== "closed_lost",
      ).length,
      openOpportunityAmount: String(
        opportunities.reduce((sum, item) => sum + item.amount, 0),
      ),
      overdueCount: 0,
      recentActivities: activities,
      recentFeedback: feedback,
      openOpportunities: opportunities,
      recommendations: demoRecommendations().filter(
        (item) => item.contactId === contact.id || item.companyId === contact.companyId,
      ),
    };
  }
  try {
    const path = withOrg(API_ENDPOINTS.crm.clientInsights(contactId), organizationId);
    const raw = (await api.get<Record<string, unknown>>(path)) as Record<string, unknown>;
    const contactRaw = (raw.contact as Record<string, unknown> | undefined) ?? {};
    const companyRaw = raw.company as Record<string, unknown> | null | undefined;
    return {
      contact: mapContact(contactRaw),
      company: companyRaw ? mapCompany(companyRaw) : null,
      healthScore: pickNumber(raw, "healthScore", "health_score"),
      healthLabel: pickString(raw, "healthLabel", "health_label") || "Monitor",
      lastContactAt: (raw.lastContactAt ?? raw.last_contact_at ?? null) as string | null,
      nextDueAt: (raw.nextDueAt ?? raw.next_due_at ?? null) as string | null,
      callCount: pickNumber(raw, "callCount", "call_count"),
      activityCount: pickNumber(raw, "activityCount", "activity_count"),
      feedbackCount: pickNumber(raw, "feedbackCount", "feedback_count"),
      averageRating:
        raw.averageRating === null || raw.average_rating === null
          ? null
          : pickNumber(raw, "averageRating", "average_rating"),
      openOpportunityCount: pickNumber(
        raw,
        "openOpportunityCount",
        "open_opportunity_count",
      ),
      openOpportunityAmount: String(
        raw.openOpportunityAmount ?? raw.open_opportunity_amount ?? "0",
      ),
      overdueCount: pickNumber(raw, "overdueCount", "overdue_count"),
      recentActivities: ((raw.recentActivities ?? raw.recent_activities ?? []) as Record<
        string,
        unknown
      >[]).map(mapActivity),
      recentFeedback: ((raw.recentFeedback ?? raw.recent_feedback ?? []) as Record<
        string,
        unknown
      >[]).map(mapFeedback),
      openOpportunities: ((raw.openOpportunities ?? raw.open_opportunities ?? []) as Record<
        string,
        unknown
      >[]).map(mapOpportunity),
      recommendations: ((raw.recommendations ?? []) as Record<string, unknown>[]).map(
        mapRecommendation,
      ),
    };
  } catch {
    return null;
  }
}
