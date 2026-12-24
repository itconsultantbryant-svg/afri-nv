"""Cron endpoint tests."""

from __future__ import annotations

import pytest
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.core.application import cron as cron_module


@pytest.mark.django_db
@pytest.mark.integration
@override_settings(CRON_SECRET="test-cron-secret")
def test_cron_requires_bearer_secret() -> None:
    client = APIClient()
    unauthenticated = client.get("/api/v1/internal/cron/")
    assert unauthenticated.status_code == status.HTTP_401_UNAUTHORIZED

    wrong = client.get("/api/v1/internal/cron/", HTTP_AUTHORIZATION="Bearer wrong-secret")
    assert wrong.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
@pytest.mark.integration
@override_settings(CRON_SECRET="")
def test_cron_closed_when_secret_not_configured() -> None:
    client = APIClient()
    response = client.get("/api/v1/internal/cron/", HTTP_AUTHORIZATION="Bearer anything")
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE


@pytest.mark.django_db
@pytest.mark.integration
@override_settings(CRON_SECRET="test-cron-secret")
def test_cron_runs_jobs_and_isolates_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def ok_job() -> dict:
        calls.append("ok")
        return {"count": 2}

    def broken_job() -> dict:
        calls.append("broken")
        raise RuntimeError("boom")

    monkeypatch.setattr(
        cron_module,
        "JOBS",
        (("ok_job", ok_job), ("broken_job", broken_job)),
    )
    client = APIClient()
    response = client.get("/api/v1/internal/cron/", HTTP_AUTHORIZATION="Bearer test-cron-secret")
    assert response.status_code == status.HTTP_200_OK
    assert calls == ["ok", "broken"]
    jobs = response.data["jobs"]
    assert jobs["ok_job"]["ok"] is True
    assert jobs["ok_job"]["result"] == {"count": 2}
    assert jobs["broken_job"]["ok"] is False
    assert "boom" in jobs["broken_job"]["error"]

    only = client.post(
        "/api/v1/internal/cron/?job=ok_job",
        HTTP_AUTHORIZATION="Bearer test-cron-secret",
    )
    assert only.status_code == status.HTTP_200_OK
    assert list(only.data["jobs"].keys()) == ["ok_job"]
