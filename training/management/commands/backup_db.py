import sqlite3
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = (
        "Copy the database to a new file with SQLite's backup function (safe while the app "
        "runs, unlike cp in WAL mode) and check the copy. Used by deploy/deploy.sh."
    )

    def add_arguments(self, parser):
        parser.add_argument("target", help="Path of the backup file to create; must not exist yet.")

    def handle(self, *args, target, **options):
        target = Path(target)
        if target.exists():
            raise CommandError(f"{target} already exists; a backup never overwrites a file.")
        target.parent.mkdir(parents=True, exist_ok=True)

        # Django's own connection, so this copies exactly the database the app uses.
        connection.ensure_connection()
        # A wrong DATABASE_PATH opens a new, empty file: refuse to back that up.
        if "django_migrations" not in connection.introspection.table_names():
            raise CommandError(
                f"The database {connection.settings_dict['NAME']} has no tables. Is DATABASE_PATH right?"
            )
        copy = sqlite3.connect(target)
        try:
            connection.connection.backup(copy)
            result = copy.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            copy.close()

        if result != "ok":
            target.unlink()
            raise CommandError(f"The backup failed its integrity check ({result}) and was deleted.")
        self.stdout.write(f"Backup written and checked: {target}")
