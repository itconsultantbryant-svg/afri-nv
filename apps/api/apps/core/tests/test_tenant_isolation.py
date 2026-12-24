"""Cross-tenant isolation across product domains."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.documents.infrastructure.dependencies import get_document_studio_service
from apps.knowledge.infrastructure.dependencies import get_knowledge_service
from apps.meetings.infrastructure.dependencies import get_meeting_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.reports.infrastructure.dependencies import get_report_service


def _tenants():
    auth = get_auth_service()
    org_service = get_organization_service()
    user_a, _ = auth.register(RegisterUserDTO(email="iso-a@novixa.ai", password="securepass123"))
    org_a = org_service.create(user_a.id, CreateOrganizationDTO(name="Iso A", slug="iso-a"))
    user_b, _ = auth.register(RegisterUserDTO(email="iso-b@novixa.ai", password="securepass123"))
    org_b = org_service.create(user_b.id, CreateOrganizationDTO(name="Iso B", slug="iso-b"))
    return user_a, org_a, user_b, org_b


@pytest.mark.django_db
@pytest.mark.unit
def test_documents_and_knowledge_isolated_between_tenants() -> None:
    user_a, org_a, user_b, org_b = _tenants()
    doc_service = get_document_studio_service()
    doc_a = doc_service.upload_document(
        user_a.id,
        org_a.id,
        title="Alpha Doc",
        uploaded=SimpleUploadedFile("alpha.txt", b"Alpha confidential", content_type="text/plain"),
    )
    doc_b = doc_service.upload_document(
        user_b.id,
        org_b.id,
        title="Beta Doc",
        uploaded=SimpleUploadedFile("beta.txt", b"Beta confidential", content_type="text/plain"),
    )

    with pytest.raises(NotOrganizationMemberError):
        doc_service.get_document(user_a.id, doc_b.id)
    with pytest.raises(NotOrganizationMemberError):
        doc_service.list_documents(user_a.id, org_b.id)
    with pytest.raises(NotOrganizationMemberError):
        doc_service.delete_document(user_a.id, doc_b.id)

    # Comparing across organizations must fail rather than read the other file.
    job = doc_service.create_job(
        user_a.id,
        doc_a.id,
        job_type="compare",
        params={"other_document_id": str(doc_b.id)},
    )
    assert job.status == "failed"
    assert "not found" in (job.error or "").lower()

    knowledge = get_knowledge_service()
    kb_a = knowledge.upload_document(
        user_a.id,
        org_a.id,
        title="Alpha KB",
        uploaded=SimpleUploadedFile("kb-a.txt", b"Alpha knowledge", content_type="text/plain"),
    )
    kb_b = knowledge.upload_document(
        user_b.id,
        org_b.id,
        title="Beta KB",
        uploaded=SimpleUploadedFile("kb-b.txt", b"Beta knowledge", content_type="text/plain"),
    )
    with pytest.raises(NotOrganizationMemberError):
        knowledge.get_document(user_a.id, kb_b.id)
    with pytest.raises(NotOrganizationMemberError):
        knowledge.list_documents(user_a.id, org_b.id)
    assert knowledge.get_document(user_a.id, kb_a.id).title == "Alpha KB"


@pytest.mark.django_db
@pytest.mark.unit
def test_reports_and_meetings_isolated_between_tenants() -> None:
    user_a, org_a, user_b, org_b = _tenants()
    report_service = get_report_service()
    report_b = report_service.generate(
        user_b.id,
        org_b.id,
        report_type="sales",
        title="Beta Sales",
    )
    assert report_b.organization_id == org_b.id
    with pytest.raises(NotOrganizationMemberError):
        report_service.get_report(user_a.id, report_b.id)
    with pytest.raises(NotOrganizationMemberError):
        report_service.list_reports(user_a.id, org_b.id)
    with pytest.raises(NotOrganizationMemberError):
        report_service.generate(user_a.id, org_b.id, report_type="sales")

    meeting_service = get_meeting_service()
    starts = timezone.now() + timedelta(days=1)
    meeting_b = meeting_service.create_meeting(
        user_b.id,
        org_b.id,
        {"title": "Beta Board", "starts_at": starts},
    )
    with pytest.raises(NotOrganizationMemberError):
        meeting_service.get_meeting(user_a.id, meeting_b.id)
    with pytest.raises(NotOrganizationMemberError):
        meeting_service.update_meeting(user_a.id, meeting_b.id, {"title": "Hacked"})
    with pytest.raises(NotOrganizationMemberError):
        meeting_service.delete_meeting(user_a.id, meeting_b.id)
    with pytest.raises(NotOrganizationMemberError):
        meeting_service.list_meetings(user_a.id, org_b.id)
    assert meeting_service.get_meeting(user_b.id, meeting_b.id).title == "Beta Board"
    assert meeting_service.list_meetings(user_a.id, org_a.id) == []
