"""OpenRouter audio services: speech-to-text and text-to-speech.

Models are tried in configured order; when one is unavailable (rate-limited,
down, or needs credits), the next model is attempted automatically. Only
when every configured model fails is an ``AudioProviderError`` raised.
"""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass

import httpx
from django.conf import settings

from infrastructure.ai.client import OPENROUTER_BASE_URL, resolve_chat_config

logger = logging.getLogger("infrastructure.ai")


class AudioProviderError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class TranscriptionResult:
    text: str
    model: str


@dataclass(frozen=True, slots=True)
class SpeechResult:
    audio: bytes
    model: str
    content_type: str = "audio/mpeg"


def _base_url() -> str:
    config = resolve_chat_config()
    return (config.base_url or OPENROUTER_BASE_URL).rstrip("/")


def _headers() -> dict[str, str]:
    config = resolve_chat_config()
    if not config.api_key:
        raise AudioProviderError("No AI provider API key is configured (OPENAI_API_KEY).")
    frontend = getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000"
    return {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": frontend,
        "X-Title": "Novixa",
    }


def _timeout() -> float:
    return float(getattr(settings, "AUDIO_REQUEST_TIMEOUT", 25) or 25)


def transcription_models() -> list[str]:
    configured = [
        str(m).strip() for m in (getattr(settings, "AUDIO_TRANSCRIPTION_MODELS", []) or [])
    ]
    return [m for m in configured if m] or ["fish-audio/transcribe-2-pro:free"]


def speech_models() -> list[str]:
    configured = [str(m).strip() for m in (getattr(settings, "AUDIO_SPEECH_MODELS", []) or [])]
    return [m for m in configured if m] or ["fish-audio/s3-pro:free"]


def _error_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
        error = payload.get("error") or {}
        if isinstance(error, dict):
            return str(error.get("message") or error)[:300]
        return str(error)[:300]
    except Exception:
        return response.text[:300]


def transcribe_audio(data: bytes, audio_format: str = "webm") -> TranscriptionResult:
    """Transcribe audio bytes to text, falling through models on failure."""
    fmt = (audio_format or "webm").lower().strip(" .") or "webm"
    # OpenRouter expects a bare container name (wav/mp3/webm/m4a/flac/...).
    fmt = fmt.split(";")[0].strip()
    if fmt == "mpeg":
        fmt = "mp3"
    if fmt == "x-m4a":
        fmt = "m4a"
    encoded = base64.b64encode(data).decode("ascii")
    last_error: Exception | None = None
    for model in transcription_models():
        try:
            with httpx.Client(timeout=_timeout()) as client:
                response = client.post(
                    f"{_base_url()}/audio/transcriptions",
                    headers=_headers(),
                    json={
                        "model": model,
                        "input_audio": {"data": encoded, "format": fmt},
                    },
                )
        except Exception as exc:  # network/timeout: try the next model
            last_error = exc
            logger.warning("audio_transcription_failed model=%s error=%s", model, str(exc)[:200])
            continue
        if response.status_code == 200:
            try:
                text = str(response.json().get("text") or "").strip()
            except Exception as exc:
                last_error = exc
                continue
            if text:
                return TranscriptionResult(text=text, model=model)
            last_error = AudioProviderError(f"{model} returned an empty transcript.")
            continue
        detail = _error_detail(response)
        logger.warning(
            "audio_transcription_unavailable model=%s status=%s detail=%s",
            model,
            response.status_code,
            detail[:200],
        )
        last_error = AudioProviderError(
            f"Transcription model {model} unavailable ({response.status_code}): {detail}",
            status_code=response.status_code,
        )
    if isinstance(last_error, AudioProviderError):
        raise last_error
    raise AudioProviderError(f"Speech-to-text is unavailable right now. {last_error or ''}".strip())


def synthesize_speech(text: str, *, response_format: str = "mp3") -> SpeechResult:
    """Synthesize speech audio for ``text``, falling through models on failure."""
    clean = (text or "").strip()
    if not clean:
        raise AudioProviderError("Nothing to speak.")
    last_error: Exception | None = None
    for model in speech_models():
        try:
            with httpx.Client(timeout=_timeout()) as client:
                response = client.post(
                    f"{_base_url()}/audio/speech",
                    headers=_headers(),
                    json={
                        "model": model,
                        "input": clean[:4000],
                        "response_format": response_format,
                    },
                )
        except Exception as exc:
            last_error = exc
            logger.warning("audio_speech_failed model=%s error=%s", model, str(exc)[:200])
            continue
        if response.status_code == 200 and response.content:
            body = response.content
            # Errors return JSON even on some 200s from gateways; real audio
            # starts with an ID3 tag or an MPEG frame sync.
            if (
                body[:3] == b"ID3"
                or body[:2] in {b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"}
                or response_format != "mp3"
            ):
                return SpeechResult(audio=body, model=model)
            last_error = AudioProviderError(f"{model} returned a non-audio response.")
            continue
        detail = _error_detail(response)
        logger.warning(
            "audio_speech_unavailable model=%s status=%s detail=%s",
            model,
            response.status_code,
            detail[:200],
        )
        last_error = AudioProviderError(
            f"Speech model {model} unavailable ({response.status_code}): {detail}",
            status_code=response.status_code,
        )
    if isinstance(last_error, AudioProviderError):
        raise last_error
    raise AudioProviderError(f"Text-to-speech is unavailable right now. {last_error or ''}".strip())
