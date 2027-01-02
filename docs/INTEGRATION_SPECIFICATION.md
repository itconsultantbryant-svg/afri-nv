# Novixa Integration Specification

## Principles
- Real provider integrations only; no simulated success.
- When credentials/capabilities are missing, return explicit unavailable/pending states.
- Store tokens/secrets securely in configuration/DB as designed; never expose secrets in API responses.

## AI (OpenRouter)
- Used for chat completions and audio (STT/TTS).
- Env: `OPENROUTER_API_KEY`, `AI_DEFAULT_MODEL`, `AI_FALLBACK_MODELS`, `AUDIO_TRANSCRIPTION_MODELS`, `AUDIO_SPEECH_MODELS`.
- Behavior: timeout-bounded calls, model fallback on unavailable/rate-limit/provider errors; honest 429/credit errors surfaced.
- Voice: STT/TTS endpoints call OpenRouter audio-capable models; if provider credits/capability missing, returns honest error.

## Payments (Winlib)
- USD billing only. 30-day trial; annual = 10x monthly; 7-day grace.
- OpenAPI supports one-off collections (MTN/Orange/Stripe). No stored-card/off-session recurring endpoint.
- Mobile money “auto-charge” is implemented as real `RENEWAL` intent initiation when due; confirmation arrives via webhook/status polling. Pending/grace states are explicit.
- Trials do not require card; users may add/change/cancel payment method.

## Meta (Facebook/Instagram/WhatsApp)
- Supports per-org connection model for Facebook Page / Instagram Business / WhatsApp Business number.
- Live posting/insights require Meta app credentials, redirect URI, permissions/App Review, and live mode.
- Without configuration, endpoints/UI must report unavailable/not connected (no fake metrics).

## Google
- OAuth connection flow exists for supported Google integrations.
- Production use requires OAuth consent verification/configuration; testing mode limitations are external.

## Communications (Email/SMS)
- Inbound ingestion plumbing: channel provider config + secret-protected webhook (`/communications/channels/{id}/inbound/`).
- Accepts real inbound payloads (email/sms/webhook source) and stores message + admin notifications.
- Rejects unconfigured channels or invalid secrets.
- Outbound provider adapters require real provider credentials/config; not faked.

## Observability
- Sentry supported via env/DSN configuration; no events until configured.
