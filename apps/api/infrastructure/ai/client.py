"""OpenAI-compatible chat client and provider resolution.

Novixa talks to every chat model over the OpenAI Chat Completions API. Provider
resolution prefers Muse Spark (Meta) when it is configured, and otherwise uses
the generic OpenAI/OpenRouter endpoint. Embeddings always use the OpenAI
endpoint because Muse Spark only serves chat completions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.conf import settings

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MUSE_SPARK_LOCAL_BASE_URL = "http://localhost:30000/v1"
MUSE_SPARK_MODEL_FALLBACK = "muse-spark-1.3"

MUSE_SPARK_PROVIDERS = frozenset({"muse_spark", "muse", "meta", "openrouter"})


@dataclass(frozen=True, slots=True)
class ChatConfig:
    provider: str
    api_key: str
    base_url: str | None
    model: str

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.model)


def _muse_spark_base_url() -> str:
    configured = (getattr(settings, "MUSE_SPARK_BASE_URL", "") or "").strip()
    if configured:
        return configured.rstrip("/")
    if getattr(settings, "MUSE_SPARK_SELF_HOSTED", False):
        return MUSE_SPARK_LOCAL_BASE_URL
    return "https://api.meta.ai/v1"


def _muse_spark_config() -> ChatConfig:
    base_url = _muse_spark_base_url()
    self_hosted = bool(getattr(settings, "MUSE_SPARK_SELF_HOSTED", False)) or base_url.startswith(
        ("http://localhost", "http://127.0.0.1", "http://0.0.0.0")
    )
    api_key = (getattr(settings, "MUSE_SPARK_API_KEY", "") or "").strip()
    if not api_key and self_hosted:
        # SGLang/vLLM ignore the key but the OpenAI SDK requires a non-empty one.
        api_key = "novixa-local"
    model = (getattr(settings, "MUSE_SPARK_MODEL", "") or "").strip() or MUSE_SPARK_MODEL_FALLBACK
    return ChatConfig(
        provider="muse_spark_self_hosted" if self_hosted else "muse_spark",
        api_key=api_key,
        base_url=base_url,
        model=model,
    )


def _openai_config() -> ChatConfig:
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


def resolve_chat_config() -> ChatConfig:
    """Pick the chat provider from settings (explicit pin or auto-detect)."""
    provider = (getattr(settings, "AI_PROVIDER", "") or "auto").strip().lower()
    if provider in MUSE_SPARK_PROVIDERS:
        return _muse_spark_config()
    if provider == "openai":
        return _openai_config()

    # auto: Muse Spark is the preferred model when a key or self-host is configured.
    muse = _muse_spark_config()
    if muse.api_key:
        return muse
    return _openai_config()


def chat_model_name() -> str:
    return resolve_chat_config().model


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
            "No chat provider API key is configured. Set MUSE_SPARK_API_KEY "
            "(Muse Spark) or OPENAI_API_KEY."
        )

    kwargs: dict[str, Any] = {"api_key": config.api_key}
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
    if config.provider.startswith("muse_spark"):
        if "meta.ai" in (config.base_url or ""):
            return "Resolve the Meta AI billing issue, then retry."
        return "Check the Muse Spark gateway URL, key, and model, then retry."
    if config.provider == "openrouter" or "openrouter" in text:
        return (
            "Add OpenRouter credits at https://openrouter.ai/settings/credits "
            "(or lower AI_MAX_TOKENS / use a smaller model)."
        )
    return "Fix billing/quota at https://platform.openai.com/settings/organization/billing."
