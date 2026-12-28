import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type {
  Asset,
  BusinessObjective,
  Contract,
  Department,
  OperationsSummary,
  SoftwareLicense,
} from "@/features/operations/types";

export function fetchOperationsSummary(orgId: string): Promise<OperationsSummary> {
  return api.get<OperationsSummary>(withOrg(API_ENDPOINTS.operations.summary, orgId));
}

export function fetchDepartments(orgId: string): Promise<Department[]> {
  return api.get<Department[]>(withOrg(API_ENDPOINTS.operations.departments, orgId));
}

export function createDepartment(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<Department> {
  return api.post<Department>(API_ENDPOINTS.operations.departments, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateDepartment(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<Department> {
  return api.patch<Department>(withOrg(API_ENDPOINTS.operations.department(id), orgId), payload);
}

export function deleteDepartment(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.operations.department(id), orgId));
}

export function fetchAssets(orgId: string): Promise<Asset[]> {
  return api.get<Asset[]>(withOrg(API_ENDPOINTS.operations.assets, orgId));
}

export function createAsset(orgId: string, payload: Record<string, unknown>): Promise<Asset> {
  return api.post<Asset>(API_ENDPOINTS.operations.assets, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateAsset(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<Asset> {
  return api.patch<Asset>(withOrg(API_ENDPOINTS.operations.asset(id), orgId), payload);
}

export function deleteAsset(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.operations.asset(id), orgId));
}

export function fetchLicenses(orgId: string): Promise<SoftwareLicense[]> {
  return api.get<SoftwareLicense[]>(withOrg(API_ENDPOINTS.operations.licenses, orgId));
}

export function createLicense(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<SoftwareLicense> {
  return api.post<SoftwareLicense>(API_ENDPOINTS.operations.licenses, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateLicense(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<SoftwareLicense> {
  return api.patch<SoftwareLicense>(withOrg(API_ENDPOINTS.operations.license(id), orgId), payload);
}

export function deleteLicense(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.operations.license(id), orgId));
}

export function fetchContracts(orgId: string): Promise<Contract[]> {
  return api.get<Contract[]>(withOrg(API_ENDPOINTS.operations.contracts, orgId));
}

export function createContract(orgId: string, payload: Record<string, unknown>): Promise<Contract> {
  return api.post<Contract>(API_ENDPOINTS.operations.contracts, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateContract(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<Contract> {
  return api.patch<Contract>(withOrg(API_ENDPOINTS.operations.contract(id), orgId), payload);
}

export function deleteContract(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.operations.contract(id), orgId));
}

export function fetchObjectives(orgId: string): Promise<BusinessObjective[]> {
  return api.get<BusinessObjective[]>(withOrg(API_ENDPOINTS.operations.objectives, orgId));
}

export function createObjective(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<BusinessObjective> {
  return api.post<BusinessObjective>(API_ENDPOINTS.operations.objectives, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateObjective(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<BusinessObjective> {
  return api.patch<BusinessObjective>(
    withOrg(API_ENDPOINTS.operations.objective(id), orgId),
    payload,
  );
}

export function deleteObjective(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.operations.objective(id), orgId));
}
