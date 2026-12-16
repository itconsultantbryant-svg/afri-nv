"""OpenRouter image generation (Creative Studio AI mode).

Uses the dedicated Images API: ``POST {base}/images`` with a model such as
``tencent/hy-image-v3.5-preview``. Image models are paid, so a 402 from
OpenRouter is surfaced as a clear credits message.
"""

from __future__ import annotations

import base64
import binascii
import logging
from typing import Any

import httpx
from django.conf import settings

logger = logging.getLogger("infrastructure.ai")

DEFAULT_IMAGE_MODEL = "tencent/hy-image-v3.5-preview"
ASPECT_RATIOS = (
    "1:1",
    "1:2",
    "1:4",
    "2:1",
    "2:3",
    "3:2",
    "3:4",
    "4:1",
    "4:3",
    "4:5",
    "5:4",
    "9:16",
    "16:9",
)
RESOLUTIONS = ("1K", "1.5K", "2K", "4K")


class ImageGenerationError(RuntimeError):
    """Raised when the image provider cannot produce an image."""


def _images_endpoint() -> str:
    from infrastructure.ai.client import resolve_chat_config

    config = resolve_chat_config()
    base = config.base_url or "https://openrouter.ai/api/v1"
    return f"{base.rstrip('/')}/images"


def generate_image(
    prompt: str,
    *,
    aspect_ratio: str = "1:1",
    resolution: str = "1K",
    model: str | None = None,
) -> dict[str, Any]:
    """Generate one image and return ``{content, content_type, model}``."""
    from infrastructure.ai.client import resolve_chat_config

    text = (prompt or "").strip()
    if not text:
        raise ImageGenerationError("Describe the image you want first.")
    config = resolve_chat_config()
    if not config.api_key:
        raise ImageGenerationError("AI is not configured.")

    payload = {
        "model": model or getattr(settings, "AI_IMAGE_MODEL", DEFAULT_IMAGE_MODEL),
        "prompt": text[:2000],
        "resolution": resolution if resolution in RESOLUTIONS else "1K",
        "aspect_ratio": aspect_ratio if aspect_ratio in ASPECT_RATIOS else "1:1",
        "n": 1,
        "response_format": "b64_json",
    }
    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": getattr(settings, "FRONTEND_URL", "") or "https://novixa.ai",
        "X-Title": "Novixa",
    }
    try:
        response = httpx.post(_images_endpoint(), headers=headers, json=payload, timeout=180)
    except httpx.HTTPError as exc:
        raise ImageGenerationError("The image service is unreachable. Try again.") from exc

    if response.status_code >= 400:
        message = ""
        try:
            body = response.json()
            error = body.get("error") if isinstance(body, dict) else None
            message = str((error or {}).get("message") if isinstance(error, dict) else error or "")
        except ValueError:
            message = ""
        if response.status_code == 402:
            raise ImageGenerationError(
                "Image generation needs OpenRouter credits. Add credits at "
                "https://openrouter.ai/settings/credits, then try again."
            )
        if response.status_code in {401, 403}:
            raise ImageGenerationError(
                "The AI key cannot use image generation. Check the OpenRouter key."
            )
        if response.status_code == 404:
            raise ImageGenerationError(
                "The configured image model is not available. Check AI_IMAGE_MODEL."
            )
        if response.status_code == 429:
            raise ImageGenerationError("The image model is busy. Try again in a moment.")
        logger.warning("image_generation_failed status=%s", response.status_code)
        raise ImageGenerationError(message or "The image could not be generated.")

    try:
        data = response.json()
    except ValueError as exc:
        raise ImageGenerationError("The image service returned an invalid response.") from exc
    items = data.get("data") if isinstance(data, dict) else None
    if not items:
        raise ImageGenerationError("The image service returned no image.")
    item = items[0] if isinstance(items[0], dict) else {}
    encoded = item.get("b64_json") or item.get("b64Json") or ""
    if encoded:
        try:
            content = base64.b64decode(encoded)
        except (binascii.Error, ValueError) as exc:
            raise ImageGenerationError("The image data was corrupted.") from exc
        return {
            "content": content,
            "content_type": "image/png",
            "model": payload["model"],
        }
    # Some models return a hosted URL instead of base64; fetch it server-side
    # so the browser always receives image bytes.
    url = str(item.get("url") or "")
    if url:
        try:
            image_response = httpx.get(url, timeout=90, follow_redirects=True)
            image_response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ImageGenerationError("The generated image could not be downloaded.") from exc
        content_type = image_response.headers.get("content-type", "image/png").split(";")[0].strip()
        return {
            "content": image_response.content,
            "content_type": content_type or "image/png",
            "model": payload["model"],
        }
    raise ImageGenerationError("The image service returned no image data.")
