import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type { Project, ProjectsSummary, ProjectTask } from "@/features/projects/types";

export function fetchProjectsSummary(orgId: string): Promise<ProjectsSummary> {
  return api.get<ProjectsSummary>(withOrg(API_ENDPOINTS.projects.summary, orgId));
}

export function fetchProjects(orgId: string, filters?: { status?: string }): Promise<Project[]> {
  let path = withOrg(API_ENDPOINTS.projects.projects, orgId);
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  return api.get<Project[]>(path);
}

export function createProject(orgId: string, payload: Record<string, unknown>): Promise<Project> {
  return api.post<Project>(API_ENDPOINTS.projects.projects, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateProject(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<Project> {
  return api.patch<Project>(withOrg(API_ENDPOINTS.projects.project(id), orgId), payload);
}

export function deleteProject(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.projects.project(id), orgId));
}

export function fetchTasks(
  orgId: string,
  filters?: { projectId?: string; status?: string },
): Promise<ProjectTask[]> {
  let path = withOrg(API_ENDPOINTS.projects.tasks, orgId);
  if (filters?.projectId) path += `&project_id=${encodeURIComponent(filters.projectId)}`;
  if (filters?.status) path += `&status=${encodeURIComponent(filters.status)}`;
  return api.get<ProjectTask[]>(path);
}

export function createTask(orgId: string, payload: Record<string, unknown>): Promise<ProjectTask> {
  return api.post<ProjectTask>(API_ENDPOINTS.projects.tasks, {
    ...payload,
    organization_id: orgId,
  });
}

export function updateTask(
  orgId: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<ProjectTask> {
  return api.patch<ProjectTask>(withOrg(API_ENDPOINTS.projects.task(id), orgId), payload);
}

export function deleteTask(orgId: string, id: string): Promise<void> {
  return api.delete<void>(withOrg(API_ENDPOINTS.projects.task(id), orgId));
}
