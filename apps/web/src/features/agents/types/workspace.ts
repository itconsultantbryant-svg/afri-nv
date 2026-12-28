export type AIEmployee = {
  id: string;
  organization_id: string;
  type: string;
  name: string;
  description: string;
  system_prompt?: string;
  tools?: unknown[];
  is_active: boolean;
  config?: Record<string, unknown>;
  department: string;
  job_title: string;
  responsibilities: string[];
  objectives: string[];
  kpis: string[];
  permissions: string[];
  approval_authority: string;
  work_schedule: string;
  reporting_frequency: string;
  status: "active" | "paused" | "archived" | string;
  onboarding_completed: boolean;
  performance_target: Record<string, unknown>;
  avatar_color: string;
  supervisor_id: string | null;
  hired_at: string | null;
  open_tasks: number;
  completed_tasks: number;
  created_at: string;
  updated_at: string;
};

export type EmployeeRole = {
  title: string;
  department: string;
  type: string;
  description: string;
};

export type EmployeeCatalog = {
  departments: string[];
  roles: EmployeeRole[];
};

export type AgentTaskAgent = {
  id: string;
  name: string;
  job_title: string;
  department: string;
  type: string;
};

export type AgentTask = {
  id: string;
  organization_id: string;
  agent: AgentTaskAgent | null;
  parent_id: string | null;
  title: string;
  description: string;
  department: string;
  priority: "low" | "normal" | "high" | "urgent" | string;
  status:
    | "pending"
    | "assigned"
    | "in_progress"
    | "waiting_information"
    | "awaiting_approval"
    | "completed"
    | "failed"
    | "cancelled"
    | string;
  progress: number;
  deadline: string | null;
  requested_by_id: string | null;
  result: string;
  error: string;
  requires_approval: boolean;
  approval_status: string;
  execution_log: Record<string, unknown>[];
  metadata: Record<string, unknown>;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
};

export type AgentGoal = {
  id: string;
  organization_id: string;
  title: string;
  description: string;
  category: string;
  department: string;
  owner_agent_id: string | null;
  owner_agent_name: string | null;
  owner_user_id: string | null;
  kpi: string;
  baseline_value: string;
  target_value: string;
  current_value: string;
  unit: string;
  deadline: string | null;
  status: string;
  progress: number;
  notes: string;
  created_at: string;
  updated_at: string;
};

export type AgentPerformanceRow = {
  id: string;
  name: string;
  job_title: string;
  department: string;
  status: string;
  tasks_assigned: number;
  tasks_completed: number;
  completion_rate: number;
  goals: number;
  goal_progress: number;
};

export type AgentPerformance = {
  totals: {
    employees: number;
    active_employees: number;
    tasks: number;
    completed: number;
    pending: number;
    overdue: number;
    awaiting_approval: number;
    completion_rate: number;
  };
  employees: AgentPerformanceRow[];
};

export type CommandMode = "auto" | "ask" | "analyze" | "create" | "execute" | "automate";

export type CommandResult = {
  task_id: string;
  activity_id?: string;
  mode?: CommandMode;
  status: string;
  answer: string;
  error: string;
  department: string;
  agent: AgentTaskAgent | null;
  requires_approval: boolean;
  metadata: Record<string, unknown>;
  execution_log: Record<string, unknown>[];
  created_at: string;
};

export type AIActivity = {
  id: string;
  organization_id: string;
  actor_id: string | null;
  agent: AgentTaskAgent | null;
  task_id: string | null;
  mode: CommandMode;
  instruction: string;
  summary: string;
  status: string;
  tool: string;
  requires_approval: boolean;
  data_retrieved: string[];
  metadata: Record<string, unknown>;
  created_at: string;
};

export const DEPARTMENT_SLUGS: Record<string, string> = {
  hr: "Human Resources",
  operations: "Operations",
  projects: "Projects",
  sales: "Sales",
};

export const DEPARTMENTS = [
  "Finance",
  "Human Resources",
  "Operations",
  "Sales",
  "Marketing",
  "Customer Support",
  "Projects",
  "Administration",
  "Executive",
];
