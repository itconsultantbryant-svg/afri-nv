export type OperationBase = {
  id: string;
  organization_id: string;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type Department = OperationBase & {
  name: string;
  code: string;
  description: string;
  manager_name: string;
  cost_center: string;
  status: string;
};

export type Asset = OperationBase & {
  name: string;
  asset_tag: string;
  category: string;
  status: string;
  description: string;
  location: string;
  assigned_to_name: string;
  serial_number: string;
  purchase_date: string | null;
  purchase_cost: string;
  current_value: string;
  currency: string;
  warranty_until: string | null;
  notes: string;
};

export type SoftwareLicense = OperationBase & {
  name: string;
  vendor: string;
  seats_total: number;
  seats_used: number;
  cost: string;
  currency: string;
  billing_cycle: string;
  renewal_date: string | null;
  owner_name: string;
  status: string;
  notes: string;
};

export type Contract = OperationBase & {
  title: string;
  counterparty: string;
  contract_type: string;
  status: string;
  start_date: string | null;
  end_date: string | null;
  renewal_date: string | null;
  value_amount: string;
  currency: string;
  owner_name: string;
  notes: string;
};

export type BusinessObjective = OperationBase & {
  title: string;
  description: string;
  department: string;
  owner_name: string;
  period: string;
  metric_name: string;
  target_value: string;
  current_value: string;
  unit: string;
  progress: number;
  status: string;
  due_date: string | null;
};

export type OperationsSummary = {
  departments: number;
  active_departments: number;
  assets: number;
  active_assets: number;
  asset_value: string;
  maintenance_assets: number;
  licenses: number;
  license_seats_total: number;
  license_seats_used: number;
  licenses_renewing_30d: number;
  contracts: number;
  active_contracts: number;
  contracts_expiring_60d: number;
  objectives: number;
  objectives_achieved: number;
  objectives_at_risk: number;
  average_objective_progress: number;
};
