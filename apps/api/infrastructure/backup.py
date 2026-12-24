"""Real database backup and restore helpers (PostgreSQL `pg_dump`/`pg_restore`).

The API runs serverless in production, so backups are executed from a trusted
machine or CI job (see docs/RUNBOOK.md) where `pg_dump`/`pg_restore` and the
database credentials are available. The same helpers back the Django management
commands and the security service's inline trigger.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from django.conf import settings
from django.db import connections

BACKUP_PREFIX = "novixa"
DEFAULT_TIMEOUT_SECONDS = 1800
_HASH_CHUNK = 1024 * 1024


class BackupError(RuntimeError):
    """Raised when a backup or restore operation cannot be completed."""


def default_backup_dir() -> Path:
    raw = (
        os.environ.get("BACKUP_DIR")
        or getattr(settings, "BACKUP_DIR", "")
        or Path(settings.BASE_DIR) / "backups"
    )
    return Path(raw).expanduser().resolve()


def _find_binary(name: str, env_var: str) -> str:
    override = (os.environ.get(env_var) or "").strip()
    if override:
        if Path(override).exists() or shutil.which(override):
            return override
        raise BackupError(f"{env_var} points at a missing executable: {override}")
    resolved = shutil.which(name)
    if not resolved:
        raise BackupError(
            f"{name} was not found on PATH. Install the PostgreSQL client tools (or set {env_var})."
        )
    return resolved


def _database_url() -> str:
    """Resolve the PostgreSQL connection URL without printing credentials."""
    conn = connections["default"]
    engine = conn.settings_dict.get("ENGINE", "")
    if "postgresql" not in engine and "postgres" not in engine:
        raise BackupError(
            f"Database backups require PostgreSQL; current engine is {engine or 'unknown'}."
        )
    url = (os.environ.get("DATABASE_URL") or getattr(settings, "DATABASE_URL", "") or "").strip()
    if url:
        return url
    cfg = conn.settings_dict
    user = quote(unquote(str(cfg.get("USER") or "")), safe="")
    password = quote(unquote(str(cfg.get("PASSWORD") or "")), safe="")
    host = str(cfg.get("HOST") or "localhost")
    port = str(cfg.get("PORT") or "5432")
    name = quote(str(cfg.get("NAME") or ""), safe="")
    auth = f"{user}:{password}@" if user else ""
    return f"postgresql://{auth}{host}:{port}/{name}"


def _connection_args(url: str) -> tuple[str, dict[str, str]]:
    """Return (password-free URL, env overrides) so passwords stay out of argv."""
    parsed = urlsplit(url)
    env: dict[str, str] = {}
    if parsed.password is None:
        return url, env
    env["PGPASSWORD"] = unquote(parsed.password)
    username = quote(unquote(parsed.username or ""), safe="")
    host = parsed.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    netloc = host
    if username:
        netloc = f"{username}@{netloc}"
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"
    sanitized = urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))
    return sanitized, env


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_HASH_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_database_backup(
    *,
    backup_dir: Path | str | None = None,
    database_url: str | None = None,
    filename: str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Create a compressed custom-format PostgreSQL dump with a SHA-256 sidecar."""
    started = time.monotonic()
    url = database_url or _database_url()
    target_dir = Path(backup_dir).expanduser().resolve() if backup_dir else default_backup_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(target_dir, 0o700)
    except OSError:
        pass

    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    name = filename or f"{BACKUP_PREFIX}-{stamp}.dump"
    if not name.endswith(".dump"):
        name = f"{name}.dump"
    final_path = target_dir / name
    partial_path = target_dir / f".{name}.partial"

    pg_dump = _find_binary("pg_dump", "PG_DUMP_BIN")
    sanitized_url, env_override = _connection_args(url)
    command = [
        pg_dump,
        "--format=custom",
        "--compress=6",
        "--no-owner",
        "--no-acl",
        f"--file={partial_path}",
        sanitized_url,
    ]
    env = {**os.environ, **env_override}
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            check=False,
        )
    except FileNotFoundError as exc:
        partial_path.unlink(missing_ok=True)
        raise BackupError(f"Could not execute pg_dump: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        partial_path.unlink(missing_ok=True)
        raise BackupError(f"pg_dump timed out after {timeout}s.") from exc
    except OSError as exc:
        partial_path.unlink(missing_ok=True)
        raise BackupError(f"Could not execute pg_dump: {exc}") from exc

    if completed.returncode != 0:
        partial_path.unlink(missing_ok=True)
        detail = (completed.stderr or completed.stdout or "").strip()[-500:]
        raise BackupError(f"pg_dump failed (exit {completed.returncode}): {detail}")
    if not partial_path.exists() or partial_path.stat().st_size == 0:
        partial_path.unlink(missing_ok=True)
        raise BackupError("pg_dump reported success but produced an empty file.")

    with partial_path.open("rb+") as handle:
        os.fsync(handle.fileno())
    os.replace(partial_path, final_path)
    try:
        os.chmod(final_path, 0o600)
    except OSError:
        pass

    digest = sha256_file(final_path)
    size_bytes = final_path.stat().st_size
    (target_dir / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="utf-8")

    return {
        "path": str(final_path),
        "filename": name,
        "size_bytes": size_bytes,
        "sha256": digest,
        "duration_ms": round((time.monotonic() - started) * 1000, 1),
        "created_at": datetime.now(tz=UTC).isoformat(),
    }


def verify_backup_file(
    path: Path | str,
    *,
    expected_sha256: str | None = None,
    check_toc: bool = True,
) -> dict[str, Any]:
    """Validate a dump exists, matches its checksum, and is readable by pg_restore."""
    backup_path = Path(path).expanduser()
    if not backup_path.is_file():
        raise BackupError(f"Backup file not found: {backup_path}")
    size_bytes = backup_path.stat().st_size
    if size_bytes == 0:
        raise BackupError(f"Backup file is empty: {backup_path}")

    digest = sha256_file(backup_path)
    sidecar = backup_path.with_name(f"{backup_path.name}.sha256")
    if sidecar.is_file():
        recorded = sidecar.read_text(encoding="utf-8").strip().split()[0].lower()
        if recorded and recorded != digest:
            raise BackupError(
                f"Checksum mismatch for {backup_path.name}: sidecar {recorded[:12]}… "
                f"!= actual {digest[:12]}…"
            )
    if expected_sha256 and digest.lower() != expected_sha256.strip().lower():
        raise BackupError(
            f"Checksum mismatch for {backup_path.name}: expected "
            f"{expected_sha256[:12]}… got {digest[:12]}…"
        )

    toc_entries: int | None = None
    if check_toc:
        pg_restore = _find_binary("pg_restore", "PG_RESTORE_BIN")
        try:
            listed = subprocess.run(
                [pg_restore, "--list", str(backup_path)],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise BackupError(f"Could not run pg_restore --list: {exc}") from exc
        if listed.returncode != 0:
            detail = (listed.stderr or listed.stdout or "").strip()[-500:]
            raise BackupError(f"pg_restore could not read the archive: {detail}")
        toc_entries = len(
            [
                line
                for line in listed.stdout.splitlines()
                if line.strip() and not line.lstrip().startswith(";")
            ]
        )
        if toc_entries == 0:
            raise BackupError("Backup archive has no table-of-contents entries.")

    return {
        "ok": True,
        "path": str(backup_path),
        "size_bytes": size_bytes,
        "sha256": digest,
        "toc_entries": toc_entries,
    }


def restore_database_backup(
    path: Path | str,
    *,
    target_url: str | None = None,
    confirm: bool = False,
    expected_sha256: str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Restore a dump into the target database. Destructive: requires confirm=True."""
    if not confirm:
        raise BackupError(
            "Refusing to restore without confirm=True. This drops and replaces objects "
            "in the target database."
        )
    started = time.monotonic()
    verified = verify_backup_file(path, expected_sha256=expected_sha256)
    url = target_url or _database_url()
    sanitized_url, env_override = _connection_args(url)
    pg_restore = _find_binary("pg_restore", "PG_RESTORE_BIN")
    command = [
        pg_restore,
        "--clean",
        "--if-exists",
        "--no-owner",
        "--no-acl",
        "--single-transaction",
        "--exit-on-error",
        f"--dbname={sanitized_url}",
        verified["path"],
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, **env_override},
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BackupError(f"Could not execute pg_restore: {exc}") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()[-800:]
        raise BackupError(f"pg_restore failed (exit {completed.returncode}): {detail}")
    return {
        "restored": True,
        "path": verified["path"],
        "sha256": verified["sha256"],
        "size_bytes": verified["size_bytes"],
        "duration_ms": round((time.monotonic() - started) * 1000, 1),
        "restored_at": datetime.now(tz=UTC).isoformat(),
    }
