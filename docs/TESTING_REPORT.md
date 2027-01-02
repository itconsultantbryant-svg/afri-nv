# Novixa Testing Report (Rolling)

## Test Command (backend)
```bash
cd apps/api
DJANGO_SETTINGS_MODULE=config.settings.test .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider
```

## Latest Verified Results (2027-01-02 session)
- Full backend suite (earlier in session baseline): `177 passed, 55 warnings`.
- Targeted suites for shipped slices:
  - `apps/agents/tests/test_composite_report.py` + `apps/reports/tests`: `5 passed`.
  - `apps/procurement/tests`: `4 passed` (includes RFQ compare/award test).
  - `apps/communications/tests`: `5 passed` (includes inbound ingestion config/secret tests).
  - `apps/reports/tests` + `apps/finance/tests`: `10 passed` (includes FX reporting assumption test).

## Lint/Checks
- `ruff check`/`ruff format` run on touched backend apps during slices.
- Frontend typecheck/lint/build not rerun in this session (no web code changes).

## Live Smoke (production)
- API: `https://novixa-api.vercel.app` deployed and ready after migrations.
- Composite report: created pending-approval draft report with contributors; publish endpoint approved it.
- Procurement RFQ: created vendors/PR/RFQ/quotes, compare+award updated PR vendor/cost.
- Communications inbound: configured channel; wrong secret `403`; valid secret `201`; message listed.
- Finance FX rates: create/list exchange rate endpoint succeeded.

## Known External/Env Limitations
- OpenRouter STT/image may return 402 without credits; TTS configured.
- Meta/Google/Sentry require provider credentials/verification/configuration.
- Winlib has no stored-card/off-session recurring endpoint; renewal uses real mobile-money intent + pending/grace states.
