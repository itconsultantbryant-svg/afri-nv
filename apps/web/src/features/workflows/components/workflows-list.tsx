"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { GitBranch, LayoutTemplate, Loader2, Plus } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import {
  useApplyWorkflowTemplate,
  useCreateWorkflowDraft,
  useWorkflowTemplates,
  useWorkflows,
} from "@/features/workflows/hooks/use-workflows";
import { ROUTES } from "@/lib/constants";
import { formatRelative } from "@/lib/utils/format";

const statusVariant: Record<string, "default" | "secondary" | "success" | "warning" | "outline"> = {
  active: "success",
  draft: "secondary",
  paused: "warning",
  archived: "outline",
};

export function WorkflowsList() {
  const router = useRouter();
  const { data, isLoading, isError, refetch, isFetching } = useWorkflows();
  const templates = useWorkflowTemplates();
  const applyTemplate = useApplyWorkflowTemplate();
  const createDraft = useCreateWorkflowDraft();

  return (
    <div>
      <PageHeader
        title="Workflows"
        description="Design and run multi-step AI workflows across your operations."
        actions={
          <Button
            disabled={createDraft.isPending}
            onClick={() =>
              createDraft.mutate(undefined, {
                onSuccess: (workflow) => router.push(ROUTES.workflowBuilder(workflow.id)),
              })
            }
          >
            {createDraft.isPending ? (
              <Loader2 className="mr-1.5 h-4 w-4 animate-spin" aria-hidden />
            ) : (
              <Plus className="mr-1.5 h-4 w-4" aria-hidden />
            )}
            New workflow
          </Button>
        }
      />

      {!isLoading && (templates.data?.length ?? 0) > 0 ? (
        <section className="mb-8">
          <div className="mb-3 flex items-center gap-2">
            <LayoutTemplate className="text-primary h-5 w-5" aria-hidden />
            <h2 className="font-display text-lg font-semibold">Start from a template</h2>
          </div>
          <p className="text-muted-foreground mb-4 text-sm">
            Applying a template creates an editable draft in this workspace. Review the steps, set
            recipients and thresholds, test it, then publish.
          </p>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {(templates.data ?? []).map((template) => (
              <div
                key={template.id}
                className="border-border bg-card flex flex-col gap-2 rounded-xl border p-4"
              >
                <div className="flex items-center gap-2">
                  <h3 className="font-medium">{template.name}</h3>
                  <Badge variant="outline" className="ml-auto">
                    {template.category}
                  </Badge>
                </div>
                <p className="text-muted-foreground flex-1 text-sm">{template.description}</p>
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground text-xs">{template.step_count} steps</span>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={applyTemplate.isPending}
                    onClick={() =>
                      applyTemplate.mutate(template.id, {
                        onSuccess: (workflow) => router.push(ROUTES.workflowBuilder(workflow.id)),
                      })
                    }
                  >
                    Use template
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {isLoading ? (
        <div className="space-y-3" aria-busy="true" aria-label="Loading workflows">
          {Array.from({ length: 4 }).map((_, index) => (
            <div
              key={index}
              className="border-border flex items-center justify-between rounded-xl border p-4"
            >
              <div className="space-y-2">
                <Skeleton className="h-5 w-48" />
                <Skeleton className="h-4 w-72" />
              </div>
              <Skeleton className="h-6 w-16" />
            </div>
          ))}
        </div>
      ) : null}

      {isError ? (
        <EmptyState
          icon={GitBranch}
          title="Couldn’t load workflows"
          description="Check your connection and try again."
          actionLabel="Retry"
          onAction={() => void refetch()}
        />
      ) : null}

      {!isLoading && !isError && data?.results.length === 0 ? (
        <EmptyState
          icon={GitBranch}
          title="No workflows yet"
          description="Create your first workflow to orchestrate agents, approvals, and business processes."
          actionLabel="Create workflow"
          onAction={() =>
            createDraft.mutate(undefined, {
              onSuccess: (workflow) => router.push(ROUTES.workflowBuilder(workflow.id)),
            })
          }
        />
      ) : null}

      {!isLoading && !isError && data && data.results.length > 0 ? (
        <ul className="space-y-3" aria-busy={isFetching}>
          {data.results.map((workflow) => (
            <li
              key={workflow.id}
              className="border-border bg-card hover:bg-accent/30 flex flex-col gap-3 rounded-xl border p-4 transition-colors sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-foreground truncate font-medium">{workflow.name}</h2>
                  <Badge variant={statusVariant[workflow.status] ?? "outline"}>
                    {workflow.status}
                  </Badge>
                </div>
                {workflow.description ? (
                  <p className="text-muted-foreground truncate text-sm">{workflow.description}</p>
                ) : null}
                <p className="text-muted-foreground text-xs">
                  Updated {formatRelative(workflow.updatedAt)}
                </p>
              </div>
              <Link href={ROUTES.workflowBuilder(workflow.id)}>
                <Button variant="outline" size="sm">
                  Open in builder
                </Button>
              </Link>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
