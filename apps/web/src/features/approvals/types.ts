export type ApprovalSource = "finance" | "hr" | "procurement" | "ai";

export type ApprovalUser = {
  id: string;
  email: string;
  name: string;
};

export type ApprovalItem = {
  id: string;
  source: ApprovalSource;
  source_id: string;
  entity_type: string;
  entity_id: string;
  action: string;
  title: string;
  description: string;
  amount: string | null;
  currency: string | null;
  status: string;
  requested_by: ApprovalUser | null;
  requested_at: string | null;
  decided_by: ApprovalUser | null;
  decided_at: string | null;
  decision_notes: string;
  metadata: Record<string, unknown>;
};

export type ApprovalSummary = {
  total: number;
  pending: number;
  approved: number;
  rejected: number;
  by_source: Record<string, number>;
  pending_by_source: Record<string, number>;
};
