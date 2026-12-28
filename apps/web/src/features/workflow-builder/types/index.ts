import type { Edge, Node } from "@xyflow/react";

export type WorkflowNodeKind = "trigger" | "condition" | "action";

export type WorkflowNodeData = {
  label: string;
  kind: WorkflowNodeKind;
  subtype: string;
  description?: string;
  config?: Record<string, unknown>;
};

export type WorkflowFlowNode = Node<WorkflowNodeData>;
export type WorkflowFlowEdge = Edge;

export type WorkflowDefinition = {
  version: number;
  nodes: WorkflowFlowNode[];
  edges: WorkflowFlowEdge[];
};

export type WorkflowDetail = {
  id: string;
  name: string;
  description?: string | null;
  status: "draft" | "active" | "paused" | "archived";
  definition: WorkflowDefinition;
  updatedAt: string;
  createdAt: string;
};

export type ConfigFieldType = "text" | "textarea" | "number" | "select" | "json";

export type ConfigFieldOption = {
  value: string;
  label: string;
};

export type ConfigField = {
  key: string;
  label: string;
  type: ConfigFieldType;
  placeholder?: string;
  help?: string;
  options?: ConfigFieldOption[];
};

export type PaletteItem = {
  kind: WorkflowNodeKind;
  subtype: string;
  label: string;
  description: string;
  configFields?: ConfigField[];
  defaultConfig?: Record<string, unknown>;
};

export type ValidateResult = {
  valid: boolean;
  errors: string[];
};

export type PublishResult = {
  id: string;
  status: string;
  message?: string;
};

export type RunResult = {
  id: string;
  status: string;
  message?: string;
};

const CONDITION_FIELDS: ConfigField[] = [
  {
    key: "expression",
    label: "Expression",
    type: "text",
    placeholder: "{{input.amount}} > 100",
    help: "Python-style expression using {{path}} placeholders against the run context.",
  },
];

const FILTER_FIELDS: ConfigField[] = [
  {
    key: "field",
    label: "Field path",
    type: "text",
    placeholder: "input.country",
    help: "Context path to compare, e.g. input.status or nodes.check.result.total.",
  },
  {
    key: "operator",
    label: "Operator",
    type: "select",
    options: [
      { value: "equals", label: "Equals" },
      { value: "not_equals", label: "Not equals" },
      { value: "contains", label: "Contains" },
      { value: "greater_than", label: "Greater than" },
      { value: "less_than", label: "Less than" },
      { value: "exists", label: "Exists" },
    ],
  },
  {
    key: "value",
    label: "Value",
    type: "text",
    placeholder: "NG",
  },
];

const SEND_EMAIL_FIELDS: ConfigField[] = [
  {
    key: "to",
    label: "To",
    type: "text",
    placeholder: "client@example.com",
    help: "Sending is queued for human approval; nothing is sent until approved.",
  },
  {
    key: "subject",
    label: "Subject",
    type: "text",
    placeholder: "Welcome {{input.name}}",
  },
  {
    key: "body",
    label: "Body",
    type: "textarea",
    placeholder: "Hello {{input.name}},",
  },
  {
    key: "retries",
    label: "Retries",
    type: "number",
    placeholder: "0",
  },
];

const NOTIFY_FIELDS: ConfigField[] = [
  {
    key: "title",
    label: "Title",
    type: "text",
    placeholder: "New high-value lead",
  },
  {
    key: "message",
    label: "Message",
    type: "textarea",
    placeholder: "{{input.name}} just submitted the form.",
  },
  {
    key: "link",
    label: "Link (optional)",
    type: "text",
    placeholder: "/crm",
  },
  {
    key: "user_id",
    label: "Recipient user ID (optional)",
    type: "text",
    help: "Defaults to the workflow actor, then the first organization member.",
  },
];

const CREATE_TASK_FIELDS: ConfigField[] = [
  {
    key: "title",
    label: "Title",
    type: "text",
    placeholder: "Follow up with {{input.name}}",
  },
  {
    key: "description",
    label: "Description",
    type: "textarea",
    placeholder: "Task details",
  },
  {
    key: "priority",
    label: "Priority",
    type: "select",
    options: [
      { value: "low", label: "Low" },
      { value: "medium", label: "Medium" },
      { value: "high", label: "High" },
      { value: "urgent", label: "Urgent" },
    ],
  },
  {
    key: "due_date",
    label: "Due date",
    type: "text",
    placeholder: "YYYY-MM-DD",
  },
  {
    key: "project_id",
    label: "Project ID (optional)",
    type: "text",
    help: "Leave blank to use the first project or the default General project.",
  },
  {
    key: "assignee_id",
    label: "Assignee user ID (optional)",
    type: "text",
  },
];

const CRM_FIELDS: ConfigField[] = [
  {
    key: "action",
    label: "Action",
    type: "select",
    options: [
      { value: "create_contact", label: "Create contact" },
      { value: "update_contact", label: "Update contact by email" },
      { value: "create_company", label: "Create company" },
    ],
  },
  {
    key: "first_name",
    label: "First name",
    type: "text",
    placeholder: "Grace",
  },
  {
    key: "last_name",
    label: "Last name",
    type: "text",
    placeholder: "Hopper",
  },
  {
    key: "email",
    label: "Email",
    type: "text",
    placeholder: "grace@example.com",
  },
  {
    key: "phone",
    label: "Phone",
    type: "text",
  },
  {
    key: "title",
    label: "Job title",
    type: "text",
  },
  {
    key: "company_name",
    label: "Company name (for company action)",
    type: "text",
  },
];

const AI_FIELDS: ConfigField[] = [
  {
    key: "prompt",
    label: "Prompt",
    type: "textarea",
    placeholder: "Summarize {{input.message}} for the support team.",
  },
];

const HTTP_FIELDS: ConfigField[] = [
  {
    key: "url",
    label: "URL",
    type: "text",
    placeholder: "https://api.example.com/webhook",
    help: "Only public http(s) endpoints are allowed; private networks are blocked.",
  },
  {
    key: "method",
    label: "Method",
    type: "select",
    options: [
      { value: "GET", label: "GET" },
      { value: "POST", label: "POST" },
      { value: "PUT", label: "PUT" },
      { value: "PATCH", label: "PATCH" },
      { value: "DELETE", label: "DELETE" },
    ],
  },
  {
    key: "headers",
    label: "Headers (JSON object)",
    type: "json",
    placeholder: '{"Authorization": "Bearer ..."}',
  },
  {
    key: "body",
    label: "Body (JSON)",
    type: "json",
    placeholder: '{"event": "workflow"}',
  },
  {
    key: "retries",
    label: "Retries",
    type: "number",
    placeholder: "2",
  },
  {
    key: "on_error",
    label: "On error",
    type: "select",
    options: [
      { value: "fail", label: "Fail the run" },
      { value: "continue", label: "Continue to next node" },
    ],
  },
];

export const NODE_CONFIG_FIELDS: Record<string, ConfigField[]> = {
  if: CONDITION_FIELDS,
  if_else: CONDITION_FIELDS,
  filter: FILTER_FIELDS,
  send_email: SEND_EMAIL_FIELDS,
  email: SEND_EMAIL_FIELDS,
  notify: NOTIFY_FIELDS,
  create_task: CREATE_TASK_FIELDS,
  crm: CRM_FIELDS,
  ai: AI_FIELDS,
  ai_generate: AI_FIELDS,
  http_request: HTTP_FIELDS,
  http: HTTP_FIELDS,
};

export const NODE_DEFAULT_CONFIG: Record<string, Record<string, unknown>> = {
  if_else: { expression: "" },
  filter: { field: "input.", operator: "equals", value: "" },
  send_email: { to: "", subject: "", body: "" },
  notify: { title: "", message: "" },
  create_task: { title: "", priority: "medium" },
  crm: { action: "create_contact" },
  ai_generate: { prompt: "" },
  http_request: { url: "", method: "GET" },
};

export const NODE_PALETTE: PaletteItem[] = [
  {
    kind: "trigger",
    subtype: "manual",
    label: "Manual trigger",
    description: "Start when a user or the API runs the workflow",
  },
  {
    kind: "trigger",
    subtype: "schedule",
    label: "Schedule",
    description: "Run on a cron or interval",
  },
  {
    kind: "trigger",
    subtype: "webhook",
    label: "Webhook",
    description: "Start from an HTTP webhook",
  },
  {
    kind: "condition",
    subtype: "if_else",
    label: "If / else",
    description: "Branch true/false based on an expression",
    configFields: CONDITION_FIELDS,
    defaultConfig: { expression: "" },
  },
  {
    kind: "condition",
    subtype: "filter",
    label: "Filter",
    description: "Continue only when a field matches criteria",
    configFields: FILTER_FIELDS,
    defaultConfig: { field: "input.", operator: "equals", value: "" },
  },
  {
    kind: "action",
    subtype: "ai_generate",
    label: "AI generate",
    description: "Generate text with the AI engine",
    configFields: AI_FIELDS,
    defaultConfig: { prompt: "" },
  },
  {
    kind: "action",
    subtype: "notify",
    label: "Notify",
    description: "Create a real in-app notification",
    configFields: NOTIFY_FIELDS,
    defaultConfig: { title: "", message: "" },
  },
  {
    kind: "action",
    subtype: "create_task",
    label: "Create task",
    description: "Create a task in Projects",
    configFields: CREATE_TASK_FIELDS,
    defaultConfig: { title: "", priority: "medium" },
  },
  {
    kind: "action",
    subtype: "crm",
    label: "CRM record",
    description: "Create or update a CRM contact or company",
    configFields: CRM_FIELDS,
    defaultConfig: { action: "create_contact" },
  },
  {
    kind: "action",
    subtype: "send_email",
    label: "Send email (approval)",
    description: "Queue a real email that sends only after human approval",
    configFields: SEND_EMAIL_FIELDS,
    defaultConfig: { to: "", subject: "", body: "" },
  },
  {
    kind: "action",
    subtype: "http_request",
    label: "HTTP request",
    description: "Call a public external API with retries",
    configFields: HTTP_FIELDS,
    defaultConfig: { url: "", method: "GET" },
  },
];

export function emptyDefinition(): WorkflowDefinition {
  return {
    version: 1,
    nodes: [
      {
        id: "trigger-1",
        type: "workflow",
        position: { x: 120, y: 160 },
        data: {
          label: "Manual trigger",
          kind: "trigger",
          subtype: "manual",
          description: "Start when a user runs the workflow",
          config: {},
        },
      },
    ],
    edges: [],
  };
}
