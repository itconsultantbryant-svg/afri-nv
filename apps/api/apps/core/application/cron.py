"""Scheduled background jobs invoked by Vercel Cron (or an external scheduler).

Vercel serverless functions do not run Celery workers or beat, so the periodic
jobs that used to rely on them are triggered from one authenticated endpoint.
Every job is isolated: one failure never stops the remaining jobs.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from django.utils import timezone

logger = logging.getLogger("apps.core.cron")


def _job_charge_expired_trials() -> dict[str, Any]:
    from apps.billing.infrastructure.dependencies import get_billing_service

    return get_billing_service().charge_expired_trials()


def _job_billing_renewal_reminders() -> dict[str, Any]:
    from apps.billing.infrastructure.dependencies import get_billing_service

    return get_billing_service().send_renewal_reminders()


def _job_billing_renewals() -> dict[str, Any]:
    from apps.billing.infrastructure.dependencies import get_billing_service

    return get_billing_service().renew_due_subscriptions()


def _job_meeting_reminders() -> dict[str, Any]:
    from apps.meetings.infrastructure.dependencies import get_meeting_service

    count = get_meeting_service().send_due_reminders()
    return {"sent": count}


def _job_report_schedules() -> dict[str, Any]:
    from apps.reports.infrastructure.dependencies import get_report_service

    return get_report_service().run_due_schedules()


def _job_workflow_schedules() -> dict[str, Any]:
    from apps.workflows.application.scheduler import run_due_workflows

    return run_due_workflows()


JOBS: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
    ("charge_expired_trials", _job_charge_expired_trials),
    ("billing_renewal_reminders", _job_billing_renewal_reminders),
    ("billing_renewals", _job_billing_renewals),
    ("meeting_reminders", _job_meeting_reminders),
    ("report_schedules", _job_report_schedules),
    ("workflow_schedules", _job_workflow_schedules),
)


def run_scheduled_jobs(*, only: str | None = None) -> dict[str, Any]:
    """Run every due background job and return a per-job summary."""
    started = time.monotonic()
    results: dict[str, Any] = {}
    for name, job in JOBS:
        if only and name != only:
            continue
        job_started = time.monotonic()
        try:
            outcome = job() or {}
            results[name] = {
                "ok": True,
                "result": outcome,
                "duration_ms": round((time.monotonic() - job_started) * 1000, 1),
            }
        except Exception as exc:  # pragma: no cover - defensive isolation
            logger.exception("cron_job_failed", extra={"job": name})
            results[name] = {
                "ok": False,
                "error": str(exc)[:500],
                "duration_ms": round((time.monotonic() - job_started) * 1000, 1),
            }
    return {
        "ran_at": timezone.now().isoformat(),
        "duration_ms": round((time.monotonic() - started) * 1000, 1),
        "jobs": results,
    }
