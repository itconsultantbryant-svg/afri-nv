export type IntegrationConnection = {
  id: string;
  provider: string;
  display_name: string;
  category: string;
  status: string;
  auth_type: string;
  config: Record<string, unknown>;
  has_credentials: boolean;
  scopes: string[];
  is_active: boolean;
  connected_at: string | null;
  last_checked_at: string | null;
  last_error: string;
};

export type Integration = {
  provider: string;
  name: string;
  category: string;
  description: string;
  mode: "native" | "oauth" | "credentials" | string;
  route: string;
  featured: boolean;
  tier: number;
  capabilities: string[];
  scopes: string[];
  required_fields?: string[];
  secret_fields?: string[];
  connected: boolean;
  connection: IntegrationConnection | null;
};

export type IntegrationCatalog = {
  categories: string[];
  integrations: Integration[];
  connected_count: number;
};

export type IntegrationTestResult = {
  ok: boolean;
  errors: string[];
  connection: IntegrationConnection;
};

export type IntegrationEvent = {
  id: string;
  provider: string;
  event_type: string;
  message: string;
  metadata: Record<string, unknown>;
  created_at: string;
};
