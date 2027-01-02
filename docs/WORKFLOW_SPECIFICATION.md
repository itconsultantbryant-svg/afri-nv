# Novixa Workflow Specification

## Scope
Workflows automate org-scoped business actions (notifications, tasks, finance/ops steps) with run history and approval controls for sensitive actions.

## Components
- **Workflow definition**: stored workflow config (trigger/steps/metadata) per organization.
- **Workflow run**: execution record with status/log/output.
- **Templates**: executable workflow templates exposed via catalog/apply endpoints (apply creates draft workflow; no silent external side effects).
- **Executor**: `apps/workflows` service executes supported step types.

## Execution Rules
- Runs are org-scoped and permission-checked.
- Step execution is recorded; failures surface as run errors/status.
- External/sensitive side effects are approval-gated.

## Email Action Guardrail
- `send_email` workflow actions are approval-gated via finance `ApprovalRequest` with `entity_type="workflow_email"`.
- Workflow does not send the email until approved by an authorized approver.

## APIs
- `/workflows/` CRUD/listing for workflow definitions.
- `/workflows/templates/` catalog.
- `/workflows/apply-template/` (or equivalent apply endpoint) creates a draft workflow from template.
- Run/execute endpoints record workflow runs.

## Design Constraints
- No fake deliveries.
- Keep templates executable against real module services.
- Preserve backward compatibility for existing workflow endpoints.
