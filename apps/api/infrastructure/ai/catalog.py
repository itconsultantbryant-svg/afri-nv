"""Chat model catalog for Novixa AI.

Novixa runs on OpenRouter and rotates between the configured free models. The
actual ids come from settings (``AI_DEFAULT_MODEL`` + ``AI_FALLBACK_MODELS``) so
operators can swap models without a code change; this module adds the metadata
the product UI shows.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings

# Facts from OpenRouter's model list (context window, modalities). Unknown ids
# are still listed, just without extra claims.
MODEL_METADATA: dict[str, dict[str, Any]] = {
    "nvidia/nemotron-3.5-super-vl:free": {
        "name": "Nemotron 3.5 Super VL",
        "family": "NVIDIA Nemotron",
        "context_window": 1_000_000,
        "input_modalities": ["text", "image", "video"],
        "output_modalities": ["text"],
        "capabilities": ["reasoning", "multimodal"],
    },
    "nvidia/nemotron-3-ultra-550b-a55b:free": {
        "name": "Nemotron 3 Ultra",
        "family": "NVIDIA Nemotron",
        "context_window": 1_000_000,
        "input_modalities": ["text"],
        "output_modalities": ["text"],
        "capabilities": ["reasoning"],
    },
    "recursive/flint-v1.1:free": {
        "name": "Flint 1.1",
        "family": "Recursive",
        "context_window": 262_144,
        "input_modalities": ["text"],
        "output_modalities": ["text"],
        "capabilities": ["reasoning"],
    },
    "liquid/lfm-3-1.7b:free": {
        "name": "LFM 3 1.7B",
        "family": "Liquid AI",
        "context_window": 262_144,
        "input_modalities": ["text"],
        "output_modalities": ["text"],
        "capabilities": ["reasoning", "fast"],
    },
}


def primary_model_id() -> str:
    return (getattr(settings, "AI_DEFAULT_MODEL", "") or "").strip()


def fallback_model_ids() -> list[str]:
    return [
        str(item).strip()
        for item in (getattr(settings, "AI_FALLBACK_MODELS", []) or [])
        if str(item).strip()
    ]


def _entry(model_id: str) -> dict[str, Any]:
    meta = MODEL_METADATA.get(model_id, {})
    return {
        "id": model_id,
        "provider": "openrouter",
        "name": meta.get("name", model_id or "Novixa AI"),
        "family": meta.get("family", "OpenRouter"),
        "context_window": meta.get("context_window"),
        "input_modalities": meta.get("input_modalities", ["text"]),
        "output_modalities": meta.get("output_modalities", ["text"]),
        "capabilities": meta.get("capabilities", []),
    }


def model_catalog() -> list[dict[str, Any]]:
    ids = [primary_model_id(), *fallback_model_ids()]
    seen: list[str] = []
    for model_id in ids:
        if model_id and model_id not in seen:
            seen.append(model_id)
    return [_entry(model_id) for model_id in seen]


def model_info(*, configured: bool, provider: str, model_id: str) -> dict[str, Any]:
    """Public model metadata for the assistant UI (never includes API keys)."""
    catalog = model_catalog()
    active = next((item for item in catalog if item["id"] == model_id), _entry(model_id))
    return {
        "model": model_id,
        "name": active["name"],
        "provider": provider,
        "configured": configured,
        "primary": primary_model_id(),
        "fallbacks": fallback_model_ids(),
        "rotation": True,
        "serving_mode": "hosted",
        "catalog": catalog,
    }
