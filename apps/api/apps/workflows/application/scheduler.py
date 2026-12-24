"""Scheduled workflow triggers.

Workflows whose definition contains a `schedule` trigger node are started by
the cron endpoint once their configured interval has elapsed since the last
scheduled run.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any

from django.utils import timezone

logger = logging.getLogger("apps.workflows.scheduler")

DEFAULT_INTERVAL_SECONDS = 3600
MIN_INTERVAL_SECONDS = 60

_PRESETS = {
    "hourly": 3600,
    "daily": 86400,
    "weekly": 604800,
    "monthly": 2592000,
}
_DURATION_RE = re.compile(
    r"^(\d+(?:\.\d+)?)\s*"
    r"(s|sec|secs|second|seconds|m|min|mins|minute|minutes|"
    r"h|hr|hrs|hour|hours|d|day|days|w|week|weeks)?$"
)
_SCHEDULE_KEYS = (
    "interval_seconds",
    "interval_minutes",
    "interval",
    "every",
    "frequency",
    "cron",
    "schedule",
)


def _cron_interval_seconds(expression: str) -> int | None:
    parts = expression.strip().split()
    if len(parts) != 5:
        return None
    minute, hour, dom, month, dow = parts
    if expression.strip() == "* * * * *":
        return 60
    if minute.startswith("*/") and minute[2:].isdigit():
        return max(MIN_INTERVAL_SECONDS, int(minute[2:]) * 60)
    if minute == "0" and hour.startswith("*/") and hour[2:].isdigit():
        return max(MIN_INTERVAL_SECONDS, int(hour[2:]) * 3600)
    if minute == "0" and hour == "*" and dom == "*" and month == "*" and dow == "*":
        return 3600
    if minute.isdigit() and hour.isdigit() and dom == "*" and month == "*" and dow == "*":
        return 86400
    if minute.isdigit() and hour.isdigit() and dom.isdigit() and month == "*" and dow == "*":
        return 2592000
    return None


def _parse_interval(value: Any, key: str) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if key == "interval_seconds":
            return int(value)
        if key == "interval_minutes":
            return int(value * 60)
        # Generic numbers are minutes (matches the builder's "every N" UX).
        return int(value * 60)

    text = str(value).strip().lower()
    if not text:
        return None
    if text in _PRESETS:
        return _PRESETS[text]
    if " " in text:
        cron_seconds = _cron_interval_seconds(text)
        if cron_seconds:
            return cron_seconds

    match = _DURATION_RE.match(text)
    if not match:
        return None
    amount = float(match.group(1))
    unit = match.group(2) or ("seconds" if key == "interval_seconds" else "minutes")
    if unit.startswith("s"):
        seconds = amount
    elif unit.startswith("m"):
        seconds = amount * 60
    elif unit.startswith("h"):
        seconds = amount * 3600
    elif unit.startswith("d"):
        seconds = amount * 86400
    elif unit.startswith("w"):
        seconds = amount * 604800
    else:
        seconds = amount * 60
    return int(seconds)


def schedule_intervals(definition: dict[str, Any] | None) -> list[int]:
    """Return the configured interval (seconds) for each schedule trigger."""
    if not isinstance(definition, dict):
        return []
    nodes = definition.get("nodes") if isinstance(definition.get("nodes"), list) else []
    intervals: list[int] = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        data = node.get("data") if isinstance(node.get("data"), dict) else {}
        subtype = str(data.get("subtype") or data.get("type") or node.get("type") or "").lower()
        if subtype != "schedule":
            continue
        config = data.get("config") if isinstance(data.get("config"), dict) else {}
        merged: dict[str, Any] = {key: data[key] for key in _SCHEDULE_KEYS if key in data}
        merged.update({key: value for key, value in config.items() if value is not None})
        interval: int | None = None
        for key in _SCHEDULE_KEYS:
            if key in merged:
                interval = _parse_interval(merged[key], key)
                if interval:
                    break
        if interval is None:
            interval = DEFAULT_INTERVAL_SECONDS
        intervals.append(max(MIN_INTERVAL_SECONDS, interval))

    if not intervals:
        legacy = definition.get("schedule")
        if isinstance(legacy, dict):
            for key in _SCHEDULE_KEYS:
                if key in legacy:
                    parsed = _parse_interval(legacy[key], key)
                    if parsed:
                        intervals.append(max(MIN_INTERVAL_SECONDS, parsed))
                        break
        elif isinstance(legacy, str) and legacy.strip():
            parsed = _parse_interval(legacy, "schedule")
            if parsed:
                intervals.append(max(MIN_INTERVAL_SECONDS, parsed))
    return intervals


def is_due(
    last_run_at: datetime | None, interval_seconds: int, now: datetime | None = None
) -> bool:
    if last_run_at is None:
        return True
    now = now or timezone.now()
    # Cron fires hourly; allow a small slack so a 1-hour workflow is not
    # skipped to the next tick because of a few seconds of drift.
    slack = min(300, interval_seconds // 10)
    elapsed = (now - last_run_at).total_seconds()
    return elapsed >= max(0, interval_seconds - slack)


def run_due_workflows(*, limit: int = 10) -> dict[str, int]:
    from apps.automations.infrastructure.dependencies import get_automation_service
    from apps.automations.infrastructure.models import AutomationRun
    from apps.workflows.infrastructure.models import Workflow

    now = timezone.now()
    triggered = 0
    skipped = 0
    failed = 0
    workflows = Workflow.objects.filter(status=Workflow.Status.ACTIVE).order_by("created_at")
    automation = get_automation_service()

    for workflow in workflows[:200]:
        intervals = schedule_intervals(workflow.definition or {})
        if not intervals:
            continue
        interval = min(intervals)
        last_run = (
            AutomationRun.objects.filter(workflow=workflow, input_payload__source="schedule")
            .order_by("-created_at")
            .first()
        )
        if not is_due(last_run.created_at if last_run else None, interval, now):
            skipped += 1
            continue
        if triggered + failed >= limit:
            break
        try:
            automation.trigger_scheduled(workflow.id)
            triggered += 1
        except Exception:
            logger.exception("workflow_schedule_failed", extra={"workflow_id": str(workflow.id)})
            failed += 1

    return {"triggered": triggered, "skipped": skipped, "failed": failed}
