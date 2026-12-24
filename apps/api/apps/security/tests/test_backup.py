"""Real backup/restore helper and service tests."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from django.core.management import call_command

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.security.infrastructure.dependencies import get_security_service
from apps.security.infrastructure.models import AuditLog, BackupRecord
from infrastructure import backup as backup_module
from infrastructure.backup import (
    BackupError,
    restore_database_backup,
    run_database_backup,
    verify_backup_file,
)

DB_URL = "postgresql://novixa_user:s3cr%40t@db.example.com:5432/novixa?sslmode=require"


@pytest.mark.unit
def test_run_database_backup_hides_password_and_writes_checksum(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["env"] = kwargs["env"]
        file_arg = next(item for item in command if item.startswith("--file="))
        partial = Path(file_arg.split("=", 1)[1])
        partial.write_bytes(b"PGDMP-fake-dump-bytes")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(backup_module, "_find_binary", lambda name, env: "pg_dump")
    monkeypatch.setattr(backup_module.subprocess, "run", fake_run)

    result = run_database_backup(
        backup_dir=tmp_path,
        database_url=DB_URL,
        filename="manual-test",
    )

    assert result["filename"] == "manual-test.dump"
    assert result["size_bytes"] == len(b"PGDMP-fake-dump-bytes")
    assert len(result["sha256"]) == 64
    assert Path(result["path"]).is_file()
    sidecar = tmp_path / "manual-test.dump.sha256"
    assert sidecar.is_file()
    assert result["sha256"] in sidecar.read_text(encoding="utf-8")

    command = captured["command"]
    assert "--format=custom" in command
    assert "--no-owner" in command
    joined = " ".join(command)
    assert "s3cr" not in joined  # password is never passed on the command line
    assert "novixa_user@db.example.com:5432" in joined
    assert captured["env"]["PGPASSWORD"] == "s3cr@t"


@pytest.mark.unit
def test_run_database_backup_failure_leaves_no_final_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(command, **kwargs):
        file_arg = next(item for item in command if item.startswith("--file="))
        Path(file_arg.split("=", 1)[1]).write_bytes(b"partial")
        return SimpleNamespace(returncode=1, stdout="", stderr="permission denied")

    monkeypatch.setattr(backup_module, "_find_binary", lambda name, env: "pg_dump")
    monkeypatch.setattr(backup_module.subprocess, "run", fake_run)

    with pytest.raises(BackupError, match="pg_dump failed"):
        run_database_backup(backup_dir=tmp_path, database_url=DB_URL, filename="broken")
    assert not (tmp_path / "broken.dump").exists()
    assert not (tmp_path / ".broken.dump.partial").exists()


@pytest.mark.unit
def test_verify_backup_file_checks_checksum_and_toc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dump = tmp_path / "ok.dump"
    dump.write_bytes(b"PGDMP-archive-content")
    digest = backup_module.sha256_file(dump)
    (tmp_path / "ok.dump.sha256").write_text(f"{digest}  ok.dump\n", encoding="utf-8")

    def fake_run(command, **kwargs):
        assert command[-1] == str(dump)
        return SimpleNamespace(
            returncode=0,
            stdout="; archive\n1; 0 TABLE public accounts_user\n2; 0 TABLE public finance_account\n",
            stderr="",
        )

    monkeypatch.setattr(backup_module, "_find_binary", lambda name, env: "pg_restore")
    monkeypatch.setattr(backup_module.subprocess, "run", fake_run)

    result = verify_backup_file(dump)
    assert result["ok"] is True
    assert result["toc_entries"] == 2
    assert result["sha256"] == digest

    with pytest.raises(BackupError, match="Checksum mismatch"):
        verify_backup_file(dump, expected_sha256="0" * 64)

    # Tampered file with an unchanged sidecar is rejected.
    dump.write_bytes(b"tampered")
    with pytest.raises(BackupError, match="Checksum mismatch"):
        verify_backup_file(dump)


@pytest.mark.unit
def test_restore_requires_confirmation_and_uses_safe_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dump = tmp_path / "restore.dump"
    dump.write_bytes(b"PGDMP-archive-content")
    with pytest.raises(BackupError, match="confirm=True"):
        restore_database_backup(dump)

    captured: dict = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["env"] = kwargs["env"]
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(
        backup_module,
        "verify_backup_file",
        lambda path, expected_sha256=None: {
            "ok": True,
            "path": str(path),
            "sha256": "a" * 64,
            "size_bytes": 20,
            "toc_entries": 2,
        },
    )
    monkeypatch.setattr(backup_module, "_find_binary", lambda name, env: "pg_restore")
    monkeypatch.setattr(backup_module.subprocess, "run", fake_run)

    result = restore_database_backup(
        dump, target_url=DB_URL, confirm=True, expected_sha256="a" * 64
    )
    assert result["restored"] is True
    command = captured["command"]
    assert "--clean" in command
    assert "--if-exists" in command
    assert "--single-transaction" in command
    assert "--exit-on-error" in command
    assert any(item.startswith("--dbname=") for item in command)
    assert "s3cr" not in " ".join(command)
    assert captured["env"]["PGPASSWORD"] == "s3cr@t"


@pytest.mark.django_db
@pytest.mark.unit
def test_service_records_real_failure_and_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="backup@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Backup Org", slug="backup-org")
    )
    assert org.id  # org creation also proves membership repository is wired
    service = get_security_service()
    record = BackupRecord.objects.create(status="queued", triggered_by_id=user.id)

    monkeypatch.setattr(
        backup_module,
        "run_database_backup",
        lambda: (_ for _ in ()).throw(BackupError("pg_dump not installed")),
    )
    failed = service.complete_backup(str(record.id))
    record.refresh_from_db()
    assert failed["status"] == "failed"
    assert record.status == "failed"
    assert record.location == ""
    assert "pg_dump not installed" in record.metadata["error"]

    target = tmp_path / "novixa-test.dump"
    target.write_bytes(b"dump")
    monkeypatch.setattr(
        backup_module,
        "run_database_backup",
        lambda: {
            "path": str(target),
            "filename": "novixa-test.dump",
            "size_bytes": 4,
            "sha256": "b" * 64,
            "duration_ms": 12.5,
            "created_at": "2026-01-01T00:00:00+00:00",
        },
    )
    ok = service.complete_backup(str(record.id))
    record.refresh_from_db()
    assert ok["status"] == "completed"
    assert record.status == "completed"
    assert record.location == str(target)
    assert record.metadata["sha256"] == "b" * 64
    assert record.completed_at is not None


@pytest.mark.django_db
@pytest.mark.unit
def test_backup_management_command_records_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="ops@novixa.ai", password="securepass123")
    )
    target = tmp_path / "cli.dump"
    target.write_bytes(b"dump-data")
    monkeypatch.setattr(
        "apps.security.management.commands.backup_database.run_database_backup",
        lambda backup_dir=None: {
            "path": str(target),
            "filename": "cli.dump",
            "size_bytes": 9,
            "sha256": "c" * 64,
            "duration_ms": 5.0,
            "created_at": "2026-01-01T00:00:00+00:00",
        },
    )
    call_command("backup_database", output_dir=str(tmp_path), triggered_by="ops@novixa.ai")

    record = BackupRecord.objects.get(status="completed")
    assert record.location == str(target)
    assert record.triggered_by_id == user.id
    assert record.metadata["sha256"] == "c" * 64
    assert AuditLog.objects.filter(action="backup.completed").exists()

    # Verify command reads the recorded checksum and validates the file.
    def fake_verify(path, expected_sha256=None, check_toc=True):
        assert path == str(target)
        assert expected_sha256 == "c" * 64
        return {
            "ok": True,
            "path": str(target),
            "size_bytes": 9,
            "sha256": "c" * 64,
            "toc_entries": 1,
        }

    monkeypatch.setattr(
        "apps.security.management.commands.verify_backup.verify_backup_file",
        fake_verify,
    )
    call_command("verify_backup", backup_id=str(record.id))


def test_restore_command_requires_confirm() -> None:
    with pytest.raises(Exception, match="--confirm"):
        call_command("restore_database", "some.dump")
