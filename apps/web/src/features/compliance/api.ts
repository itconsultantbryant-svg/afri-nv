import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type { ComplianceRecord, ComplianceSummary } from "@/features/compliance/types";

export function fetchComplianceSummary(orgId: string): Promise<ComplianceSummary> {
  return api.get<ComplianceSummary>(withOrg(API_ENDPOINTS.compliance.summary, orgId));
}

export function fetchComplianceRecords(
  orgId: string,
  filters?: { category?: string; status?: string; riskLevel?: string },
): Promise<ComplianceRecord[]> {
  let path = withOrg(API_ENDPOINTS.compliance.records, orgId);
  if (filters?.category) path += `&category=${encodeURIComponent(filters.category)}`;
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  if (filters?.riskLevel) path += `&risk_level=${encodeURIComponent(filters.riskLevel)}`;
  return api.get<ComplianceRecord[]>(path);
}

export function createComplianceRecord(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<ComplianceRecord> {
  return api.post<ComplianceRecord>(API_ENDPOINTS.compliance.records, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateComplianceRecord(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<ComplianceRecord> {
  return api.patch<ComplianceRecord>(withOrg(API_ENDPOINTS.compliance.record(id), orgId), payload);
}

export function deleteComplianceRecord(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.compliance.record(id), orgId));
}
