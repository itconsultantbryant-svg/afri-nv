"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { cn } from "@/lib/utils/cn";
import type { WorkflowNodeData } from "@/features/workflow-builder/types";

const kindStyles: Record<WorkflowNodeData["kind"], string> = {
  trigger: "border-teal-500/50 bg-teal-500/10",
  condition: "border-amber-500/50 bg-amber-500/10",
  action: "border-slate-400/60 bg-slate-500/10",
};

function WorkflowNodeComponent({ data, selected }: NodeProps) {
  const nodeData = data as WorkflowNodeData;
  const isCondition =
    nodeData.kind === "condition" ||
    ["if", "if_else", "filter", "condition"].includes(nodeData.subtype);
  const needsApproval = nodeData.subtype === "send_email" || nodeData.subtype === "email";

  return (
    <div
      className={cn(
        "relative min-w-[190px] rounded-lg border px-3 py-2 shadow-sm",
        kindStyles[nodeData.kind],
        selected && "ring-primary ring-2",
      )}
    >
      <Handle type="target" position={Position.Left} className="!bg-primary" />
      <div className="flex items-center justify-between gap-2">
        <p className="text-muted-foreground text-[10px] uppercase tracking-wide">{nodeData.kind}</p>
        <span className="text-muted-foreground text-[10px]">{nodeData.subtype}</span>
      </div>
      <p className="text-foreground text-sm font-medium">{nodeData.label}</p>
      {nodeData.description ? (
        <p className="text-muted-foreground mt-0.5 line-clamp-2 text-xs">{nodeData.description}</p>
      ) : null}
      {needsApproval ? (
        <p className="mt-1 inline-flex rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] font-medium text-amber-800 dark:text-amber-200">
          Human approval required
        </p>
      ) : null}

      {isCondition ? (
        <>
          <span className="absolute right-4 top-[34%] -translate-y-1/2 text-[10px] font-medium text-emerald-600">
            True
          </span>
          <span className="absolute right-4 top-[72%] -translate-y-1/2 text-[10px] font-medium text-red-600">
            False
          </span>
          <Handle
            id="true"
            type="source"
            position={Position.Right}
            style={{ top: "38%" }}
            className="!h-2.5 !w-2.5 !border-0 !bg-emerald-600"
          />
          <Handle
            id="false"
            type="source"
            position={Position.Right}
            style={{ top: "76%" }}
            className="!h-2.5 !w-2.5 !border-0 !bg-red-600"
          />
        </>
      ) : (
        <Handle type="source" position={Position.Right} className="!bg-primary" />
      )}
    </div>
  );
}

export const WorkflowNode = memo(WorkflowNodeComponent);
