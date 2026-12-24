"""Restore a Novixa PostgreSQL backup (destructive; requires --confirm)."""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.infrastructure.models import User
from apps.security.infrastructure.models import AuditLog, BackupRecord
from infrastructure.backup import BackupError, restore_database_backup


class Command(BaseCommand):
    help = "Restore a pg_dump custom-format backup into the target database."

    def add_arguments(self, parser) -> None:
        parser.add_argument("backup_file", nargs="?", default=None, help="Path to a .dump file.")
        parser.add_argument(
            "--backup-id",
            default=None,
            help="Use the file path and checksum recorded on this BackupRecord.",
        )
        parser.add_argument(
            "--target-url",
            default=None,
            help="Target PostgreSQL URL (defaults to DATABASE_URL / settings).",
        )
        parser.add_argument(
            "--confirm",
            action="store_true",
            help="Required acknowledgement that the target database will be replaced.",
        )
        parser.add_argument(
            "--actor",
            default=None,
            help="Email of the operator to record in the audit log.",
        )

    def handle(self, *args, **options) -> None:
        if not options.get("confirm"):
            raise CommandError(
                "Refusing to restore without --confirm. Stop the API/workers first and "
                "verify you are targeting the right database."
            )

        record = None
        backup_id = options.get("backup_id")
        if backup_id:
            record = BackupRecord.objects.filter(pk=backup_id).first()
            if record is None:
                raise CommandError(f"BackupRecord {backup_id} was not found.")
            path = record.location
        else:
            path = options.get("backup_file")
        if not path:
            raise CommandError("Provide a backup file path or --backup-id.")

        expected_sha = None
        if record is not None and isinstance(record.metadata, dict):
            expected_sha = record.metadata.get("sha256")

        actor = None
        actor_email = (options.get("actor") or "").strip()
        if actor_email:
            actor = User.objects.filter(email__iexact=actor_email).first()

        try:
            result = restore_database_backup(
                path,
                target_url=options.get("target_url"),
                confirm=True,
                expected_sha256=expected_sha,
            )
        except BackupError as exc:
            AuditLog.objects.create(
                action="backup.restore_failed",
                actor_id=actor.id if actor else None,
                resource_type="backup",
                resource_id=str(record.id) if record else path,
                metadata={"error": str(exc)[:500]},
            )
            raise CommandError(str(exc)) from exc

        AuditLog.objects.create(
            action="backup.restored",
            actor_id=actor.id if actor else None,
            resource_type="backup",
            resource_id=str(record.id) if record else result["path"],
            metadata={"path": result["path"], "sha256": result["sha256"]},
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Restored {result['path']} in {result['duration_ms']} ms. "
                "Run `python manage.py migrate --check` and smoke-test /api/v1/health/."
            )
        )
