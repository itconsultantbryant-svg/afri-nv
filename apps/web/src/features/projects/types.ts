export type Project = {
  id: string;
  organization_id: string;
  name: string;
  description: string;
  status: string;
  priority: string;
  start_date: string | null;
  due_date: string | null;
  budget_amount: string;
  actual_spend: string;
  currency: string;
  owner: string | null;
  team: unknown[];
  progress: number;
  task_count: number;
  completed_tasks: number;
  overdue_tasks: number;
  created_at: string;
  updated_at: string;
};

export type ProjectTask = {
  id: string;
  organization_id: string;
  project: string;
  project_name: string;
  title: string;
  description: string;
  status: string;
  priority: string;
  assignee_name: string;
  assignee: string | null;
  due_date: string | null;
  estimated_hours: string;
  logged_hours: string;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
};

export type ProjectsSummary = {
  projects: number;
  active_projects: number;
  tasks: number;
  open_tasks: number;
  completed_tasks: number;
  overdue_tasks: number;
};
