export type Employee = {
  id: string;
  organization_id: string;
  employee_no: string;
  first_name: string;
  last_name: string;
  full_name: string;
  email: string;
  phone: string;
  department: string;
  position: string;
  employment_type: string;
  status: string;
  hire_date: string | null;
  contract_end_date: string | null;
  salary: string | null;
  currency: string;
  emergency_contact: string;
  notes: string;
  created_at: string;
  updated_at: string;
};

export type LeaveRequest = {
  id: string;
  organization_id: string;
  employee: string;
  employee_name: string;
  employee_department: string;
  leave_type: string;
  start_date: string;
  end_date: string;
  days: string;
  reason: string;
  status: string;
  decided_at: string | null;
  decision_notes: string;
  created_at: string;
  updated_at: string;
};

export type HrSummary = {
  employees: number;
  active_employees: number;
  departments: string[];
  pending_leave: number;
  approved_leave: number;
  contracts_expiring_60d: number;
};
