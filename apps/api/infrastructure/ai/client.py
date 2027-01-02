"""OpenAI-compatible chat client and provider resolution.

Novixa talks to chat models over the OpenAI Chat Completions API, normally via
OpenRouter. Embeddings use the same OpenAI-compatible endpoint when the
provider serves them (OpenRouter and Meta do not).
"""

from __future__ import annotations

import itertools
import json
import logging
import time
from dataclasses import dataclass
from typing import Any

from django.conf import settings

logger = logging.getLogger("infrastructure.ai")

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

_model_rotation = itertools.count()


@dataclass(frozen=True, slots=True)
class ChatConfig:
    provider: str
    api_key: str
    base_url: str | None
    model: str

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.model)


def resolve_chat_config() -> ChatConfig:
    """Resolve the OpenAI-compatible chat endpoint (OpenRouter by default)."""
    api_key = (getattr(settings, "OPENAI_API_KEY", "") or "").strip()
    base_url: str | None = (getattr(settings, "OPENAI_BASE_URL", "") or "").strip() or None
    if base_url is None and api_key.startswith("sk-or-"):
        base_url = OPENROUTER_BASE_URL
    model = (getattr(settings, "AI_DEFAULT_MODEL", "") or "gpt-4o-mini").strip()
    if base_url and "openrouter.ai" in base_url and "/" not in model:
        model = f"openai/{model}"
    return ChatConfig(
        provider="openrouter" if base_url and "openrouter.ai" in base_url else "openai",
        api_key=api_key,
        base_url=base_url.rstrip("/") if base_url else None,
        model=model,
    )


def chat_model_name() -> str:
    return resolve_chat_config().model


def chat_model_candidates() -> list[str]:
    """Primary model first, then fallbacks, de-duplicated."""
    primary = (getattr(settings, "AI_DEFAULT_MODEL", "") or "").strip()
    fallbacks = [
        str(item).strip()
        for item in (getattr(settings, "AI_FALLBACK_MODELS", []) or [])
        if str(item).strip()
    ]
    models: list[str] = []
    for item in [primary, *fallbacks]:
        if item and item not in models:
            models.append(item)
    return models or ["gpt-4o-mini"]


def rotated_chat_models() -> list[str]:
    """Round-robin the starting model so both share load and back each other up."""
    models = chat_model_candidates()
    start = next(_model_rotation) % len(models)
    return models[start:] + models[:start]


TOOL_ONLY_MODEL_PREFIXES = ("scaledown/",)

# OpenRouter reasoning continuations are signed blobs that must be sent back
# unchanged on the next assistant turn. Cap their size so stored history stays
# bounded even for long reasoning traces.
MAX_REASONING_DETAILS_CHARS = 16_000


def _requires_tools(model: str) -> bool:
    return model.startswith(TOOL_ONLY_MODEL_PREFIXES)


def normalize_reasoning_details(value: Any) -> list[dict[str, Any]]:
    """Return JSON-safe, bounded OpenRouter ``reasoning_details`` for storage."""
    if not value:
        return []
    if isinstance(value, dict):
        value = [value]
    if isinstance(value, str):
        value = [{"type": "reasoning.text", "text": value}]
    if not isinstance(value, list):
        return []
    cleaned: list[dict[str, Any]] = []
    total = 0
    for item in value[:16]:
        if not isinstance(item, dict):
            continue
        try:
            encoded = json.dumps(item, default=str, separators=(",", ":"))
        except (TypeError, ValueError):
            continue
        if total + len(encoded) > MAX_REASONING_DETAILS_CHARS:
            break
        cleaned.append(item)
        total += len(encoded)
    return cleaned


def extract_reasoning_details(completion: Any) -> list[dict[str, Any]]:
    """Pull signed reasoning details from an OpenAI-compatible completion."""
    choice = (getattr(completion, "choices", None) or [None])[0]
    message = getattr(choice, "message", None)
    if message is None:
        return []
    details = getattr(message, "reasoning_details", None)
    if details is None:
        details = getattr(message, "reasoning", None)
    return normalize_reasoning_details(details)


def create_chat_completion(
    *,
    messages: list[dict[str, Any]],
    max_tokens: int | None = None,
    temperature: float = 0.4,
    tools: list[dict[str, Any]] | None = None,
) -> Any:
    """Create a completion, rotating through the configured models.

    Models that can only answer with a tool call are skipped unless ``tools``
    is provided. A completion with no visible text (reasoning consumed the
    whole budget) is treated as a failure so the next model can answer.
    """
    client = get_chat_client()
    limit = (
        max_tokens
        if max_tokens is not None
        else int(getattr(settings, "AI_MAX_TOKENS", 3000) or 3000)
    )
    effort = (getattr(settings, "AI_REASONING_EFFORT", "") or "low").strip()
    deadline = time.monotonic() + float(getattr(settings, "AI_TOTAL_TIMEOUT_SECONDS", 45) or 45)
    errors: list[Exception] = []
    last_completion: Any = None
    candidates = rotated_chat_models()
    for model in candidates:
        if _requires_tools(model) and not tools:
            continue
        remaining = deadline - time.monotonic()
        if remaining <= 5:
            break
        # With several candidates, cap each attempt so later models still get
        # a turn inside the total deadline instead of one slow model eating it.
        per_model_cap = 30.0 if len(candidates) <= 2 else 12.0
        resolved_model = resolve_chat_model(model)
        # reasoning_details is an OpenRouter continuation field; sending it to
        # plain OpenAI-compatible models or tool-only models causes a 400.
        openrouter_model = "openrouter.ai" in (resolve_chat_config().base_url or "")
        if not openrouter_model or _requires_tools(model):
            provider_messages = [
                {k: v for k, v in msg.items() if k != "reasoning_details"} for msg in messages
            ]
        else:
            provider_messages = messages
        kwargs: dict[str, Any] = {
            "model": resolved_model,
            "messages": provider_messages,
            "temperature": temperature,
            "max_tokens": limit,
            "timeout": min(remaining, per_model_cap),
        }
        if tools:
            kwargs["tools"] = tools
        if effort and not _requires_tools(model):
            # OpenRouter forwards this only to reasoning-capable models and it
            # leaves room for visible text inside max_tokens.
            kwargs["extra_body"] = {"reasoning": {"effort": effort}}
        try:
            completion = client.chat.completions.create(**kwargs)
        except Exception as exc:  # try the next configured model
            errors.append(exc)
            logger.warning("chat_model_failed model=%s error=%s", model, str(exc)[:200])
            continue
        last_completion = completion
        choice = (getattr(completion, "choices", None) or [None])[0]
        message = getattr(choice, "message", None)
        content = getattr(message, "content", "") or ""
        tool_calls = getattr(message, "tool_calls", None)
        if content.strip() or tool_calls:
            return completion
        logger.warning("chat_model_empty_response model=%s", model)
    if last_completion is not None:
        return last_completion
    if errors:
        raise errors[-1]
    raise RuntimeError("No chat model is available for this request.")


def resolve_openai_base_url(api_key: str | None = None) -> str | None:
    """Return an explicit or auto-detected OpenAI-compatible base URL (embeddings)."""
    configured = (getattr(settings, "OPENAI_BASE_URL", "") or "").strip()
    if configured:
        return configured.rstrip("/")
    key = api_key if api_key is not None else (getattr(settings, "OPENAI_API_KEY", "") or "")
    if key.startswith("sk-or-"):
        return OPENROUTER_BASE_URL
    return None


def resolve_chat_model(model: str | None = None) -> str:
    """Resolve the chat model id for the active provider."""
    if model:
        base = resolve_chat_config().base_url or ""
        if "openrouter.ai" in base and "/" not in model:
            return f"openai/{model}"
        return model
    return resolve_chat_config().model


def resolve_embedding_model(model: str | None = None) -> str:
    name = (model or getattr(settings, "EMBEDDING_MODEL", "text-embedding-3-small") or "").strip()
    base = resolve_openai_base_url() or ""
    if "openrouter.ai" in base and "/" not in name:
        return f"openai/{name}"
    return name


def _build_client(config: ChatConfig) -> Any:
    from openai import OpenAI

    if not config.api_key:
        raise ValueError(
            "No chat provider API key is configured. Set OPENAI_API_KEY "
            "(an OpenRouter sk-or- key works with OPENAI_BASE_URL)."
        )

    kwargs: dict[str, Any] = {
        "api_key": config.api_key,
        "max_retries": int(getattr(settings, "AI_MAX_RETRIES", 0) or 0),
        "timeout": float(getattr(settings, "AI_REQUEST_TIMEOUT", 30) or 30),
    }
    if config.base_url:
        kwargs["base_url"] = config.base_url
    if config.base_url and "openrouter.ai" in config.base_url:
        frontend = getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000"
        kwargs["default_headers"] = {
            "HTTP-Referer": frontend,
            "X-Title": "Novixa",
        }
    return OpenAI(**kwargs)


def get_chat_client(api_key: str | None = None) -> Any:
    """Build an OpenAI SDK client for the resolved chat provider."""
    config = resolve_chat_config()
    if api_key:
        config = ChatConfig(
            provider=config.provider,
            api_key=api_key,
            base_url=config.base_url,
            model=config.model,
        )
    return _build_client(config)


def get_openai_client(api_key: str | None = None) -> Any:
    """Build an OpenAI SDK client for embeddings (OpenAI-compatible only)."""
    from openai import OpenAI

    key = (api_key if api_key is not None else getattr(settings, "OPENAI_API_KEY", "")) or ""
    if not key:
        raise ValueError("OPENAI_API_KEY is not configured.")

    kwargs: dict[str, Any] = {"api_key": key}
    base_url = resolve_openai_base_url(key)
    if base_url:
        kwargs["base_url"] = base_url
    if base_url and "openrouter.ai" in base_url:
        frontend = getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000"
        kwargs["default_headers"] = {
            "HTTP-Referer": frontend,
            "X-Title": "Novixa",
        }
    return OpenAI(**kwargs)


def chat_provider_configured() -> bool:
    return resolve_chat_config().configured


def chat_error_hint(error: str = "") -> str:
    """Return a provider-specific remediation hint for a failed chat call."""
    config = resolve_chat_config()
    text = (error or "").lower()
    if config.provider == "openrouter" or "openrouter" in text:
        return (
            "Add OpenRouter credits at https://openrouter.ai/settings/credits "
            "(or lower AI_MAX_TOKENS / use a smaller model)."
        )
    return "Fix billing/quota at https://platform.openai.com/settings/organization/billing."
