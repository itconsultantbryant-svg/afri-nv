"""Model catalog for Novixa AI.

Muse Spark Open is Meta's open-weight agentic and coding model. Novixa can call
it through a hosted OpenAI-compatible gateway (Meta Model API, OpenRouter,
Together, Fireworks, ...) or a self-hosted SGLang/vLLM endpoint. The catalog
below is the single source of truth surfaced to the product UI and API.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from django.conf import settings


@dataclass(frozen=True, slots=True)
class ServingOption:
    id: str
    label: str
    description: str
    checkpoint: str = ""
    weights: str = ""
    hardware: str = ""


@dataclass(frozen=True, slots=True)
class ModelSpec:
    id: str
    name: str
    family: str
    parameters_total: str
    parameters_active: str
    architecture: str
    context_window: int
    input_modalities: tuple[str, ...]
    output_modalities: tuple[str, ...]
    languages: int
    license: str
    summary: str
    serving: tuple[ServingOption, ...] = field(default_factory=tuple)
    tags: tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["input_modalities"] = list(self.input_modalities)
        data["output_modalities"] = list(self.output_modalities)
        data["serving"] = [asdict(item) for item in self.serving]
        data["tags"] = list(self.tags)
        return data


MUSE_SPARK_OPEN = ModelSpec(
    id="muse-spark-open",
    name="Muse Spark Open",
    family="Meta Muse Spark",
    parameters_total="816B",
    parameters_active="42B",
    architecture="Sparse mixture-of-experts transformer with perception encoders",
    context_window=1_048_576,
    input_modalities=("text", "image", "audio", "video"),
    output_modalities=("text",),
    languages=100,
    license="Muse Model License",
    summary=(
        "Meta's open-weight agentic and coding model. Sparse mixture-of-experts with "
        "multimodal perception, a 1,048,576-token context window, and support for "
        "100+ languages."
    ),
    serving=(
        ServingOption(
            id="hosted",
            label="Hosted provider API",
            description=(
                "Call Muse Spark through an OpenAI-compatible gateway with no GPUs to "
                "provision (Meta Model API, OpenRouter, Together, Fireworks, ...)."
            ),
        ),
        ServingOption(
            id="self-hosted-bf16",
            label="Self-host · BF16",
            description="Full-precision reference checkpoint served with SGLang or vLLM.",
            checkpoint="meta-models/Muse-Spark-Open-816B-A42B",
            weights="~1.65 TB",
            hardware="TP8/EP8 on 8 x B300 (~2 TB VRAM with KV cache)",
        ),
        ServingOption(
            id="self-hosted-nvfp4",
            label="Self-host · NVFP4",
            description="4-bit weights with BF16 layers, served on one Blackwell node.",
            checkpoint="meta-models/Muse-Spark-Open-816B-A42B-NVFP4",
            weights="~537 GB",
            hardware="TP4/EP4 on 4 x B300",
        ),
    ),
    tags=("agentic", "coding", "multimodal", "open-weights"),
)

MUSE_SPARK_FAMILY: tuple[ModelSpec, ...] = (MUSE_SPARK_OPEN,)

# Hard cap so a very large configured context never overflows a hosted gateway.
MAX_PROMPT_CONTEXT_TOKENS = 1_048_576


def _active_model_id() -> str:
    explicit = (getattr(settings, "MUSE_SPARK_MODEL", "") or "").strip()
    if explicit and "open" in explicit.lower():
        return MUSE_SPARK_OPEN.id
    return MUSE_SPARK_OPEN.id


def active_model_spec() -> ModelSpec:
    return MUSE_SPARK_OPEN


def model_catalog() -> list[dict[str, Any]]:
    """Return the serializable catalog of models Novixa can run."""
    return [spec.as_dict() for spec in MUSE_SPARK_FAMILY]


def serving_mode() -> str:
    return "self-hosted" if getattr(settings, "MUSE_SPARK_SELF_HOSTED", False) else "hosted"


def model_info(*, configured: bool, provider: str, model_id: str) -> dict[str, Any]:
    """Public model metadata used by the assistant UI and API docs."""
    spec = active_model_spec()
    context = int(
        getattr(settings, "MUSE_SPARK_CONTEXT_WINDOW", spec.context_window) or spec.context_window
    )
    return {
        "catalog_id": _active_model_id(),
        "model": model_id,
        "provider": provider,
        "configured": configured,
        "serving_mode": serving_mode(),
        "context_window": min(context, MAX_PROMPT_CONTEXT_TOKENS),
        "name": spec.name,
        "family": spec.family,
        "parameters": {"total": spec.parameters_total, "active": spec.parameters_active},
        "architecture": spec.architecture,
        "input_modalities": list(spec.input_modalities),
        "output_modalities": list(spec.output_modalities),
        "languages": spec.languages,
        "license": spec.license,
        "summary": spec.summary,
        "tags": list(spec.tags),
        "catalog": model_catalog(),
    }
