from __future__ import annotations

import io
import zipfile

import pytest
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.exports.application.exporters import export_docx, export_pdf, export_pptx, render_export
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service

CONTENT = "# Overview\n\n- First point\n- Second point\n\n## Details\n\nA paragraph of detail."


def _zip_names(payload: bytes) -> set[str]:
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        return set(archive.namelist())


def test_pdf_export_is_pdf() -> None:
    payload = export_pdf("Quarterly plan", CONTENT)

    assert payload.startswith(b"%PDF-1.4")
    assert b"Quarterly plan" in payload
    assert payload.rstrip().endswith(b"%%EOF")


def test_docx_export_contains_document_xml() -> None:
    payload = export_docx("Quarterly plan", CONTENT)

    names = _zip_names(payload)
    assert "word/document.xml" in names


def test_pptx_export_contains_slides() -> None:
    payload = export_pptx("Quarterly plan", CONTENT)

    names = _zip_names(payload)
    assert "ppt/presentation.xml" in names
    assert any(name.startswith("ppt/slides/slide") for name in names)


def test_render_export_formats() -> None:
    pdf, pdf_type, pdf_ext = render_export("pdf", "T", CONTENT)
    docx, docx_type, docx_ext = render_export("word", "T", CONTENT)
    pptx, pptx_type, pptx_ext = render_export("pptx", "T", CONTENT)

    assert (pdf_type, pdf_ext) == ("application/pdf", "pdf")
    assert docx_ext == "docx" and "wordprocessingml" in docx_type
    assert pptx_ext == "pptx" and "presentationml" in pptx_type
    assert pdf and docx and pptx


@pytest.mark.django_db
def test_export_endpoint_returns_file() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="exporter@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Export Org", slug="export-org")
    )
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))

    response = client.post(
        "/api/v1/exports/file/",
        {
            "organization_id": str(org.id),
            "title": "Board update",
            "content": CONTENT,
            "format": "pptx",
        },
        format="json",
    )

    assert response.status_code == 200
    assert response["Content-Type"].startswith(
        "application/vnd.openxmlformats-officedocument.presentationml"
    )
    assert "attachment; filename=" in response["Content-Disposition"]
    assert response.content.startswith(b"PK")


@pytest.mark.django_db
def test_export_requires_membership() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="outsider@novixa.ai", password="securepass123")
    )
    other, _ = get_auth_service().register(
        RegisterUserDTO(email="owner@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        other.id, CreateOrganizationDTO(name="Private Org", slug="private-org")
    )
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))

    response = client.post(
        "/api/v1/exports/file/",
        {"organization_id": str(org.id), "title": "X", "content": "Y", "format": "pdf"},
        format="json",
    )

    assert response.status_code == 403


def test_image_asset_renders_png() -> None:
    from apps.exports.application.images import render_asset

    payload = render_asset(
        kind="flyer",
        title="Grand opening this Friday",
        subtitle="20% off everything",
        body="Visit our new store for fresh bread, pastries, and coffee.",
        contact="+231 77 555 1234 · Monrovia",
    )

    assert payload.startswith(b"\x89PNG")


@pytest.mark.django_db
def test_image_endpoint_returns_png() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="designer@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Design Org", slug="design-org")
    )
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))

    response = client.post(
        "/api/v1/exports/image/",
        {
            "organization_id": str(org.id),
            "kind": "postcard",
            "title": "Holiday sale",
            "subtitle": "December 20-31",
            "body": "Gifts for everyone on your list.",
            "contact": "novixa.ai",
        },
        format="json",
    )

    assert response.status_code == 200
    assert response["Content-Type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")
