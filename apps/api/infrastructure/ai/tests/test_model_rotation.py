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
