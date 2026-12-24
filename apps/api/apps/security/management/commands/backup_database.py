"""Create a real PostgreSQL backup and record it in BackupRecord."""

from __future__ import annotations

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.infrastructure.models import User
from apps.security.infrastructure.models import AuditLog, BackupRecord
from infrastructure.backup import BackupError, run_database_backup


class Command(BaseCommand):
    help = "Create a pg_dump custom-format backup with a SHA-256 checksum sidecar."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--output-dir",
            default=None,
            help="Directory for the backup file (defaults to BACKUP_DIR / <api>/backups).",
        )
        parser.add_argument(
            "--triggered-by",
            default=None,
            help="Email of the operator to link to BackupRecord/AuditLog.",
        )
        parser.add_argument(
            "--no-record",
            action="store_true",
            help="Only write the file; do not create a BackupRecord row.",
        )

    def handle(self, *args, **options) -> None:
        actor = None
        email = (options.get("triggered_by") or "").strip()
        if email:
            actor = User.objects.filter(email__iexact=email).first()
        try:
            result = run_database_backup(backup_dir=options.get("output_dir"))
        except BackupError as exc:
            raise CommandError(str(exc)) from exc

        if not options.get("no_record"):
            BackupRecord.objects.create(
                status="completed",
                location=result["path"],
                triggered_by_id=actor.id if actor else None,
                completed_at=timezone.now(),
                metadata={
                    "source": "manage.py backup_database",
                    "filename": result["filename"],
                    "size_bytes": result["size_bytes"],
                    "sha256": result["sha256"],
                    "duration_ms": result["duration_ms"],
                },
            )
            AuditLog.objects.create(
                action="backup.completed",
                actor_id=actor.id if actor else None,
                resource_type="backup",
                resource_id=result["filename"],
                metadata={"path": result["path"], "sha256": result["sha256"]},
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Backup written: {result['path']} "
                f"({result['size_bytes']} bytes, sha256={result['sha256'][:12]}…)"
            )
        )
        if not Path(result["path"]).exists():  # pragma: no cover - defensive
            raise CommandError("Backup file disappeared after creation.")
