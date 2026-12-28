"use client";

import { useState } from "react";
import { Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import {
  NODE_CONFIG_FIELDS,
  type ConfigField,
  type WorkflowNodeData,
  type WorkflowNodeKind,
} from "@/features/workflow-builder/types";

type NodeInspectorProps = {
  nodeId: string;
  data: WorkflowNodeData;
  onChange: (patch: Partial<WorkflowNodeData>) => void;
  onDelete: () => void;
};

function configText(value: unknown): string {
  if (value === null || value === undefined) return "";
  return String(value);
}

function JsonConfigField({
  field,
  value,
  onChange,
}: {
  field: ConfigField;
  value: unknown;
  onChange: (value: unknown) => void;
}) {
  const [text, setText] = useState(() =>
    value && typeof value === "object" ? JSON.stringify(value, null, 2) : "",
  );
  const [error, setError] = useState<string | null>(null);

  function commit(raw: string) {
    if (!raw.trim()) {
      setError(null);
      onChange(undefined);
      return;
    }
    try {
      const parsed: unknown = JSON.parse(raw);
      if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
        setError("Enter a JSON object.");
        return;
      }
      setError(null);
      onChange(parsed);
    } catch {
      setError("Invalid JSON — this field will not be saved until fixed.");
    }
  }

  return (
    <div className="space-y-1.5">
      <Label htmlFor={`config-${field.key}`}>{field.label}</Label>
      <Textarea
        id={`config-${field.key}`}
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          commit(event.target.value);
        }}
        placeholder={field.placeholder}
        className="font-mono text-xs"
      />
      {error ? <p className="text-xs text-red-600">{error}</p> : null}
      {field.help ? <p className="text-muted-foreground text-[11px]">{field.help}</p> : null}
    </div>
  );
}

function ConfigFieldInput({
  field,
  value,
  onChange,
}: {
  field: ConfigField;
  value: unknown;
  onChange: (value: unknown) => void;
}) {
  if (field.type === "json") {
    return <JsonConfigField field={field} value={value} onChange={onChange} />;
  }
  if (field.type === "select") {
    return (
      <div className="space-y-1.5">
        <Label htmlFor={`config-${field.key}`}>{field.label}</Label>
        <Select
          id={`config-${field.key}`}
          value={configText(value)}
          onChange={(event) => onChange(event.target.value)}
        >
          {(field.options ?? []).map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </Select>
        {field.help ? <p className="text-muted-foreground text-[11px]">{field.help}</p> : null}
      </div>
    );
  }
  if (field.type === "textarea") {
    return (
      <div className="space-y-1.5">
        <Label htmlFor={`config-${field.key}`}>{field.label}</Label>
        <Textarea
          id={`config-${field.key}`}
          value={configText(value)}
          onChange={(event) => onChange(event.target.value)}
          placeholder={field.placeholder}
          className="min-h-[72px]"
        />
        {field.help ? <p className="text-muted-foreground text-[11px]">{field.help}</p> : null}
      </div>
    );
  }
  if (field.type === "number") {
    return (
      <div className="space-y-1.5">
        <Label htmlFor={`config-${field.key}`}>{field.label}</Label>
        <Input
          id={`config-${field.key}`}
          type="number"
          min="0"
          value={configText(value)}
          onChange={(event) =>
            onChange(event.target.value === "" ? undefined : Number(event.target.value))
          }
          placeholder={field.placeholder}
        />
        {field.help ? <p className="text-muted-foreground text-[11px]">{field.help}</p> : null}
      </div>
    );
  }
  return (
    <div className="space-y-1.5">
      <Label htmlFor={`config-${field.key}`}>{field.label}</Label>
      <Input
        id={`config-${field.key}`}
        value={configText(value)}
        onChange={(event) => onChange(event.target.value)}
        placeholder={field.placeholder}
      />
      {field.help ? <p className="text-muted-foreground text-[11px]">{field.help}</p> : null}
    </div>
  );
}

const KIND_LABELS: Record<WorkflowNodeKind, string> = {
  trigger: "Trigger",
  condition: "Condition",
  action: "Action",
};

export function NodeInspector({ nodeId, data, onChange, onDelete }: NodeInspectorProps) {
  const fields = NODE_CONFIG_FIELDS[data.subtype] ?? [];
  const config = data.config ?? {};

  function setConfig(key: string, value: unknown) {
    const next = { ...config };
    if (value === undefined) delete next[key];
    else next[key] = value;
    onChange({ config: next });
  }

  return (
    <aside className="border-border bg-card flex w-80 shrink-0 flex-col gap-4 overflow-y-auto border-l p-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold">Node settings</h2>
          <p className="text-muted-foreground text-[11px]">
            {KIND_LABELS[data.kind]} · {data.subtype} · {nodeId}
          </p>
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label="Delete selected node"
          onClick={onDelete}
        >
          <Trash2 className="text-muted-foreground h-4 w-4" />
        </Button>
      </div>

      <div className="space-y-1.5">
        <Label htmlFor="node-label">Label</Label>
        <Input
          id="node-label"
          value={data.label}
          onChange={(event) => onChange({ label: event.target.value })}
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="node-description">Description</Label>
        <Textarea
          id="node-description"
          value={data.description ?? ""}
          onChange={(event) => onChange({ description: event.target.value })}
          className="min-h-[56px]"
        />
      </div>

      {data.kind === "trigger" ? (
        <p className="text-muted-foreground rounded-lg border border-dashed p-3 text-xs">
          Trigger nodes start graph execution. No extra configuration is required for manual runs;
          schedule and webhook triggers use the payload passed at run time.
        </p>
      ) : null}

      {data.kind === "condition" && ["if", "if_else", "filter"].includes(data.subtype) ? (
        <p className="text-muted-foreground rounded-lg border border-dashed p-2.5 text-[11px]">
          Connect the <span className="font-medium text-emerald-600">True</span> and{" "}
          <span className="font-medium text-red-600">False</span> output handles to branch the
          workflow.
        </p>
      ) : null}

      {fields.length > 0 ? (
        <div className="space-y-3">
          <h3 className="text-muted-foreground text-xs font-semibold uppercase tracking-wide">
            Configuration
          </h3>
          {fields.map((field) => (
            <ConfigFieldInput
              key={field.key}
              field={field}
              value={config[field.key]}
              onChange={(value) => setConfig(field.key, value)}
            />
          ))}
        </div>
      ) : null}

      {fields.length === 0 && data.kind !== "trigger" ? (
        <p className="text-muted-foreground text-xs">This node has no configurable fields.</p>
      ) : null}
    </aside>
  );
}
