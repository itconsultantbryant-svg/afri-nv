"""Semantic relevance recall for chat history across conversations."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.assistant.application.dto import CreateConversationDTO, SendMessageDTO
from apps.assistant.infrastructure.dependencies import get_assistant_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from infrastructure.ai.relevance import rank_relevant, relevance_score, tokenize


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


@pytest.mark.unit
def test_rank_relevant_prefers_related_older_item_over_recent_unrelated() -> None:
    assert "payroll" in tokenize("What is the Ghana payroll tax rate?")
    assert relevance_score(set(), "anything") == 0.0
    now = datetime.now(UTC)
    ranked = rank_relevant(
        "What did we decide about Ghana payroll taxes?",
        [
            {
                "text": "Office furniture supplier quotation",
                "updated_at": now,
                "id": "recent-unrelated",
            },
            {
                "text": "Ghana payroll tax filing deadlines and PAYE rates",
                "updated_at": now - timedelta(days=20),
                "id": "older-related",
            },
        ],
        limit=1,
    )
    assert [item["id"] for item in ranked] == ["older-related"]


@pytest.mark.django_db
@pytest.mark.unit
def test_assistant_recalls_relevant_older_conversation(monkeypatch) -> None:
    import infrastructure.ai.client as client_mod

    user, org = _tenant("semantic-chat@novixa.ai", "semantic-chat")
    monkeypatch.setattr(
        client_mod,
        "resolve_chat_config",
        lambda: client_mod.ChatConfig(
            provider="openrouter",
            api_key="sk-or-test",
            base_url=client_mod.OPENROUTER_BASE_URL,
            model="nvidia/nemotron-3.5-super-vl:free",
        ),
    )
    monkeypatch.setattr(client_mod, "chat_provider_configured", lambda: True)

    prompts: list[list[dict]] = []

    def fake_create(*, messages, **kwargs):
        prompts.append(messages)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Grounded reply"))],
            usage=SimpleNamespace(total_tokens=30),
        )

    monkeypatch.setattr(client_mod, "create_chat_completion", fake_create)

    service = get_assistant_service()
    first = service.create_conversation(
        user.id, CreateConversationDTO(organization_id=org.id, title="Ghana payroll taxes")
    )
    service.send_message(
        user.id, first.id, SendMessageDTO(content="Ghana PAYE payroll tax rate is 30 percent")
    )
    second = service.create_conversation(
        user.id, CreateConversationDTO(organization_id=org.id, title="Office furniture")
    )
    service.send_message(
        user.id, second.id, SendMessageDTO(content="Office desk quotation from Acme Furniture")
    )
    third = service.create_conversation(
        user.id, CreateConversationDTO(organization_id=org.id, title="New conversation")
    )
    service.send_message(
        user.id, third.id, SendMessageDTO(content="What did we note about Ghana payroll taxes?")
    )

    system = prompts[-1][0]["content"]
    assert "Ghana payroll taxes" in system
    assert "PAYE payroll tax rate" in system
    assert "Acme Furniture" not in system
