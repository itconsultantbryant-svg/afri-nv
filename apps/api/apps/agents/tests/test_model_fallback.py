"""Chat model rotation: unavailable/empty models fall through to the next."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import infrastructure.ai.client as ai_client


def _completion(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text, tool_calls=None))]
    )


class _FakeCompletions:
    def __init__(self, behavior):
        self.behavior = behavior
        self.seen: list[str] = []

    def create(self, **kwargs):
        model = kwargs["model"]
        self.seen.append(model)
        outcome = self.behavior[model]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.mark.unit
def test_create_chat_completion_falls_through_unavailable_and_empty_models(monkeypatch) -> None:
    models = [
        "prime-intellect/intellect-4:free",
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
    ]
    behavior = {
        models[0]: RuntimeError("429 upstream rate-limited"),
        models[1]: _completion("   "),  # reasoning-only: no visible text
        models[2]: _completion("Final answer"),
    }
    fake = SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions(behavior)))
    monkeypatch.setattr(ai_client, "get_chat_client", lambda api_key=None: fake)
    monkeypatch.setattr(ai_client, "rotated_chat_models", lambda: list(models))

    completion = ai_client.create_chat_completion(
        messages=[{"role": "user", "content": "hi"}],
        max_tokens=300,
    )

    assert completion.choices[0].message.content == "Final answer"
    assert fake.chat.completions.seen == models
