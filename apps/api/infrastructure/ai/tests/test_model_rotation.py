from __future__ import annotations

from django.test import override_settings

from infrastructure.ai.catalog import model_catalog, model_info
from infrastructure.ai.client import (
    chat_model_candidates,
    resolve_chat_config,
    rotated_chat_models,
)


@override_settings(
    AI_PROVIDER="openai",
    OPENAI_API_KEY="sk-or-v1-test",
    OPENAI_BASE_URL="https://openrouter.ai/api/v1",
    AI_DEFAULT_MODEL="meta/muse-ember-1.1:free",
    AI_FALLBACK_MODELS=["scaledown/toolcall:free"],
)
def test_openrouter_config_and_candidates() -> None:
    config = resolve_chat_config()

    assert config.provider == "openrouter"
    assert config.base_url == "https://openrouter.ai/api/v1"
    assert chat_model_candidates() == [
        "meta/muse-ember-1.1:free",
        "scaledown/toolcall:free",
    ]


@override_settings(
    AI_DEFAULT_MODEL="meta/muse-ember-1.1:free",
    AI_FALLBACK_MODELS=["scaledown/toolcall:free"],
)
def test_rotation_alternates_primary_model() -> None:
    first = rotated_chat_models()
    second = rotated_chat_models()

    assert first[0] != second[0]
    assert (
        set(first)
        == set(second)
        == {
            "meta/muse-ember-1.1:free",
            "scaledown/toolcall:free",
        }
    )


def test_model_catalog_lists_both_openrouter_models() -> None:
    ids = {item["id"] for item in model_catalog()}

    assert ids == {"meta/muse-ember-1.1:free", "scaledown/toolcall:free"}


@override_settings(
    AI_DEFAULT_MODEL="meta/muse-ember-1.1:free",
    AI_FALLBACK_MODELS=["scaledown/toolcall:free"],
)
def test_model_info_returns_rotation_metadata() -> None:
    info = model_info(configured=True, provider="openrouter", model_id="meta/muse-ember-1.1:free")

    assert info["configured"] is True
    assert info["primary"] == "meta/muse-ember-1.1:free"
    assert info["fallbacks"] == ["scaledown/toolcall:free"]
    assert info["rotation"] is True


class _FakeCompletions:
    def __init__(self, behaviors: dict) -> None:
        self.behaviors = behaviors
        self.calls: list[str] = []

    def create(self, **kwargs):

        model = kwargs["model"]
        self.calls.append(model)
        behavior = self.behaviors.get(model)
        if isinstance(behavior, Exception):
            raise behavior
        return behavior


class _FakeClient:
    def __init__(self, behaviors: dict) -> None:
        self.chat = type("Chat", (), {})()
        self.chat.completions = _FakeCompletions(behaviors)


def _completion(text: str):
    from types import SimpleNamespace

    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text, tool_calls=None))]
    )


@override_settings(
    AI_DEFAULT_MODEL="meta/muse-ember-1.1:free",
    AI_FALLBACK_MODELS=["scaledown/toolcall:free"],
    AI_REASONING_EFFORT="low",
)
def test_tool_only_model_is_skipped_without_tools(monkeypatch) -> None:
    import itertools

    from infrastructure.ai import client as ai_client

    monkeypatch.setattr(ai_client, "_model_rotation", itertools.count())
    fake = _FakeClient(
        {
            "meta/muse-ember-1.1:free": _completion("hello"),
            "scaledown/toolcall:free": RuntimeError("tools required"),
        }
    )
    monkeypatch.setattr(ai_client, "get_chat_client", lambda *a, **k: fake)

    result = ai_client.create_chat_completion(messages=[{"role": "user", "content": "hi"}])

    assert result.choices[0].message.content == "hello"
    assert fake.chat.completions.calls == ["meta/muse-ember-1.1:free"]


@override_settings(
    AI_DEFAULT_MODEL="meta/muse-ember-1.1:free",
    AI_FALLBACK_MODELS=["scaledown/toolcall:free"],
    AI_REASONING_EFFORT="low",
)
def test_empty_reasoning_reply_falls_through_to_next_model(monkeypatch) -> None:
    import itertools

    from infrastructure.ai import client as ai_client

    monkeypatch.setattr(ai_client, "_model_rotation", itertools.count())
    tools = [{"type": "function", "function": {"name": "lookup", "parameters": {}}}]
    fake = _FakeClient(
        {
            "meta/muse-ember-1.1:free": _completion(""),
            "scaledown/toolcall:free": _completion("tool answer"),
        }
    )
    monkeypatch.setattr(ai_client, "get_chat_client", lambda *a, **k: fake)

    result = ai_client.create_chat_completion(
        messages=[{"role": "user", "content": "hi"}], tools=tools
    )

    assert result.choices[0].message.content == "tool answer"
    assert fake.chat.completions.calls == [
        "meta/muse-ember-1.1:free",
        "scaledown/toolcall:free",
    ]
