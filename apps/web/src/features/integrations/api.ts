import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type {
  IntegrationCatalog,
  IntegrationConnection,
  IntegrationEvent,
  IntegrationTestResult,
} from "@/features/integrations/types";

export function fetchIntegrationsCatalog(orgId: string): Promise<IntegrationCatalog> {
  return api.get<IntegrationCatalog>(withOrg(API_ENDPOINTS.integrations.catalog, orgId));
}

export function connectIntegration(
  orgId: string,
  payload: {
    provider: string;
    config?: Record<string, unknown>;
    credentials?: Record<string, unknown>;
  },
): Promise<IntegrationConnection> {
  return api.post<IntegrationConnection>(API_ENDPOINTS.integrations.connect, {
    ...payload,
    organization_id: orgId,
  });
}

export function testIntegration(orgId: string, provider: string): Promise<IntegrationTestResult> {
  return api.post<IntegrationTestResult>(
    withOrg(API_ENDPOINTS.integrations.test(provider), orgId),
    {},
  );
}

export function disconnectIntegration(
  orgId: string,
  provider: string,
): Promise<IntegrationConnection> {
  return api.post<IntegrationConnection>(
    withOrg(API_ENDPOINTS.integrations.disconnect(provider), orgId),
    {},
  );
}

export function fetchIntegrationEvents(
  orgId: string,
  provider?: string,
): Promise<IntegrationEvent[]> {
  let path = withOrg(API_ENDPOINTS.integrations.events, orgId);
  if (provider) path += `&provider=${encodeURIComponent(provider)}`;
  return api.get<IntegrationEvent[]>(path);
}
