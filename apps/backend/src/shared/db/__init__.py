"""The database file: brought up to date before the port opens, and checked by getHealth (design D8-3, S10-L3-5.2).

`migrate` is tools/db-changelog/migrate.py, the one runner the locked database design names. The build copies it and
db/on-device next to main.py; on a computer apps/backend/run_dev.py puts it on the path."""

import sqlite3
from contextlib import closing
from pathlib import Path

import migrate

HEALTH_BUSY_MS = 1000  # the health answer must not wait 5 s for a busy file


class Database:
    def __init__(self, file: Path, changelog: Path) -> None:
        self.file = file
        self.changelog = changelog
        self.schema_version = migrate.versions(str(changelog))[-1]

    def prepare(self) -> None:
        """Creates or upgrades the file. Raises migrate.MigrationError and changes nothing when it cannot."""
        migrate.open_db(str(self.file), str(self.changelog)).close()

    def connect(self) -> sqlite3.Connection:
        """The only way to the file: it must exist, and every connection gets the settings of connection_pragmas.sql."""
        conn = sqlite3.connect(f"{self.file.absolute().as_uri()}?mode=rw", uri=True, isolation_level=None)
        try:
            migrate.connection_pragmas(conn, str(self.changelog))
        except BaseException:
            conn.close()
            raise
        return conn

    def failed_check(self) -> str | None:
        """Name of the first health check that fails, or None when the file is ready for reads and writes."""
        step = "open"
        try:
            with closing(self.connect()) as conn:
                conn.execute(f"PRAGMA busy_timeout = {HEALTH_BUSY_MS}")
                step = "schema_version"
                if conn.execute("PRAGMA user_version").fetchone()[0] != self.schema_version:
                    return step
                step = "write"
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("ROLLBACK")
        except sqlite3.Error:
            return step
        return None
