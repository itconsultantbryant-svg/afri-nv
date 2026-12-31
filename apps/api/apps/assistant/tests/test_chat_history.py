"""Assistant chat history: send responses carry the conversation with
kind/model/preview, and history persists for reopening."""

from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.assistant.application.dto import CreateConversationDTO, SendMessageDTO
from apps.assistant.infrastructure.dependencies import get_assistant_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return User.objects.get(pk=user.id), org


@pytest.mark.django_db
@pytest.mark.unit
def test_send_message_returns_conversation_with_preview_and_model() -> None:
    user, org = _tenant("chat-history@novixa.ai", "chat-history")
    service = get_assistant_service()
    conversation = service.create_conversation(
        user.id,
        CreateConversationDTO(organization_id=org.id, title="New conversation"),
    )

    result = service.send_message(
        user.id, conversation.id, SendMessageDTO(content="What is my cash position?")
    )

    assert result.conversation is not None
    assert result.conversation.id == conversation.id
    assert result.conversation.preview
    assert result.conversation.model

    # History is listed newest-first and reopens with prior turns intact.
    listed = service.list_conversations(user.id, org.id)
    assert listed[0].id == conversation.id
    assert listed[0].preview == result.conversation.preview
    messages = service.list_messages(user.id, conversation.id)
    assert [m.role for m in messages] == ["user", "assistant"]


@pytest.mark.django_db
@pytest.mark.integration
def test_api_send_response_includes_conversation() -> None:
    user, org = _tenant("chat-history-api@novixa.ai", "chat-history-api")
    service = get_assistant_service()
    conversation = service.create_conversation(
        user.id,
        CreateConversationDTO(organization_id=org.id, title="New conversation"),
    )
    client = APIClient()
    client.force_authenticate(user=user)

    response = client.post(
        f"/api/v1/assistant/conversations/{conversation.id}/messages/?organization_id={org.id}",
        {"content": "Summarize my open tasks"},
        format="json",
    )
    assert response.status_code == status.HTTP_201_CREATED, response.data
    assert response.data["conversation"]["id"] == str(conversation.id)
    assert response.data["conversation"]["preview"]
    assert "kind" in response.data["conversation"]
