"""Workflow application services."""

from __future__ import annotations

from uuid import UUID

from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.workflows.application.dto import CreateWorkflowDTO, UpdateWorkflowDTO, WorkflowDTO
from apps.workflows.domain.entities import WorkflowEntity, WorkflowStatus
from apps.workflows.domain.exceptions import InvalidWorkflowDefinitionError, WorkflowNotFoundError
from apps.workflows.domain.repositories import AbstractWorkflowRepository


class WorkflowService:
    def __init__(
        self,
        workflow_repository: AbstractWorkflowRepository,
        membership_repository: AbstractMembershipRepository,
    ) -> None:
        self._workflows = workflow_repository
        self._memberships = membership_repository

    def create(self, actor_id: UUID, data: CreateWorkflowDTO) -> WorkflowDTO:
        self._require_member(actor_id, data.organization_id)
        if not isinstance(data.definition, dict):
            raise InvalidWorkflowDefinitionError()
        status = data.status if data.status in {s.value for s in WorkflowStatus} else "draft"
        workflow = self._workflows.create(
            organization_id=data.organization_id,
            name=data.name,
            description=data.description,
            definition=data.definition,
            status=status,
            created_by_id=actor_id,
        )
        return self._to_dto(workflow)

    def list_templates(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        from apps.workflows.domain.templates import list_templates

        self._require_member(actor_id, organization_id)
        return list_templates()

    def apply_template(
        self,
        actor_id: UUID,
        organization_id: UUID,
        template_id: str,
        name_override: str | None = None,
    ) -> WorkflowDTO:
        """Create a draft workflow from a catalog template (never activates it)."""
        from apps.workflows.domain.templates import get_template

        self._require_member(actor_id, organization_id)
        template = get_template(template_id)
        if template is None:
            raise WorkflowNotFoundError()
        workflow = self._workflows.create(
            organization_id=organization_id,
            name=(name_override or "").strip() or template["name"],
            description=template["description"],
            definition=template["definition"],
            status="draft",
            created_by_id=actor_id,
        )
        return self._to_dto(workflow)

    def list_for_organization(self, actor_id: UUID, organization_id: UUID) -> list[WorkflowDTO]:
        self._require_member(actor_id, organization_id)
        return [self._to_dto(w) for w in self._workflows.list_for_organization(organization_id)]

    def get(self, actor_id: UUID, workflow_id: UUID) -> WorkflowDTO:
        workflow = self._get_or_404(workflow_id)
        self._require_member(actor_id, workflow.organization_id)
        return self._to_dto(workflow)

    def update(self, actor_id: UUID, workflow_id: UUID, data: UpdateWorkflowDTO) -> WorkflowDTO:
        workflow = self._get_or_404(workflow_id)
        self._require_member(actor_id, workflow.organization_id)
        if data.name is not None:
            workflow.name = data.name
        if data.description is not None:
            workflow.description = data.description
        if data.definition is not None:
            if not isinstance(data.definition, dict):
                raise InvalidWorkflowDefinitionError()
            workflow.definition = data.definition
        if data.status is not None:
            if data.status not in {s.value for s in WorkflowStatus}:
                raise InvalidWorkflowDefinitionError(f"Invalid status: {data.status}")
            workflow.status = data.status
        return self._to_dto(self._workflows.update(workflow))

    def delete(self, actor_id: UUID, workflow_id: UUID) -> None:
        workflow = self._get_or_404(workflow_id)
        self._require_member(actor_id, workflow.organization_id)
        self._workflows.delete(workflow_id)

    def validate_definition(
        self, actor_id: UUID, workflow_id: UUID, definition: dict | None = None
    ) -> dict:
        workflow = self._get_or_404(workflow_id)
        self._require_member(actor_id, workflow.organization_id)
        payload = definition if isinstance(definition, dict) else workflow.definition
        errors: list[str] = []
        nodes = payload.get("nodes") if isinstance(payload.get("nodes"), list) else []
        if not nodes:
            errors.append("Add at least one node")
        has_trigger = False
        for node in nodes:
            data = (
                node.get("data")
                if isinstance(node, dict) and isinstance(node.get("data"), dict)
                else {}
            )
            kind = str(data.get("kind") or "").lower()
            subtype = str(data.get("subtype") or "").lower()
            if kind == "trigger" or subtype in {"manual", "webhook", "schedule", "record_created"}:
                has_trigger = True
                break
        if nodes and not has_trigger:
            errors.append("A trigger node is required")
        return {"valid": len(errors) == 0, "errors": errors}

    def publish(self, actor_id: UUID, workflow_id: UUID) -> WorkflowDTO:
        workflow = self._get_or_404(workflow_id)
        self._require_member(actor_id, workflow.organization_id)
        validation = self.validate_definition(actor_id, workflow_id, workflow.definition)
        if not validation["valid"]:
            raise InvalidWorkflowDefinitionError("; ".join(validation["errors"]))
        workflow.status = WorkflowStatus.ACTIVE.value
        return self._to_dto(self._workflows.update(workflow))

    def run(self, actor_id: UUID, workflow_id: UUID, input_payload: dict | None = None) -> dict:
        """Publish-if-needed semantics: active workflows can be triggered via automations."""
        from apps.automations.application.dto import TriggerAutomationDTO
        from apps.automations.infrastructure.dependencies import get_automation_service

        workflow = self._get_or_404(workflow_id)
        self._require_member(actor_id, workflow.organization_id)
        if workflow.status != WorkflowStatus.ACTIVE.value:
            # Auto-activate when user hits Run from the studio.
            validation = self.validate_definition(actor_id, workflow_id, workflow.definition)
            if not validation["valid"]:
                raise InvalidWorkflowDefinitionError("; ".join(validation["errors"]))
            workflow.status = WorkflowStatus.ACTIVE.value
            workflow = self._workflows.update(workflow)

        run = get_automation_service().trigger(
            actor_id,
            TriggerAutomationDTO(
                workflow_id=workflow.id,
                input_payload=input_payload or {"source": "workflow_studio"},
            ),
        )
        return {
            "id": str(run.id),
            "status": run.status,
            "message": "Workflow run started",
            "workflow_id": str(workflow.id),
            "output_payload": run.output_payload,
        }

    def _get_or_404(self, workflow_id: UUID) -> WorkflowEntity:
        workflow = self._workflows.get_by_id(workflow_id)
        if workflow is None:
            raise WorkflowNotFoundError()
        return workflow

    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        if self._memberships.get(user_id, organization_id) is None:
            raise NotOrganizationMemberError()

    @staticmethod
    def _to_dto(workflow: WorkflowEntity) -> WorkflowDTO:
        return WorkflowDTO(
            id=workflow.id,
            organization_id=workflow.organization_id,
            name=workflow.name,
            description=workflow.description,
            definition=workflow.definition,
            status=workflow.status,
            created_by_id=workflow.created_by_id,
            created_at=workflow.created_at,
            updated_at=workflow.updated_at,
        )
