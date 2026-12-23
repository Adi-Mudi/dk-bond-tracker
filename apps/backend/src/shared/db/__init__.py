"""The database file: brought up to date before the port opens, and checked by getHealth (design D8-3, S10-L3-5.2).

`migrate` is tools/db-changelog/migrate.py, the one runner the locked database design names. The build copies it and
db/on-device next to main.py; on a computer apps/backend/run_dev.py puts it on the path."""

import os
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
        self.copy_before_upgrade()
        migrate.open_db(str(self.file), str(self.changelog)).close()

    def copy_before_upgrade(self) -> None:
        if not self.file.is_file():
            return
        copy = self.file.with_name(f"{self.file.stem}.before-v{self.schema_version}.db")
        part = copy.with_suffix(".part")
        try:
            with closing(sqlite3.connect(f"{self.file.absolute().as_uri()}?mode=rw", uri=True)) as source:
                owner = source.execute("PRAGMA application_id").fetchone()[0]
                version = source.execute("PRAGMA user_version").fetchone()[0]
                if owner != migrate.APP_ID or not 0 < version < self.schema_version:
                    return
                part.unlink(missing_ok=True)
                part.touch(mode=0o600)
                with closing(sqlite3.connect(part)) as target:
                    source.backup(target)
                    if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                        raise migrate.MigrationError(migrate.DAMAGED)
            os.replace(part, copy)
        except sqlite3.DatabaseError as e:
            raise migrate.MigrationError(f"no safety copy before the upgrade ({e})") from e
        finally:
            part.unlink(missing_ok=True)

    def connect(self, read_only: bool = False) -> sqlite3.Connection:
        """The only way to the file: it must exist, and every connection gets the settings of connection_pragmas.sql."""
        conn = sqlite3.connect(f"{self.file.absolute().as_uri()}?mode=rw", uri=True, isolation_level=None)
        try:
            migrate.connection_pragmas(conn, str(self.changelog))
            if read_only:
                conn.execute("PRAGMA query_only = ON")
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
