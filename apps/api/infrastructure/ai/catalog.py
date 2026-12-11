"""Chat model catalog for Novixa AI.

Novixa runs on OpenRouter. Two free models back each other up in rotation:

- ``meta/muse-ember-1.1:free``  multimodal reasoning (text/image/audio/video in)
- ``scaledown/toolcall:free``    tool-calling fallback

The catalog is metadata only; the actual ids come from settings so operators
can change models without a code change.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings

OPENROUTER_MODELS: tuple[dict[str, Any], ...] = (
    {
        "id": "meta/muse-ember-1.1:free",
        "name": "Muse Ember 1.1",
        "family": "Meta Muse",
        "provider": "openrouter",
        "input_modalities": ["text", "image", "audio", "video"],
        "output_modalities": ["text"],
        "capabilities": ["reasoning", "multimodal"],
        "summary": (
            "Meta's free multimodal reasoning model on OpenRouter. Reasoning shares the "
            "output budget, so allow roughly 2000 tokens for reliable visible text."
        ),
        "tags": ["reasoning", "multimodal", "free"],
    },
    {
        "id": "scaledown/toolcall:free",
        "name": "ScaleDown ToolCall",
        "family": "ScaleDown",
        "provider": "openrouter",
        "input_modalities": ["text"],
        "output_modalities": ["text"],
        "capabilities": ["tool_calling"],
        "summary": (
            "Free OpenRouter model specialised for tool calling. It rotates with the "
            "primary model so either can cover the other."
        ),
        "tags": ["tool-calling", "free"],
    },
)


def primary_model_id() -> str:
    return (getattr(settings, "AI_DEFAULT_MODEL", "") or "").strip()


def fallback_model_ids() -> list[str]:
    return [
        str(item).strip()
        for item in (getattr(settings, "AI_FALLBACK_MODELS", []) or [])
        if str(item).strip()
    ]


def model_catalog() -> list[dict[str, Any]]:
    return [dict(item) for item in OPENROUTER_MODELS]


def model_info(*, configured: bool, provider: str, model_id: str) -> dict[str, Any]:
    """Public model metadata for the assistant UI (never includes API keys)."""
    return {
        "model": model_id,
        "name": next(
            (item["name"] for item in OPENROUTER_MODELS if item["id"] == model_id),
            model_id or "Novixa AI",
        ),
        "provider": provider,
        "configured": configured,
        "primary": primary_model_id(),
        "fallbacks": fallback_model_ids(),
        "rotation": True,
        "serving_mode": "hosted",
        "catalog": model_catalog(),
    }
