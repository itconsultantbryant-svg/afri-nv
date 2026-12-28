import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type { Employee, HrSummary, LeaveRequest } from "@/features/hr/types";

export function fetchHrSummary(orgId: string): Promise<HrSummary> {
  return api.get<HrSummary>(withOrg(API_ENDPOINTS.hr.summary, orgId));
}

export function fetchEmployees(
  orgId: string,
  filters?: { department?: string; status?: string },
): Promise<Employee[]> {
  let path = withOrg(API_ENDPOINTS.hr.employees, orgId);
  if (filters?.department) path += `&department=${encodeURIComponent(filters.department)}`;
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  return api.get<Employee[]>(path);
}

export function createEmployee(orgId: string, payload: Record<string, unknown>): Promise<Employee> {
  return api.post<Employee>(API_ENDPOINTS.hr.employees, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateEmployee(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<Employee> {
  return api.patch<Employee>(withOrg(API_ENDPOINTS.hr.employee(id), orgId), payload);
}

export function deleteEmployee(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.hr.employee(id), orgId));
}

export function fetchLeave(orgId: string, filters?: { status?: string }): Promise<LeaveRequest[]> {
  let path = withOrg(API_ENDPOINTS.hr.leave, orgId);
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  return api.get<LeaveRequest[]>(path);
}

export function createLeave(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<LeaveRequest> {
  return api.post<LeaveRequest>(API_ENDPOINTS.hr.leave, {
    ...payload,
    organization_id: orgId,
  });
}

export function decideLeave(
  orgId: string,
  id: string,
  decision: "approve" | "reject",
  notes = "",
): Promise<LeaveRequest> {
  return api.post<LeaveRequest>(withOrg(API_ENDPOINTS.hr.leaveDecision(id, decision), orgId), {
    notes,
  });
}
