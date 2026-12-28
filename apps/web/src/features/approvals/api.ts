import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type { ApprovalItem, ApprovalSummary } from "@/features/approvals/types";

export function fetchApprovalItems(
  orgId: string,
  filters?: { status?: string; source?: string },
): Promise<ApprovalItem[]> {
  let path = withOrg(API_ENDPOINTS.approvals.list, orgId);
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  if (filters?.source) path += `&source=${encodeURIComponent(filters.source)}`;
  return api.get<ApprovalItem[]>(path);
}

export function fetchApprovalSummary(orgId: string): Promise<ApprovalSummary> {
  return api.get<ApprovalSummary>(withOrg(API_ENDPOINTS.approvals.summary, orgId));
}

export function decideApprovalItem(
  orgId: string,
  source: string,
  recordId: string,
  decision: "approve" | "reject",
  notes: string,
): Promise<ApprovalItem> {
  return api.post<ApprovalItem>(withOrg(API_ENDPOINTS.approvals.decide(source, recordId), orgId), {
    organization_id: orgId,
    decision,
    notes,
  });
}
