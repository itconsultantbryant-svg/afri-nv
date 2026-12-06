export type PipelineStage =
  "prospecting" | "qualification" | "proposal" | "negotiation" | "closed_won" | "closed_lost";

export const PIPELINE_STAGES: PipelineStage[] = [
  "prospecting",
  "qualification",
  "proposal",
  "negotiation",
  "closed_won",
  "closed_lost",
];

export const STAGE_LABELS: Record<PipelineStage, string> = {
  prospecting: "Prospecting",
  qualification: "Qualification",
  proposal: "Proposal",
  negotiation: "Negotiation",
  closed_won: "Closed Won",
  closed_lost: "Closed Lost",
};

export type Company = {
  id: string;
  name: string;
  domain: string;
  industry: string;
  size: string;
  website: string;
  phone: string;
  address: string;
  createdAt: string;
  updatedAt: string;
};

export type Contact = {
  id: string;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  title: string;
  companyId: string | null;
  companyName: string;
  createdAt: string;
  updatedAt: string;
};

export type Lead = {
  id: string;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  company: string;
  source: string;
  status: string;
  notes: string;
  convertedAt: string | null;
  createdAt: string;
  updatedAt: string;
};

export type Opportunity = {
  id: string;
  title: string;
  stage: PipelineStage;
  amount: number;
  currency: string;
  probability: number;
  companyId: string | null;
  companyName: string;
  contactId: string | null;
  contactName: string;
  closeDate: string;
  description: string;
  createdAt: string;
  updatedAt: string;
};

export type CrmActivity = {
  id: string;
  type: string;
  subject: string;
  notes: string;
  dueDate: string;
  completedAt: string | null;
  opportunityId: string | null;
  contactId: string | null;
  contactName: string;
  companyId: string | null;
  companyName?: string;
  direction?: string;
  outcome?: string;
  durationMinutes?: number | null;
  recordingUrl?: string;
  transcript?: string;
  followUpSuggestion: string;
  createdAt: string;
  updatedAt: string;
};

export type ClientFeedback = {
  id: string;
  contactId: string | null;
  contactName?: string;
  companyId: string | null;
  companyName?: string;
  opportunityId: string | null;
  activityId: string | null;
  source: string;
  rating: number | null;
  sentiment: string;
  comment: string;
  tags: string[];
  followUpRequired: boolean;
  createdAt: string;
  updatedAt: string;
};

export type CrmRecommendation = {
  type: string;
  priority: string;
  score: number;
  title: string;
  reason: string;
  contactId: string | null;
  companyId: string | null;
  opportunityId?: string | null;
  activityId?: string | null;
  feedbackId?: string | null;
  dueAt: string | null;
};

export type ClientInsights = {
  contact: Contact;
  company: Company | null;
  healthScore: number;
  healthLabel: string;
  lastContactAt: string | null;
  nextDueAt: string | null;
  callCount: number;
  activityCount: number;
  feedbackCount: number;
  averageRating: number | null;
  openOpportunityCount: number;
  openOpportunityAmount: string;
  overdueCount: number;
  recentActivities: CrmActivity[];
  recentFeedback: ClientFeedback[];
  openOpportunities: Opportunity[];
  recommendations: CrmRecommendation[];
};

export type CreateCallPayload = {
  subject: string;
  contact_id?: string | null;
  company_id?: string | null;
  opportunity_id?: string | null;
  direction?: string;
  outcome?: string;
  notes?: string;
  duration_minutes?: number | null;
  due_at?: string | null;
  completed_at?: string | null;
};

export type CreateFeedbackPayload = {
  contact_id?: string | null;
  company_id?: string | null;
  opportunity_id?: string | null;
  activity_id?: string | null;
  source?: string;
  rating?: number | null;
  sentiment?: string;
  comment: string;
  tags?: string[];
  follow_up_required?: boolean;
};

export type CreateCompanyPayload = {
  name: string;
  domain?: string;
  industry?: string;
  size?: string;
  website?: string;
  phone?: string;
  address?: string;
};

export type CreateContactPayload = {
  first_name: string;
  last_name: string;
  email?: string;
  phone?: string;
  title?: string;
  company_id?: string;
};

export type CreateLeadPayload = {
  first_name: string;
  last_name: string;
  email?: string;
  phone?: string;
  company?: string;
  source?: string;
  status?: string;
  notes?: string;
};

export type CreateOpportunityPayload = {
  title: string;
  stage: PipelineStage;
  amount: number;
  currency?: string;
  probability?: number;
  company_id: string;
  contact_id?: string;
  close_date?: string;
  description?: string;
};

export type UpdateOpportunityStagePayload = {
  stage: PipelineStage;
};

export type PipelineData = {
  stages: {
    stage: PipelineStage;
    label: string;
    count: number;
    totalAmount: number;
    currency: string;
    opportunities: Opportunity[];
  }[];
  totalAmount: number;
  totalCount: number;
};
