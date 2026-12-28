from __future__ import annotations

from django.urls import path

from apps.projects.interfaces.api.views import (
    ProjectDetailView,
    ProjectListCreateView,
    ProjectsSummaryView,
    ProjectTaskDetailView,
    ProjectTaskListCreateView,
)

app_name = "projects"

urlpatterns = [
    path("summary/", ProjectsSummaryView.as_view(), name="summary"),
    path("projects/", ProjectListCreateView.as_view(), name="projects"),
    path("projects/<uuid:project_id>/", ProjectDetailView.as_view(), name="project-detail"),
    path("tasks/", ProjectTaskListCreateView.as_view(), name="tasks"),
    path("tasks/<uuid:task_id>/", ProjectTaskDetailView.as_view(), name="task-detail"),
]
