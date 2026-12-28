"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  Controls,
  MiniMap,
  addEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type NodeTypes,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { ArrowLeft, CheckCircle2, GitBranch, Play, Rocket, Save } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { WorkflowNode } from "@/features/workflow-builder/components/workflow-node";
import { NodePalette } from "@/features/workflow-builder/components/node-palette";
import { NodeInspector } from "@/features/workflow-builder/components/node-inspector";
import {
  usePublishWorkflow,
  useRunWorkflow,
  useSaveDefinition,
  useValidateWorkflow,
  useWorkflowDetail,
} from "@/features/workflow-builder/hooks/use-workflow-builder";
import {
  NODE_DEFAULT_CONFIG,
  type PaletteItem,
  type WorkflowDefinition,
  type WorkflowFlowEdge,
  type WorkflowFlowNode,
  type WorkflowNodeData,
} from "@/features/workflow-builder/types";
import { ROUTES } from "@/lib/constants";

const nodeTypes: NodeTypes = {
  workflow: WorkflowNode,
};

type WorkflowBuilderProps = {
  workflowId: string;
};

export function WorkflowBuilder({ workflowId }: WorkflowBuilderProps) {
  const { data, isLoading, isError, refetch } = useWorkflowDetail(workflowId);
  const saveDefinition = useSaveDefinition(workflowId);
  const validate = useValidateWorkflow(workflowId);
  const publish = usePublishWorkflow(workflowId);
  const run = useRunWorkflow(workflowId);

  const [nodes, setNodes, onNodesChange] = useNodesState<WorkflowFlowNode>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<WorkflowFlowEdge>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  useEffect(() => {
    if (data?.definition) {
      setNodes(
        (data.definition.nodes ?? []).map((node) => ({
          ...node,
          type: node.type ?? "workflow",
          data: {
            ...node.data,
            config:
              node.data.config && typeof node.data.config === "object" ? node.data.config : {},
          },
        })),
      );
      setEdges(data.definition.edges ?? []);
      setSelectedNodeId(null);
    }
  }, [data, setNodes, setEdges]);

  const onConnect = useCallback(
    (connection: Connection) => {
      const sourceNode = nodes.find((node) => node.id === connection.source);
      const branchLabel =
        connection.sourceHandle === "true"
          ? "True"
          : connection.sourceHandle === "false"
            ? "False"
            : undefined;
      const isCondition =
        sourceNode?.data.kind === "condition" ||
        ["if", "if_else", "filter", "condition"].includes(sourceNode?.data.subtype ?? "");
      setEdges((eds) =>
        addEdge(
          {
            ...connection,
            animated: true,
            label: isCondition ? branchLabel : undefined,
          },
          eds,
        ),
      );
    },
    [nodes, setEdges],
  );

  const currentDefinition = useMemo<WorkflowDefinition>(
    () => ({
      version: data?.definition.version ?? 1,
      nodes,
      edges,
    }),
    [data?.definition.version, nodes, edges],
  );

  const handleAdd = useCallback(
    (item: PaletteItem) => {
      const id = `${item.kind}-${Date.now()}`;
      const defaultConfig = {
        ...(NODE_DEFAULT_CONFIG[item.subtype] ?? {}),
        ...(item.defaultConfig ?? {}),
      };
      const node: WorkflowFlowNode = {
        id,
        type: "workflow",
        position: {
          x: 120 + (nodes.length % 4) * 220,
          y: 80 + Math.floor(nodes.length / 4) * 140,
        },
        data: {
          label: item.label,
          kind: item.kind,
          subtype: item.subtype,
          description: item.description,
          config: defaultConfig,
        },
      };
      setNodes((prev) => [...prev, node]);
      setSelectedNodeId(id);
    },
    [nodes.length, setNodes],
  );

  const selectedNode = useMemo(
    () => nodes.find((node) => node.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );

  const updateSelectedNode = useCallback(
    (patch: Partial<WorkflowNodeData>) => {
      if (!selectedNodeId) return;
      setNodes((prev) =>
        prev.map((node) =>
          node.id === selectedNodeId ? { ...node, data: { ...node.data, ...patch } } : node,
        ),
      );
    },
    [selectedNodeId, setNodes],
  );

  const deleteSelectedNode = useCallback(() => {
    if (!selectedNodeId) return;
    setNodes((prev) => prev.filter((node) => node.id !== selectedNodeId));
    setEdges((prev) =>
      prev.filter((edge) => edge.source !== selectedNodeId && edge.target !== selectedNodeId),
    );
    setSelectedNodeId(null);
  }, [selectedNodeId, setNodes, setEdges]);

  if (isLoading) {
    return (
      <div className="space-y-4" aria-busy="true">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-[560px] w-full rounded-xl" />
      </div>
    );
  }

  if (isError || !data) {
    return (
      <EmptyState
        icon={GitBranch}
        title="Workflow not found"
        description="This workflow may have been deleted or you don’t have access."
        actionLabel="Retry"
        onAction={() => void refetch()}
      />
    );
  }

  return (
    <ReactFlowProvider>
      <div className="-mx-4 -mb-6 flex h-[calc(100vh-7rem)] flex-col md:-mx-6">
        <div className="border-border flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3 md:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <Button variant="ghost" size="icon" asChild>
              <Link href={ROUTES.workflows} aria-label="Back to workflows">
                <ArrowLeft className="h-4 w-4" />
              </Link>
            </Button>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="font-display truncate text-lg font-semibold">{data.name}</h1>
                <Badge variant="secondary">{data.status}</Badge>
              </div>
              {data.description ? (
                <p className="text-muted-foreground truncate text-xs">{data.description}</p>
              ) : null}
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={saveDefinition.isPending}
              onClick={() => saveDefinition.mutate(currentDefinition)}
            >
              <Save className="h-4 w-4" aria-hidden />
              Save
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={validate.isPending}
              onClick={() => validate.mutate(currentDefinition)}
            >
              <CheckCircle2 className="h-4 w-4" aria-hidden />
              Validate
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={publish.isPending}
              onClick={() => publish.mutate()}
            >
              <Rocket className="h-4 w-4" aria-hidden />
              Publish
            </Button>
            <Button size="sm" disabled={run.isPending} onClick={() => run.mutate()}>
              <Play className="h-4 w-4" aria-hidden />
              Run
            </Button>
          </div>
        </div>

        <div className="flex min-h-0 flex-1">
          <NodePalette onAdd={handleAdd} />
          <div className="bg-muted/20 min-w-0 flex-1">
            <ReactFlow
              nodes={nodes}
              edges={edges}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onNodeClick={(_event, node) => setSelectedNodeId(node.id)}
              onPaneClick={() => setSelectedNodeId(null)}
              nodeTypes={nodeTypes}
              fitView
              proOptions={{ hideAttribution: true }}
            >
              <Background gap={18} size={1} />
              <Controls />
              <MiniMap pannable zoomable />
            </ReactFlow>
          </div>
          {selectedNode ? (
            <NodeInspector
              key={selectedNode.id}
              nodeId={selectedNode.id}
              data={selectedNode.data}
              onChange={updateSelectedNode}
              onDelete={deleteSelectedNode}
            />
          ) : null}
        </div>
      </div>
    </ReactFlowProvider>
  );
}
