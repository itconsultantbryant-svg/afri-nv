"""Verify backup file checksum and table-of-contents readability."""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.security.infrastructure.models import BackupRecord
from infrastructure.backup import BackupError, verify_backup_file


class Command(BaseCommand):
    help = "Verify a backup's SHA-256 checksum and that pg_restore can read it."

    def add_arguments(self, parser) -> None:
        parser.add_argument("backup_file", nargs="?", default=None)
        parser.add_argument("--backup-id", default=None)
        parser.add_argument(
            "--latest",
            action="store_true",
            help="Verify the most recent completed BackupRecord.",
        )

    def handle(self, *args, **options) -> None:
        record = None
        path = options.get("backup_file")
        if options.get("backup_id"):
            record = BackupRecord.objects.filter(pk=options["backup_id"]).first()
            if record is None:
                raise CommandError(f"BackupRecord {options['backup_id']} was not found.")
            path = record.location
        elif options.get("latest"):
            record = (
                BackupRecord.objects.filter(status="completed").order_by("-completed_at").first()
            )
            if record is None:
                raise CommandError("No completed backups found.")
            path = record.location
        if not path:
            raise CommandError("Provide a backup file path, --backup-id, or --latest.")

        expected = None
        if record is not None and isinstance(record.metadata, dict):
            expected = record.metadata.get("sha256")
        try:
            result = verify_backup_file(path, expected_sha256=expected)
        except BackupError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Backup OK: {result['path']} ({result['size_bytes']} bytes, "
                f"sha256={result['sha256'][:12]}…, toc_entries={result['toc_entries']})"
            )
        )
