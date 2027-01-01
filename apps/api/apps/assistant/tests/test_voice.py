"""Voice: transcription/speech fall through models; endpoints are org-scoped."""

from __future__ import annotations

import pytest
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from infrastructure.ai.audio import SpeechResult, TranscriptionResult


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return User.objects.get(pk=user.id), org


class _FakeResponse:
    def __init__(self, status_code: int, *, json_data=None, content: bytes = b""):
        self.status_code = status_code
        self._json = json_data or {}
        self.content = content

    def json(self):
        return self._json

    @property
    def text(self):
        return str(self._json)


class _FakeClient:
    """First model fails, second succeeds — for both audio endpoints."""

    calls: list[str] = []

    def __init__(self, timeout=None):
        self.timeout = timeout

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def post(self, url, headers=None, json=None):
        model = (json or {}).get("model")
        _FakeClient.calls.append(model)
        if self.calls.count(model) == 1 and "transcriptions" in url and model.endswith("bad:free"):
            return _FakeResponse(429, json_data={"error": {"message": "rate limited"}})
        if "transcriptions" in url:
            if model.endswith("bad:free"):
                return _FakeResponse(429, json_data={"error": {"message": "rate limited"}})
            return _FakeResponse(200, json_data={"text": "hello from voice"})
        if model.endswith("bad:free"):
            return _FakeResponse(503, json_data={"error": {"message": "down"}})
        return _FakeResponse(200, content=b"ID3fake-mp3-bytes")


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(
    AUDIO_TRANSCRIPTION_MODELS=["bad:free", "fish-audio/transcribe-2-pro:free"],
    AUDIO_SPEECH_MODELS=["bad:free", "fish-audio/s3-pro:free"],
    OPENAI_API_KEY="sk-or-test",
)
def test_transcription_and_speech_fall_through_to_next_model(monkeypatch) -> None:
    import infrastructure.ai.audio as audio_mod

    _FakeClient.calls = []
    monkeypatch.setattr(audio_mod.httpx, "Client", _FakeClient)

    transcribed = audio_mod.transcribe_audio(b"fake-audio", "webm")
    assert transcribed.text == "hello from voice"
    assert transcribed.model == "fish-audio/transcribe-2-pro:free"

    spoken = audio_mod.synthesize_speech("Hello there")
    assert spoken.audio.startswith(b"ID3")
    assert spoken.model == "fish-audio/s3-pro:free"


@pytest.mark.django_db
@pytest.mark.integration
def test_voice_endpoints_round_trip(monkeypatch) -> None:
    user, org = _tenant("voice-api@novixa.ai", "voice-api")
    other, other_org = _tenant("voice-other@novixa.ai", "voice-other")

    import apps.assistant.application.services as svc_mod

    def fake_transcribe(data, fmt="webm"):
        assert data == b"recorded-bytes"
        return TranscriptionResult(
            text="what is my cash position", model="fish-audio/transcribe-2-pro:free"
        )

    def fake_speak(text):
        return SpeechResult(audio=b"ID3mp3", model="fish-audio/s3-pro:free")

    import infrastructure.ai.audio as audio_mod

    monkeypatch.setattr(audio_mod, "transcribe_audio", fake_transcribe)
    monkeypatch.setattr(audio_mod, "synthesize_speech", fake_speak)
    assert svc_mod is not None

    client = APIClient()
    client.force_authenticate(user=user)
    from django.core.files.uploadedfile import SimpleUploadedFile

    response = client.post(
        "/api/v1/assistant/voice/transcribe/",
        {
            "organization_id": str(org.id),
            "audio": SimpleUploadedFile("rec.webm", b"recorded-bytes", content_type="audio/webm"),
        },
        format="multipart",
    )
    assert response.status_code == status.HTTP_200_OK, response.data
    assert response.data["text"] == "what is my cash position"
    assert response.data["model"] == "fish-audio/transcribe-2-pro:free"

    speak = client.post(
        "/api/v1/assistant/voice/speak/",
        {"organization_id": str(org.id), "text": "Hello"},
        format="json",
    )
    assert speak.status_code == status.HTTP_200_OK
    assert speak.content.startswith(b"ID3")
    assert speak["Content-Type"] == "audio/mpeg"

    # Another organization's member cannot use this org's voice quota surface.
    other_client = APIClient()
    other_client.force_authenticate(user=other)
    denied = other_client.post(
        "/api/v1/assistant/voice/transcribe/",
        {
            "organization_id": str(org.id),
            "audio": SimpleUploadedFile("rec.webm", b"recorded-bytes", content_type="audio/webm"),
        },
        format="multipart",
    )
    assert denied.status_code in {400, 403, 404}
    assert other_org.id != org.id
