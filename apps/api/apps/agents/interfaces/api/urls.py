from __future__ import annotations

from django.urls import path

from apps.agents.interfaces.api.views import (
    AgentCatalogView,
    AgentDetailView,
    AgentListCreateView,
    AgentRunsListView,
    AgentRunView,
    AIActivityListView,
    AIEmployeeCatalogView,
    CommandView,
    EmployeeDetailView,
    EmployeeListCreateView,
    EmployeeSeedView,
    GoalDetailView,
    GoalListCreateView,
    MemoryDetailView,
    MemoryListCreateView,
    PerformanceView,
    TaskApproveView,
    TaskDetailView,
    TaskExecuteView,
    TaskListCreateView,
)

app_name = "agents"

urlpatterns = [
    path("catalog/", AgentCatalogView.as_view(), name="catalog"),
    path("employees/catalog/", AIEmployeeCatalogView.as_view(), name="employee-catalog"),
    path("employees/", EmployeeListCreateView.as_view(), name="employees"),
    path("employees/seed/", EmployeeSeedView.as_view(), name="employees-seed"),
    path("employees/<uuid:employee_id>/", EmployeeDetailView.as_view(), name="employee-detail"),
    path("tasks/", TaskListCreateView.as_view(), name="tasks"),
    path("tasks/<uuid:task_id>/", TaskDetailView.as_view(), name="task-detail"),
    path("tasks/<uuid:task_id>/execute/", TaskExecuteView.as_view(), name="task-execute"),
    path(
        "tasks/<uuid:task_id>/<str:decision>/",
        TaskApproveView.as_view(),
        name="task-approve",
    ),
    path("command/", CommandView.as_view(), name="command"),
    path("activity/", AIActivityListView.as_view(), name="activity"),
    path("goals/", GoalListCreateView.as_view(), name="goals"),
    path("goals/<uuid:goal_id>/", GoalDetailView.as_view(), name="goal-detail"),
    path("performance/", PerformanceView.as_view(), name="performance"),
    path("memories/", MemoryListCreateView.as_view(), name="memories"),
    path("memories/<uuid:memory_id>/", MemoryDetailView.as_view(), name="memory-detail"),
    path("", AgentListCreateView.as_view(), name="list-create"),
    path("<uuid:agent_id>/", AgentDetailView.as_view(), name="detail"),
    path("<uuid:agent_id>/run/", AgentRunView.as_view(), name="run"),
    path("<uuid:agent_id>/runs/", AgentRunsListView.as_view(), name="runs"),
]
