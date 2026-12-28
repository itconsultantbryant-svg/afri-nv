import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type {
  AgentGoal,
  AgentPerformance,
  AgentTask,
  AIActivity,
  AIEmployee,
  CommandMode,
  CommandResult,
  EmployeeCatalog,
} from "@/features/agents/types/workspace";

export async function fetchEmployeeCatalog(): Promise<EmployeeCatalog> {
  return api.get<EmployeeCatalog>(API_ENDPOINTS.agents.employeeCatalog);
}

export async function fetchEmployees(
  orgId: string,
  filters?: { department?: string; status?: string },
): Promise<AIEmployee[]> {
  let path = withOrg(API_ENDPOINTS.agents.employees, orgId);
  if (filters?.department) path += `&department=${encodeURIComponent(filters.department)}`;
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  return api.get<AIEmployee[]>(path);
}

export async function seedEmployees(orgId: string): Promise<AIEmployee[]> {
  return api.post<AIEmployee[]>(API_ENDPOINTS.agents.employeeSeed, {
    organization_id: orgId,
  });
}

export async function createEmployee(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<AIEmployee> {
  return api.post<AIEmployee>(API_ENDPOINTS.agents.employees, {
    ...payload,
    organization_id: orgId,
  });
}

export async function updateEmployee(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<AIEmployee> {
  return api.patch<AIEmployee>(withOrg(API_ENDPOINTS.agents.employee(id), orgId), payload);
}

export async function fetchTasks(
  orgId: string,
  filters?: { status?: string; department?: string; agentId?: string },
): Promise<AgentTask[]> {
  let path = withOrg(API_ENDPOINTS.agents.tasks, orgId);
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  if (filters?.department) path += `&department=${encodeURIComponent(filters.department)}`;
  if (filters?.agentId) path += `&agent_id=${encodeURIComponent(filters.agentId)}`;
  return api.get<AgentTask[]>(path);
}

export async function createTask(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<AgentTask> {
  return api.post<AgentTask>(API_ENDPOINTS.agents.tasks, {
    ...payload,
    organization_id: orgId,
  });
}

export async function executeTask(orgId: string, taskId: string): Promise<AgentTask> {
  return api.post<AgentTask>(withOrg(API_ENDPOINTS.agents.taskExecute(taskId), orgId), {});
}

export async function decideTask(
  orgId: string,
  taskId: string,
  decision: "approve" | "reject",
): Promise<AgentTask> {
  return api.post<AgentTask>(
    withOrg(API_ENDPOINTS.agents.taskDecision(taskId, decision), orgId),
    {},
  );
}

export async function sendCommand(
  orgId: string,
  message: string,
  options?: { agentId?: string; department?: string; mode?: CommandMode },
): Promise<CommandResult> {
  return api.post<CommandResult>(API_ENDPOINTS.agents.command, {
    organization_id: orgId,
    message,
    agent_id: options?.agentId ?? null,
    department: options?.department ?? "",
    mode: options?.mode ?? "auto",
  });
}

export async function fetchActivity(
  orgId: string,
  filters?: { mode?: string; status?: string; limit?: number },
): Promise<AIActivity[]> {
  let path = withOrg(API_ENDPOINTS.agents.activity, orgId);
  if (filters?.mode) path += `&mode=${encodeURIComponent(filters.mode)}`;
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  if (filters?.limit) path += `&limit=${filters.limit}`;
  return api.get<AIActivity[]>(path);
}

export async function fetchGoals(orgId: string): Promise<AgentGoal[]> {
  return api.get<AgentGoal[]>(withOrg(API_ENDPOINTS.agents.goals, orgId));
}

export async function createGoal(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<AgentGoal> {
  return api.post<AgentGoal>(API_ENDPOINTS.agents.goals, {
    ...payload,
    organization_id: orgId,
  });
}

export async function updateGoal(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<AgentGoal> {
  return api.patch<AgentGoal>(withOrg(API_ENDPOINTS.agents.goal(id), orgId), payload);
}

export async function fetchPerformance(orgId: string): Promise<AgentPerformance> {
  return api.get<AgentPerformance>(withOrg(API_ENDPOINTS.agents.performance, orgId));
}
