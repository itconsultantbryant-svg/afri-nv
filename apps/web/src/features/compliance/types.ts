export type ComplianceRecord = {
  id: string;
  organization_id: string;
  title: string;
  description: string;
  category: string;
  status: string;
  risk_level: string;
  owner_name: string;
  reference: string;
  due_date: string | null;
  review_date: string | null;
  completed_at: string | null;
  evidence_notes: string;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type ComplianceSummary = {
  total: number;
  open: number;
  overdue: number;
  due_soon: number;
  high_risk: number;
  policies: number;
  licenses: number;
};
