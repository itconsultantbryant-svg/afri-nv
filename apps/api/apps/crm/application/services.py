"""CRM application services."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Q
from django.utils import timezone

from apps.core.domain.exceptions import ValidationError
from apps.crm.application.dto import (
    ActivityDTO,
    CompanyDTO,
    ContactDTO,
    FeedbackDTO,
    LeadDTO,
    NoteDTO,
    OpportunityDTO,
    PipelineDTO,
)
from apps.crm.domain.entities import OpportunityStage
from apps.crm.domain.exceptions import (
    ActivityNotFoundError,
    CompanyNotFoundError,
    ContactNotFoundError,
    FeedbackNotFoundError,
    LeadAlreadyConvertedError,
    LeadNotFoundError,
    NoteNotFoundError,
    OpportunityNotFoundError,
)
from apps.crm.infrastructure.models import (
    ClientFeedback,
    Company,
    Contact,
    CrmActivity,
    CrmNote,
    Lead,
    Opportunity,
)
from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from infrastructure.ai.llm import complete
from infrastructure.ai.organization_context import with_organization_context


class CrmService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    # ── Companies ──────────────────────────────────────────────

    def list_companies(self, actor_id: UUID, organization_id: UUID) -> list[CompanyDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._company_dto(c) for c in Company.objects.filter(organization_id=organization_id)
        ]

    def create_company(self, actor_id: UUID, organization_id: UUID, data: dict) -> CompanyDTO:
        self._require_member(actor_id, organization_id)
        company = Company.objects.create(
            organization_id=organization_id, **self._company_fields(data)
        )
        return self._company_dto(company)

    def get_company(self, actor_id: UUID, company_id: UUID) -> CompanyDTO:
        company = self._get_company(company_id)
        self._require_member(actor_id, company.organization_id)
        return self._company_dto(company)

    def update_company(self, actor_id: UUID, company_id: UUID, data: dict) -> CompanyDTO:
        company = self._get_company(company_id)
        self._require_member(actor_id, company.organization_id)
        for key, value in self._company_fields(data, partial=True).items():
            setattr(company, key, value)
        company.save()
        return self._company_dto(company)

    def delete_company(self, actor_id: UUID, company_id: UUID) -> None:
        company = self._get_company(company_id)
        self._require_member(actor_id, company.organization_id)
        company.delete()

    # ── Contacts ───────────────────────────────────────────────

    def list_contacts(self, actor_id: UUID, organization_id: UUID) -> list[ContactDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._contact_dto(c) for c in Contact.objects.filter(organization_id=organization_id)
        ]

    def create_contact(self, actor_id: UUID, organization_id: UUID, data: dict) -> ContactDTO:
        self._require_member(actor_id, organization_id)
        contact = Contact.objects.create(
            organization_id=organization_id, **self._contact_fields(data)
        )
        return self._contact_dto(contact)

    def get_contact(self, actor_id: UUID, contact_id: UUID) -> ContactDTO:
        contact = self._get_contact(contact_id)
        self._require_member(actor_id, contact.organization_id)
        return self._contact_dto(contact)

    def update_contact(self, actor_id: UUID, contact_id: UUID, data: dict) -> ContactDTO:
        contact = self._get_contact(contact_id)
        self._require_member(actor_id, contact.organization_id)
        for key, value in self._contact_fields(data, partial=True).items():
            setattr(contact, key, value)
        contact.save()
        return self._contact_dto(contact)

    def delete_contact(self, actor_id: UUID, contact_id: UUID) -> None:
        contact = self._get_contact(contact_id)
        self._require_member(actor_id, contact.organization_id)
        contact.delete()

    # ── Leads ──────────────────────────────────────────────────

    def list_leads(self, actor_id: UUID, organization_id: UUID) -> list[LeadDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._lead_dto(lead) for lead in Lead.objects.filter(organization_id=organization_id)
        ]

    def create_lead(self, actor_id: UUID, organization_id: UUID, data: dict) -> LeadDTO:
        self._require_member(actor_id, organization_id)
        lead = Lead.objects.create(organization_id=organization_id, **self._lead_fields(data))
        return self._lead_dto(lead)

    def get_lead(self, actor_id: UUID, lead_id: UUID) -> LeadDTO:
        lead = self._get_lead(lead_id)
        self._require_member(actor_id, lead.organization_id)
        return self._lead_dto(lead)

    def update_lead(self, actor_id: UUID, lead_id: UUID, data: dict) -> LeadDTO:
        lead = self._get_lead(lead_id)
        self._require_member(actor_id, lead.organization_id)
        for key, value in self._lead_fields(data, partial=True).items():
            setattr(lead, key, value)
        lead.save()
        return self._lead_dto(lead)

    def delete_lead(self, actor_id: UUID, lead_id: UUID) -> None:
        lead = self._get_lead(lead_id)
        self._require_member(actor_id, lead.organization_id)
        lead.delete()

    def convert_lead(self, actor_id: UUID, lead_id: UUID) -> OpportunityDTO:
        lead = self._get_lead(lead_id)
        self._require_member(actor_id, lead.organization_id)
        if lead.status == Lead.Status.CONVERTED:
            raise LeadAlreadyConvertedError()

        company = lead.company
        if company is None:
            company = Company.objects.create(
                organization_id=lead.organization_id,
                name=lead.title or "Converted Company",
            )
            lead.company = company

        opportunity = Opportunity.objects.create(
            organization_id=lead.organization_id,
            company=company,
            contact=lead.contact,
            name=f"Opportunity: {lead.title}",
            amount=Decimal("0"),
            stage=Opportunity.Stage.QUALIFICATION,
            probability=25,
            owner_id=lead.owner_id or actor_id,
        )
        lead.status = Lead.Status.CONVERTED
        lead.save(update_fields=["status", "company", "updated_at"])
        return self._opportunity_dto(opportunity)

    # ── Opportunities ──────────────────────────────────────────

    def list_opportunities(self, actor_id: UUID, organization_id: UUID) -> list[OpportunityDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._opportunity_dto(o)
            for o in Opportunity.objects.filter(organization_id=organization_id)
        ]

    def create_opportunity(
        self, actor_id: UUID, organization_id: UUID, data: dict
    ) -> OpportunityDTO:
        self._require_member(actor_id, organization_id)
        company = self._get_company(data["company_id"])
        if company.organization_id != organization_id:
            raise CompanyNotFoundError()
        opp = Opportunity.objects.create(
            organization_id=organization_id,
            **self._opportunity_fields(data),
        )
        return self._opportunity_dto(opp)

    def get_opportunity(self, actor_id: UUID, opportunity_id: UUID) -> OpportunityDTO:
        opp = self._get_opportunity(opportunity_id)
        self._require_member(actor_id, opp.organization_id)
        return self._opportunity_dto(opp)

    def update_opportunity(
        self, actor_id: UUID, opportunity_id: UUID, data: dict
    ) -> OpportunityDTO:
        opp = self._get_opportunity(opportunity_id)
        self._require_member(actor_id, opp.organization_id)
        for key, value in self._opportunity_fields(data, partial=True).items():
            setattr(opp, key, value)
        opp.save()
        return self._opportunity_dto(opp)

    def delete_opportunity(self, actor_id: UUID, opportunity_id: UUID) -> None:
        opp = self._get_opportunity(opportunity_id)
        self._require_member(actor_id, opp.organization_id)
        opp.delete()

    def pipeline(self, actor_id: UUID, organization_id: UUID) -> PipelineDTO:
        self._require_member(actor_id, organization_id)
        stages: dict[str, list[OpportunityDTO]] = {s.value: [] for s in OpportunityStage}
        for opp in Opportunity.objects.filter(organization_id=organization_id):
            stages.setdefault(opp.stage, []).append(self._opportunity_dto(opp))
        return PipelineDTO(stages=stages)

    # ── Notes ──────────────────────────────────────────────────

    def list_notes(self, actor_id: UUID, organization_id: UUID) -> list[NoteDTO]:
        self._require_member(actor_id, organization_id)
        return [self._note_dto(n) for n in CrmNote.objects.filter(organization_id=organization_id)]

    def create_note(self, actor_id: UUID, organization_id: UUID, data: dict) -> NoteDTO:
        self._require_member(actor_id, organization_id)
        note = CrmNote.objects.create(
            organization_id=organization_id,
            related_type=data["related_type"],
            object_id=data["object_id"],
            body=data["body"],
            author_id=actor_id,
        )
        return self._note_dto(note)

    def get_note(self, actor_id: UUID, note_id: UUID) -> NoteDTO:
        note = self._get_note(note_id)
        self._require_member(actor_id, note.organization_id)
        return self._note_dto(note)

    def update_note(self, actor_id: UUID, note_id: UUID, data: dict) -> NoteDTO:
        note = self._get_note(note_id)
        self._require_member(actor_id, note.organization_id)
        if "body" in data:
            note.body = data["body"]
        if "related_type" in data:
            note.related_type = data["related_type"]
        if "object_id" in data:
            note.object_id = data["object_id"]
        note.save()
        return self._note_dto(note)

    def delete_note(self, actor_id: UUID, note_id: UUID) -> None:
        note = self._get_note(note_id)
        self._require_member(actor_id, note.organization_id)
        note.delete()

    # ── Activities ─────────────────────────────────────────────

    def list_activities(self, actor_id: UUID, organization_id: UUID) -> list[ActivityDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._activity_dto(a)
            for a in CrmActivity.objects.filter(organization_id=organization_id)
        ]

    def create_activity(self, actor_id: UUID, organization_id: UUID, data: dict) -> ActivityDTO:
        self._require_member(actor_id, organization_id)
        fields = self._validated_activity_fields(organization_id, data)
        activity = CrmActivity.objects.create(
            organization_id=organization_id,
            **fields,
        )
        return self._activity_dto(activity)

    def list_calls(self, actor_id: UUID, organization_id: UUID) -> list[ActivityDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._activity_dto(activity)
            for activity in CrmActivity.objects.filter(
                organization_id=organization_id, type=CrmActivity.Type.CALL
            )
        ]

    def create_call(self, actor_id: UUID, organization_id: UUID, data: dict) -> ActivityDTO:
        payload = {**data, "type": CrmActivity.Type.CALL}
        return self.create_activity(actor_id, organization_id, payload)

    def get_activity(self, actor_id: UUID, activity_id: UUID) -> ActivityDTO:
        activity = self._get_activity(activity_id)
        self._require_member(actor_id, activity.organization_id)
        return self._activity_dto(activity)

    def update_activity(self, actor_id: UUID, activity_id: UUID, data: dict) -> ActivityDTO:
        activity = self._get_activity(activity_id)
        self._require_member(actor_id, activity.organization_id)
        fields = self._validate_activity_links(activity.organization_id, data)
        for key, value in self._activity_fields(fields, partial=True).items():
            setattr(activity, key, value)
        activity.save()
        return self._activity_dto(activity)

    def delete_activity(self, actor_id: UUID, activity_id: UUID) -> None:
        activity = self._get_activity(activity_id)
        self._require_member(actor_id, activity.organization_id)
        activity.delete()

    # ── Client feedback, insights, recommendations ─────────────

    def list_feedback(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        contact_id: UUID | None = None,
        company_id: UUID | None = None,
    ) -> list[FeedbackDTO]:
        self._require_member(actor_id, organization_id)
        queryset = ClientFeedback.objects.filter(organization_id=organization_id)
        if contact_id:
            queryset = queryset.filter(contact_id=contact_id)
        if company_id:
            queryset = queryset.filter(company_id=company_id)
        return [self._feedback_dto(item) for item in queryset]

    def create_feedback(self, actor_id: UUID, organization_id: UUID, data: dict) -> FeedbackDTO:
        self._require_member(actor_id, organization_id)
        fields = self._validated_feedback_fields(organization_id, data, actor_id)
        feedback = ClientFeedback.objects.create(
            organization_id=organization_id,
            **fields,
        )
        return self._feedback_dto(feedback)

    def get_feedback(self, actor_id: UUID, feedback_id: UUID) -> FeedbackDTO:
        feedback = self._get_feedback(feedback_id)
        self._require_member(actor_id, feedback.organization_id)
        return self._feedback_dto(feedback)

    def update_feedback(self, actor_id: UUID, feedback_id: UUID, data: dict) -> FeedbackDTO:
        feedback = self._get_feedback(feedback_id)
        self._require_member(actor_id, feedback.organization_id)
        fields = self._validated_feedback_fields(
            feedback.organization_id, data, actor_id, partial=True
        )
        for key, value in fields.items():
            setattr(feedback, key, value)
        feedback.save()
        return self._feedback_dto(feedback)

    def delete_feedback(self, actor_id: UUID, feedback_id: UUID) -> None:
        feedback = self._get_feedback(feedback_id)
        self._require_member(actor_id, feedback.organization_id)
        feedback.delete()

    def client_insights(self, actor_id: UUID, contact_id: UUID) -> dict[str, Any]:
        contact = self._get_contact(contact_id)
        self._require_member(actor_id, contact.organization_id)
        company = contact.company
        activity_q = Q(contact_id=contact.id)
        feedback_q = Q(contact_id=contact.id)
        opportunity_q = Q(contact_id=contact.id)
        if company is not None:
            activity_q |= Q(company_id=company.id)
            feedback_q |= Q(company_id=company.id)
            opportunity_q |= Q(company_id=company.id)

        activities = list(
            CrmActivity.objects.filter(organization_id=contact.organization_id).filter(activity_q)
        )
        feedback = list(
            ClientFeedback.objects.filter(organization_id=contact.organization_id).filter(
                feedback_q
            )
        )
        opportunities = list(
            Opportunity.objects.filter(organization_id=contact.organization_id).filter(
                opportunity_q
            )
        )
        now = timezone.now()
        completed = [a.completed_at or a.created_at for a in activities]
        ratings = [item.rating for item in feedback if item.rating is not None]
        calls = [a for a in activities if a.type == CrmActivity.Type.CALL]
        overdue = [
            a
            for a in activities
            if a.completed_at is None and a.due_at is not None and a.due_at < now
        ]
        open_opportunities = [
            o
            for o in opportunities
            if o.stage not in {Opportunity.Stage.CLOSED_WON, Opportunity.Stage.CLOSED_LOST}
        ]
        average_rating = round(sum(ratings) / len(ratings), 1) if ratings else None
        health_score = 55
        if average_rating is not None:
            health_score += int((average_rating - 3) * 12)
        health_score -= len(overdue) * 8
        if any(item.follow_up_required for item in feedback):
            health_score -= 10
        if open_opportunities:
            health_score += 8
        health_score = max(0, min(100, health_score))
        health_label = (
            "At risk" if health_score < 45 else "Healthy" if health_score >= 70 else "Monitor"
        )

        recommendations = self._recommendations_for_contact(
            contact=contact,
            company=company,
            activities=activities,
            feedback=feedback,
            opportunities=open_opportunities,
            now=now,
        )
        return {
            "contact": self._contact_dto(contact),
            "company": self._company_dto(company) if company else None,
            "health_score": health_score,
            "health_label": health_label,
            "last_contact_at": max(completed) if completed else None,
            "next_due_at": min(
                (a.due_at for a in activities if a.due_at and a.completed_at is None),
                default=None,
            ),
            "call_count": len(calls),
            "activity_count": len(activities),
            "feedback_count": len(feedback),
            "average_rating": average_rating,
            "open_opportunity_count": len(open_opportunities),
            "open_opportunity_amount": str(
                sum((o.amount for o in open_opportunities), Decimal("0"))
            ),
            "overdue_count": len(overdue),
            "recent_activities": [self._activity_dto(a) for a in activities[:10]],
            "recent_feedback": [self._feedback_dto(item) for item in feedback[:10]],
            "open_opportunities": [self._opportunity_dto(o) for o in open_opportunities],
            "recommendations": recommendations,
        }

    def recommendations(self, actor_id: UUID, organization_id: UUID) -> list[dict[str, Any]]:
        self._require_member(actor_id, organization_id)
        now = timezone.now()
        items: list[dict[str, Any]] = []

        overdue = CrmActivity.objects.filter(
            organization_id=organization_id,
            completed_at__isnull=True,
            due_at__lt=now,
        ).select_related("contact", "company")
        for activity in overdue[:25]:
            items.append(
                {
                    "type": "overdue_activity",
                    "priority": "high",
                    "score": 92,
                    "title": f"Follow up overdue: {activity.subject}",
                    "reason": "This activity is past its due date"
                    + self._client_suffix(activity.contact, activity.company),
                    "contact_id": str(activity.contact_id) if activity.contact_id else None,
                    "company_id": str(activity.company_id) if activity.company_id else None,
                    "activity_id": str(activity.id),
                    "due_at": activity.due_at.isoformat() if activity.due_at else None,
                }
            )

        low_feedback = (
            ClientFeedback.objects.filter(organization_id=organization_id)
            .filter(Q(rating__lte=3) | Q(follow_up_required=True))
            .select_related("contact", "company")
        )
        for feedback in low_feedback[:25]:
            items.append(
                {
                    "type": "feedback_recovery",
                    "priority": "high",
                    "score": 90,
                    "title": "Respond to unhappy client feedback",
                    "reason": (feedback.comment[:160] or "Client feedback needs a response")
                    + self._client_suffix(feedback.contact, feedback.company),
                    "contact_id": str(feedback.contact_id) if feedback.contact_id else None,
                    "company_id": str(feedback.company_id) if feedback.company_id else None,
                    "feedback_id": str(feedback.id),
                    "due_at": None,
                }
            )

        stale_before = now - timedelta(days=7)
        stale_opportunities = (
            Opportunity.objects.filter(
                organization_id=organization_id,
                stage__in=[Opportunity.Stage.PROPOSAL, Opportunity.Stage.NEGOTIATION],
                updated_at__lt=stale_before,
            )
            .select_related("contact", "company")
            .order_by("-amount")
        )
        for opportunity in stale_opportunities[:25]:
            items.append(
                {
                    "type": "stale_opportunity",
                    "priority": "medium" if opportunity.amount < 1000 else "high",
                    "score": 78,
                    "title": f"Re-engage: {opportunity.name}",
                    "reason": "Proposal-stage deal has had no update for 7+ days"
                    + self._client_suffix(opportunity.contact, opportunity.company),
                    "contact_id": str(opportunity.contact_id) if opportunity.contact_id else None,
                    "company_id": str(opportunity.company_id),
                    "opportunity_id": str(opportunity.id),
                    "due_at": None,
                }
            )

        thirty_days_ago = now - timedelta(days=30)
        recent_contact_ids = set(
            CrmActivity.objects.filter(
                organization_id=organization_id,
                created_at__gte=thirty_days_ago,
                contact__isnull=False,
            ).values_list("contact_id", flat=True)
        )
        quiet_contacts = (
            Contact.objects.filter(organization_id=organization_id, status=Contact.Status.ACTIVE)
            .exclude(id__in=recent_contact_ids)
            .select_related("company")[:25]
        )
        for contact in quiet_contacts:
            items.append(
                {
                    "type": "quiet_client",
                    "priority": "medium",
                    "score": 64,
                    "title": f"Check in with {contact.first_name} {contact.last_name}".strip(),
                    "reason": "No logged activity in the last 30 days"
                    + self._client_suffix(contact, contact.company),
                    "contact_id": str(contact.id),
                    "company_id": str(contact.company_id) if contact.company_id else None,
                    "due_at": None,
                }
            )

        items.sort(key=lambda item: item["score"], reverse=True)
        return items[:12]

    def ai_follow_up(self, actor_id: UUID, activity_id: UUID) -> dict[str, Any]:
        from infrastructure.ai.guardrails import (
            with_untrusted_data_instruction,
            wrap_untrusted,
        )

        activity = self._get_activity(activity_id)
        self._require_member(actor_id, activity.organization_id)
        activity_data = (
            f"Type: {activity.type}\nSubject: {activity.subject}\n"
            f"Related: {activity.related_type} {activity.related_id}"
        )
        body = complete(
            "Write a concise professional follow-up email/note for the CRM activity in "
            "the untrusted_data block:\n"
            f"{wrap_untrusted(activity_data, source='crm_activity')}",
            system=with_untrusted_data_instruction(
                with_organization_context(
                    "You are a CRM assistant. Write brief, actionable follow-ups.",
                    activity.organization_id,
                )
            ),
            organization_id=str(activity.organization_id),
        )
        note = CrmNote.objects.create(
            organization_id=activity.organization_id,
            related_type=activity.related_type or "activity",
            object_id=activity.related_id or activity.id,
            body=body,
            author_id=actor_id,
        )
        follow = CrmActivity.objects.create(
            organization_id=activity.organization_id,
            type=CrmActivity.Type.FOLLOW_UP,
            subject=f"Follow-up: {activity.subject}",
            related_type=activity.related_type,
            related_id=activity.related_id,
            assignee_id=activity.assignee_id or actor_id,
            due_at=timezone.now(),
        )
        return {
            "note": self._note_dto(note),
            "activity": self._activity_dto(follow),
            "content": body,
        }

    # ── Helpers ────────────────────────────────────────────────

    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        if self._memberships.get(user_id, organization_id) is None:
            raise NotOrganizationMemberError()

    def _get_company(self, company_id: UUID) -> Company:
        try:
            return Company.objects.get(pk=company_id)
        except Company.DoesNotExist as exc:
            raise CompanyNotFoundError() from exc

    def _get_contact(self, contact_id: UUID) -> Contact:
        try:
            return Contact.objects.get(pk=contact_id)
        except Contact.DoesNotExist as exc:
            raise ContactNotFoundError() from exc

    def _get_lead(self, lead_id: UUID) -> Lead:
        try:
            return Lead.objects.get(pk=lead_id)
        except Lead.DoesNotExist as exc:
            raise LeadNotFoundError() from exc

    def _get_opportunity(self, opportunity_id: UUID) -> Opportunity:
        try:
            return Opportunity.objects.get(pk=opportunity_id)
        except Opportunity.DoesNotExist as exc:
            raise OpportunityNotFoundError() from exc

    def _get_note(self, note_id: UUID) -> CrmNote:
        try:
            return CrmNote.objects.get(pk=note_id)
        except CrmNote.DoesNotExist as exc:
            raise NoteNotFoundError() from exc

    def _get_activity(self, activity_id: UUID) -> CrmActivity:
        try:
            return CrmActivity.objects.get(pk=activity_id)
        except CrmActivity.DoesNotExist as exc:
            raise ActivityNotFoundError() from exc

    def _get_feedback(self, feedback_id: UUID) -> ClientFeedback:
        try:
            return ClientFeedback.objects.get(pk=feedback_id)
        except ClientFeedback.DoesNotExist as exc:
            raise FeedbackNotFoundError() from exc

    def _validated_activity_fields(self, organization_id: UUID, data: dict) -> dict[str, Any]:
        fields = self._activity_fields(data)
        return self._validate_activity_links(organization_id, fields, create=True)

    def _validate_activity_links(
        self, organization_id: UUID, data: dict, *, create: bool = False
    ) -> dict[str, Any]:
        result = dict(data)
        if result.get("contact_id"):
            contact = self._get_contact(result["contact_id"])
            if contact.organization_id != organization_id:
                raise ContactNotFoundError()
        if result.get("company_id"):
            company = self._get_company(result["company_id"])
            if company.organization_id != organization_id:
                raise CompanyNotFoundError()
        if result.get("opportunity_id"):
            opportunity = self._get_opportunity(result["opportunity_id"])
            if opportunity.organization_id != organization_id:
                raise OpportunityNotFoundError()
        if create and not result.get("related_type"):
            if result.get("contact_id"):
                result["related_type"] = "contact"
                result["related_id"] = result["contact_id"]
            elif result.get("opportunity_id"):
                result["related_type"] = "opportunity"
                result["related_id"] = result["opportunity_id"]
            elif result.get("company_id"):
                result["related_type"] = "company"
                result["related_id"] = result["company_id"]
        return result

    def _validated_feedback_fields(
        self,
        organization_id: UUID,
        data: dict,
        actor_id: UUID,
        *,
        partial: bool = False,
    ) -> dict[str, Any]:
        fields = self._feedback_fields(data, partial=partial)
        contact = None
        if fields.get("contact_id"):
            contact = self._get_contact(fields["contact_id"])
            if contact.organization_id != organization_id:
                raise ContactNotFoundError()
        if fields.get("company_id"):
            company = self._get_company(fields["company_id"])
            if company.organization_id != organization_id:
                raise CompanyNotFoundError()
        if fields.get("opportunity_id"):
            opportunity = self._get_opportunity(fields["opportunity_id"])
            if opportunity.organization_id != organization_id:
                raise OpportunityNotFoundError()
        if fields.get("activity_id"):
            activity = self._get_activity(fields["activity_id"])
            if activity.organization_id != organization_id:
                raise ActivityNotFoundError()
        if contact is not None and "company_id" not in fields:
            fields["company_id"] = contact.company_id

        rating = fields.get("rating")
        if rating is not None and not (1 <= int(rating) <= 5):
            raise ValidationError("Rating must be between 1 and 5.")

        if "sentiment" not in data:
            if rating is not None:
                fields["sentiment"] = (
                    ClientFeedback.Sentiment.POSITIVE
                    if rating >= 4
                    else ClientFeedback.Sentiment.NEGATIVE
                    if rating <= 2
                    else ClientFeedback.Sentiment.NEUTRAL
                )
            elif not partial:
                fields["sentiment"] = ClientFeedback.Sentiment.NEUTRAL
        if "follow_up_required" not in data:
            fields["follow_up_required"] = bool(
                (rating is not None and rating <= 3)
                or fields.get("sentiment") == ClientFeedback.Sentiment.NEGATIVE
            )
        if "tags" in fields and not isinstance(fields["tags"], list):
            fields["tags"] = [fields["tags"]]
        if not partial:
            fields["created_by_id"] = actor_id
        return fields

    @staticmethod
    def _client_suffix(contact: Contact | None, company: Company | None) -> str:
        if contact is not None:
            name = f"{contact.first_name} {contact.last_name}".strip()
            return f" for {name}" if name else ""
        if company is not None:
            return f" for {company.name}"
        return ""

    def _recommendations_for_contact(
        self,
        *,
        contact: Contact,
        company: Company | None,
        activities: list[CrmActivity],
        feedback: list[ClientFeedback],
        opportunities: list[Opportunity],
        now: Any,
    ) -> list[dict[str, Any]]:
        suffix = self._client_suffix(contact, company)
        items: list[dict[str, Any]] = []
        overdue = [
            a
            for a in activities
            if a.completed_at is None and a.due_at is not None and a.due_at < now
        ]
        if overdue:
            items.append(
                {
                    "type": "overdue_activity",
                    "priority": "high",
                    "score": 92,
                    "title": f"Follow up: {overdue[0].subject}",
                    "reason": f"An activity is overdue{suffix}.",
                    "contact_id": str(contact.id),
                    "company_id": str(company.id) if company else None,
                    "activity_id": str(overdue[0].id),
                    "due_at": overdue[0].due_at.isoformat() if overdue[0].due_at else None,
                }
            )
        urgent_feedback = [
            item
            for item in feedback
            if item.follow_up_required or (item.rating is not None and item.rating <= 3)
        ]
        if urgent_feedback:
            items.append(
                {
                    "type": "feedback_recovery",
                    "priority": "high",
                    "score": 90,
                    "title": "Respond to client feedback",
                    "reason": (urgent_feedback[0].comment[:160] or "Feedback needs a response")
                    + suffix,
                    "contact_id": str(contact.id),
                    "company_id": str(company.id) if company else None,
                    "feedback_id": str(urgent_feedback[0].id),
                    "due_at": None,
                }
            )
        stale = [
            o
            for o in opportunities
            if o.stage in {Opportunity.Stage.PROPOSAL, Opportunity.Stage.NEGOTIATION}
        ]
        if stale:
            items.append(
                {
                    "type": "stale_opportunity",
                    "priority": "medium",
                    "score": 78,
                    "title": f"Re-engage proposal: {stale[0].name}",
                    "reason": f"Keep momentum on this open deal{suffix}.",
                    "contact_id": str(contact.id),
                    "company_id": str(company.id) if company else None,
                    "opportunity_id": str(stale[0].id),
                    "due_at": None,
                }
            )
        positive = [item for item in feedback if item.rating is not None and item.rating >= 4]
        if positive and opportunities:
            items.append(
                {
                    "type": "positive_feedback",
                    "priority": "medium",
                    "score": 68,
                    "title": "Ask for a check-in or testimonial",
                    "reason": f"Recent {positive[0].rating}/5 feedback suggests a good moment{suffix}.",
                    "contact_id": str(contact.id),
                    "company_id": str(company.id) if company else None,
                    "due_at": None,
                }
            )
        if not activities:
            items.append(
                {
                    "type": "first_contact",
                    "priority": "medium",
                    "score": 60,
                    "title": f"Log a first check-in with {contact.first_name}",
                    "reason": f"No activity is recorded yet{suffix}.",
                    "contact_id": str(contact.id),
                    "company_id": str(company.id) if company else None,
                    "due_at": None,
                }
            )
        items.sort(key=lambda item: item["score"], reverse=True)
        return items

    @staticmethod
    def _company_fields(data: dict, partial: bool = False) -> dict:
        keys = ("name", "domain", "industry", "size", "website", "phone", "address", "metadata")
        defaults = {k: ({} if k == "metadata" else "") for k in keys}
        if partial:
            return {k: data[k] for k in keys if k in data}
        return {k: data.get(k, defaults[k]) for k in keys}

    @staticmethod
    def _contact_fields(data: dict, partial: bool = False) -> dict:
        mapping = {
            "company_id": "company_id",
            "first_name": "first_name",
            "last_name": "last_name",
            "email": "email",
            "phone": "phone",
            "title": "title",
            "status": "status",
        }
        result = {}
        for src, dest in mapping.items():
            if src in data:
                result[dest] = data[src]
            elif (not partial and src == "first_name") or (
                not partial and src in ("last_name", "email", "phone", "title")
            ):
                result[dest] = data.get(src, "")
            elif not partial and src == "status":
                result[dest] = data.get(src, Contact.Status.ACTIVE)
            elif not partial and src == "company_id":
                result[dest] = data.get(src)
        return result

    @staticmethod
    def _lead_fields(data: dict, partial: bool = False) -> dict:
        keys = ("contact_id", "company_id", "title", "source", "status", "score", "owner_id")
        result = {}
        for k in keys:
            if k in data:
                result[k] = data[k]
            elif not partial:
                defaults = {
                    "title": "",
                    "source": "",
                    "status": Lead.Status.NEW,
                    "score": 0,
                    "contact_id": None,
                    "company_id": None,
                    "owner_id": None,
                }
                if k in defaults:
                    result[k] = data.get(k, defaults[k])
        return result

    @staticmethod
    def _opportunity_fields(data: dict, partial: bool = False) -> dict:
        keys = (
            "company_id",
            "contact_id",
            "name",
            "amount",
            "currency",
            "stage",
            "probability",
            "close_date",
            "owner_id",
        )
        result = {}
        for k in keys:
            if k in data:
                result[k] = data[k]
            elif not partial:
                defaults = {
                    "contact_id": None,
                    "name": "",
                    "amount": Decimal("0"),
                    "currency": "USD",
                    "stage": Opportunity.Stage.PROSPECTING,
                    "probability": 10,
                    "close_date": None,
                    "owner_id": None,
                }
                if k == "company_id":
                    result[k] = data["company_id"]
                elif k in defaults:
                    result[k] = data.get(k, defaults[k])
        return result

    @staticmethod
    def _activity_fields(data: dict, partial: bool = False) -> dict:
        keys = (
            "type",
            "subject",
            "due_at",
            "completed_at",
            "related_type",
            "related_id",
            "contact_id",
            "company_id",
            "opportunity_id",
            "direction",
            "outcome",
            "notes",
            "duration_minutes",
            "recording_url",
            "transcript",
            "assignee_id",
        )
        result = {}
        for k in keys:
            if k in data:
                result[k] = data[k]
            elif not partial:
                defaults = {
                    "type": CrmActivity.Type.TASK,
                    "subject": "",
                    "due_at": None,
                    "completed_at": None,
                    "related_type": "",
                    "related_id": None,
                    "contact_id": None,
                    "company_id": None,
                    "opportunity_id": None,
                    "direction": CrmActivity.Direction.UNKNOWN,
                    "outcome": "",
                    "notes": "",
                    "duration_minutes": None,
                    "recording_url": "",
                    "transcript": "",
                    "assignee_id": None,
                }
                result[k] = data.get(k, defaults[k])
        return result

    @staticmethod
    def _feedback_fields(data: dict, partial: bool = False) -> dict:
        keys = (
            "contact_id",
            "company_id",
            "opportunity_id",
            "activity_id",
            "source",
            "rating",
            "sentiment",
            "comment",
            "tags",
            "follow_up_required",
        )
        result = {}
        for k in keys:
            if k in data:
                result[k] = data[k]
            elif not partial:
                defaults = {
                    "contact_id": None,
                    "company_id": None,
                    "opportunity_id": None,
                    "activity_id": None,
                    "source": ClientFeedback.Source.MANUAL,
                    "rating": None,
                    "sentiment": ClientFeedback.Sentiment.NEUTRAL,
                    "comment": "",
                    "tags": [],
                    "follow_up_required": False,
                }
                result[k] = data.get(k, defaults[k])
        return result

    @staticmethod
    def _company_dto(c: Company) -> CompanyDTO:
        return CompanyDTO(
            id=c.id,
            organization_id=c.organization_id,
            name=c.name,
            domain=c.domain,
            industry=c.industry,
            size=c.size,
            website=c.website,
            phone=c.phone,
            address=c.address,
            metadata=c.metadata or {},
            created_at=c.created_at,
            updated_at=c.updated_at,
        )

    @staticmethod
    def _contact_dto(c: Contact) -> ContactDTO:
        return ContactDTO(
            id=c.id,
            organization_id=c.organization_id,
            company_id=c.company_id,
            first_name=c.first_name,
            last_name=c.last_name,
            email=c.email,
            phone=c.phone,
            title=c.title,
            status=c.status,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )

    @staticmethod
    def _lead_dto(lead: Lead) -> LeadDTO:
        return LeadDTO(
            id=lead.id,
            organization_id=lead.organization_id,
            contact_id=lead.contact_id,
            company_id=lead.company_id,
            title=lead.title,
            source=lead.source,
            status=lead.status,
            score=lead.score,
            owner_id=lead.owner_id,
            created_at=lead.created_at,
            updated_at=lead.updated_at,
        )

    @staticmethod
    def _opportunity_dto(o: Opportunity) -> OpportunityDTO:
        return OpportunityDTO(
            id=o.id,
            organization_id=o.organization_id,
            company_id=o.company_id,
            contact_id=o.contact_id,
            name=o.name,
            amount=o.amount,
            currency=o.currency,
            stage=o.stage,
            probability=o.probability,
            close_date=o.close_date,
            owner_id=o.owner_id,
            created_at=o.created_at,
            updated_at=o.updated_at,
        )

    @staticmethod
    def _note_dto(n: CrmNote) -> NoteDTO:
        return NoteDTO(
            id=n.id,
            organization_id=n.organization_id,
            related_type=n.related_type,
            object_id=n.object_id,
            body=n.body,
            author_id=n.author_id,
            created_at=n.created_at,
            updated_at=n.updated_at,
        )

    @staticmethod
    def _activity_dto(a: CrmActivity) -> ActivityDTO:
        return ActivityDTO(
            id=a.id,
            organization_id=a.organization_id,
            type=a.type,
            subject=a.subject,
            due_at=a.due_at,
            completed_at=a.completed_at,
            related_type=a.related_type,
            related_id=a.related_id,
            assignee_id=a.assignee_id,
            created_at=a.created_at,
            updated_at=a.updated_at,
            contact_id=a.contact_id,
            company_id=a.company_id,
            opportunity_id=a.opportunity_id,
            direction=a.direction,
            outcome=a.outcome,
            notes=a.notes,
            duration_minutes=a.duration_minutes,
            recording_url=a.recording_url,
            transcript=a.transcript,
        )

    @staticmethod
    def _feedback_dto(item: ClientFeedback) -> FeedbackDTO:
        return FeedbackDTO(
            id=item.id,
            organization_id=item.organization_id,
            contact_id=item.contact_id,
            company_id=item.company_id,
            opportunity_id=item.opportunity_id,
            activity_id=item.activity_id,
            source=item.source,
            rating=item.rating,
            sentiment=item.sentiment,
            comment=item.comment,
            tags=item.tags or [],
            follow_up_required=item.follow_up_required,
            created_by_id=item.created_by_id,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
