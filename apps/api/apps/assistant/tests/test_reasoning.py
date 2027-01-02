"""OpenRouter reasoning_details persistence and replay across chat turns."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.agents.infrastructure.dependencies import get_agent_service
from apps.assistant.application.dto import CreateConversationDTO, SendMessageDTO
from apps.assistant.infrastructure.dependencies import get_assistant_service
from apps.assistant.infrastructure.models import Message
from apps.knowledge.application.dto import (
    CreateConversationDTO as CreateKnowledgeConversationDTO,
    SendKnowledgeMessageDTO,
)
from apps.knowledge.infrastructure.dependencies import get_knowledge_service
from apps.knowledge.infrastructure.models import KnowledgeMessage
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from infrastructure.ai.client import (
    OPENROUTER_BASE_URL,
    ChatConfig,
    extract_reasoning_details,
    normalize_reasoning_details,
)


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


def _fake_config():
    return ChatConfig(
        provider="openrouter",
        api_key="sk-or-test",
        base_url=OPENROUTER_BASE_URL,
        model="nvidia/nemotron-3.5-super-vl:free",
    )


@pytest.mark.unit
def test_normalize_and_extract_reasoning_details() -> None:
    assert normalize_reasoning_details(None) == []
    assert normalize_reasoning_details("chain") == [{"type": "reasoning.text", "text": "chain"}]
    raw = [{"type": "reasoning.encrypted", "data": "sig"}, "ignored"]
    assert normalize_reasoning_details(raw) == [{"type": "reasoning.encrypted", "data": "sig"}]
    huge = [{"type": "reasoning.text", "text": "x" * 30_000}]
    assert len(normalize_reasoning_details(huge)) == 0

    completion = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Answer",
                    reasoning_details=[{"type": "reasoning.encrypted", "data": "sig"}],
                )
            )
        ]
    )
    assert extract_reasoning_details(completion) == [{"type": "reasoning.encrypted", "data": "sig"}]


@pytest.mark.django_db
@pytest.mark.unit
def test_assistant_persists_and_replays_reasoning_details(monkeypatch) -> None:
    import infrastructure.ai.client as client_mod

    user, org = _tenant("reasoning-assistant@novixa.ai", "reasoning-assistant")
    monkeypatch.setattr(client_mod, "resolve_chat_config", _fake_config)
    monkeypatch.setattr(client_mod, "chat_provider_configured", lambda: True)

    captured: list[list[dict]] = []

    def fake_create(*, messages, **kwargs):
        captured.append(messages)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Reply with reasoning",
                        reasoning_details=[{"type": "reasoning.encrypted", "data": "sig-1"}],
                    )
                )
            ],
            usage=SimpleNamespace(total_tokens=42),
        )

    monkeypatch.setattr(client_mod, "create_chat_completion", fake_create)

    service = get_assistant_service()
    conversation = service.create_conversation(
        user.id,
        CreateConversationDTO(organization_id=org.id, title="New conversation"),
    )
    first = service.send_message(user.id, conversation.id, SendMessageDTO(content="First question"))
    assert first.assistant_message.reasoning_details == [
        {"type": "reasoning.encrypted", "data": "sig-1"}
    ]
    stored = Message.objects.get(pk=first.assistant_message.id)
    assert stored.reasoning_details == [{"type": "reasoning.encrypted", "data": "sig-1"}]

    service.send_message(user.id, conversation.id, SendMessageDTO(content="Follow-up question"))
    assistant_turns = [m for m in captured[1] if m["role"] == "assistant"]
    assert assistant_turns
    assert assistant_turns[-1]["reasoning_details"] == [
        {"type": "reasoning.encrypted", "data": "sig-1"}
    ]


@pytest.mark.django_db
@pytest.mark.unit
def test_knowledge_persists_and_replays_reasoning_turn(monkeypatch) -> None:
    import apps.knowledge.application.services as knowledge_services

    user, org = _tenant("reasoning-knowledge@novixa.ai", "reasoning-knowledge")
    turns: list[dict | None] = []

    def fake_complete(
        prompt, *, system="", organization_id=None, max_tokens=None, reasoning_turn=None
    ):
        turns.append(reasoning_turn)
        return "Grounded answer", [{"type": "reasoning.text", "text": "sig-k"}]

    monkeypatch.setattr(knowledge_services, "complete_with_reasoning", fake_complete)
    service = get_knowledge_service()
    conversation = service.create_conversation(
        user.id,
        CreateKnowledgeConversationDTO(organization_id=org.id, title="New conversation"),
    )
    first = service.send_message(
        user.id, conversation.id, SendKnowledgeMessageDTO(content="Question one")
    )
    assert first.assistant_message.reasoning_details == [
        {"type": "reasoning.text", "text": "sig-k"}
    ]
    assert KnowledgeMessage.objects.get(pk=first.assistant_message.id).reasoning_details
    assert turns[0] is None

    service.send_message(user.id, conversation.id, SendKnowledgeMessageDTO(content="Question two"))
    assert turns[1] is not None
    assert turns[1]["instruction"] == "Question one"
    assert turns[1]["answer"] == "Grounded answer"
    assert turns[1]["reasoning_details"] == [{"type": "reasoning.text", "text": "sig-k"}]


@pytest.mark.django_db
@pytest.mark.unit
def test_command_center_replays_activity_reasoning_details(monkeypatch) -> None:
    user, org = _tenant("reasoning-command@novixa.ai", "reasoning-command")
    turns: list[dict | None] = []

    def fake_complete(prompt, *, system="", organization_id=None, reasoning_turn=None, **kwargs):
        turns.append(reasoning_turn)
        return "Structured reply", [{"type": "reasoning.encrypted", "data": "sig-c"}]

    monkeypatch.setattr("infrastructure.ai.llm.complete_with_reasoning", fake_complete)
    service = get_agent_service()
    service.command(user.id, org.id, "First instruction", mode="ask")
    service.command(user.id, org.id, "Second instruction", mode="ask")

    assert turns[0] is None
    assert turns[1] is not None
    assert turns[1]["instruction"] == "First instruction"
    assert turns[1]["reasoning_details"] == [{"type": "reasoning.encrypted", "data": "sig-c"}]
    latest = service.list_activity(user.id, org.id)[0]
    assert latest.metadata["reasoning_details"] == [
        {"type": "reasoning.encrypted", "data": "sig-c"}
    ]
