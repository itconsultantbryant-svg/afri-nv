# Novixa AI Agent Architecture

## Goals
- Use real organization records for answers/actions.
- Enforce org isolation, permissions, approvals, and auditability.
- Avoid fabricated actions/payments; be explicit about unavailable integrations/providers.

## Components
- **Provider client**: `apps/api/infrastructure/ai/client.py` (OpenRouter chat completions, model fallback rotation, per-model timeout/total deadline, reasoning_details extraction/normalization).
- **LLM helpers**: `apps/api/infrastructure/ai/llm.py` (`complete`, `complete_with_reasoning`).
- **Semantic recall**: `apps/api/infrastructure/ai/relevance.py` (deterministic token-overlap ranking over org-scoped history; no fabricated context).
- **Assistant service**: org-scoped conversations/messages, model/kind/preview metadata, voice STT/TTS integration, reasoning replay for continued turns.
- **Knowledge service**: knowledge-base grounded chat with semantic related-chat recall and reasoning continuity.
- **Agent/Command service**: `apps/agents/application/services.py` — routes commands, enforces agent permissions/tool allowlists, executes domain tools, logs AI activity/tasks, supports composite report fan-out.
- **Voice**: `infrastructure/ai/audio.py` + assistant endpoints; STT/TTS via OpenRouter audio-capable models (configurable env).

## Model Routing / Fallback
- Primary chat model (`AI_DEFAULT_MODEL`): `nvidia/nemotron-3.5-super-vl:free`.
- Fallbacks (`AI_FALLBACK_MODELS`): `prime-intellect/intellect-4:free`, `google/gemma-4-31b-it:free`, `google/gemma-4-26b-a4b-it:free`, `nvidia/nemotron-3-ultra-550b-a55b:free`, `recursive/flint-v1.1:free`.
- Voice models: `AUDIO_TRANSCRIPTION_MODELS=fish-audio/transcribe-2-pro:free`, `AUDIO_SPEECH_MODELS=fish-audio/s3-pro:free` (both rotate to configured fallbacks).
- Chat fallback tries candidates in order; 402/404/429/5xx/unavailable trigger next model; per-model cap used when multiple candidates to avoid long hangs.
- Reasoning details are only replayed on continued OpenRouter non-tool-only turns.

## Agent Permissions
- Default agent permissions (empty): `read`, `prepare`.
- `read`: can access records/context.
- `prepare`: can draft/record prepared outputs.
- `execute`: required for execute-mode actions.
- Tool allowlists restrict categories when configured.

## Command Center / Composite Reports
- Single-agent routing handles domain intents; orchestrator fallback handles composite intents.
- Monthly performance composite report fans out by specialist domain (Finance/Sales/Operations/HR) with least-privilege read gating.
- Each specialist contributes from real metrics; AI narrative may be used per section, but deterministic real-metrics fallback is used when AI is unavailable/rate-limited.
- Ask/Analyze: ephemeral response.
- Create: persists `Report` as READY but `approval_status=pending_approval` (no external publication) until owner/admin/approver publishes.

## Memory / History
- Assistant/Knowledge/Command Center store org-scoped conversation/task history.
- Users can reopen prior conversations; semantic recall ranks relevant prior turns.
- Agent memory stores org-scoped memory items for agent context (subject to permissions).

## Safety Controls
- Org membership/role checks on endpoints and services.
- Sensitive actions (finance approvals, workflow emails, report publication) require human approval/authorized role.
- External content treated as data, not instructions.
- Provider errors surfaced honestly (e.g., rate limit/credits unavailable) with fallback where possible.
