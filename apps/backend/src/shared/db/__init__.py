"""The database file: brought up to date before the port opens, and checked by getHealth (design D8-3, S10-L3-5.2).

`migrate` is tools/db-changelog/migrate.py, the one runner the locked database design names. The build copies it and
db/on-device next to main.py; on a computer apps/backend/run_dev.py puts it on the path."""

import os
import shutil
import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Literal

import migrate

UPGRADE_SPACE = 3  # times the size of the file with its write-ahead log: the copy, the write-ahead log of the rebuild and the growth
STORAGE_FULL = "phone storage is full — free some space and try again"
# How long a busy file is waited for; a save waits as connection_pragmas.sql says (time_plan in design/nfr/nfr-design.json).
READ_WAIT = "PRAGMA busy_timeout = 2000"
HEALTH_WAIT = "PRAGMA busy_timeout = 1000"
FETCH_WAIT = "PRAGMA busy_timeout = 3000"
NO_WAIT = "PRAGMA busy_timeout = 0"
WAITS = {"fetch": FETCH_WAIT, "none": NO_WAIT}
Wait = Literal["fetch", "none"]


class StorageFull(Exception):
    """The upgrade or the import was not started, and nothing was changed."""

    def __init__(self) -> None:
        super().__init__(STORAGE_FULL)


Connection = sqlite3.Connection
RowRefused = sqlite3.IntegrityError  # a rule of the database says no to one row
DatabaseFault = sqlite3.Error


def need_space(file: Path, times: int, more: int = 0) -> None:
    """Large work asks before it begins: free space of `times` the file with its write-ahead log, and `more` bytes."""
    log = file.with_name(f"{file.name}-wal")
    size = file.stat().st_size + (log.stat().st_size if log.is_file() else 0)
    if shutil.disk_usage(file.parent).free < times * size + more:
        raise StorageFull


class Database:
    def __init__(self, file: Path, changelog: Path) -> None:
        self.file = file
        self.changelog = changelog
        self.schema_version = migrate.versions(str(changelog))[-1]
        self._joined = threading.local()  # the open transaction of `together`, seen only by its own thread

    def prepare(self) -> None:
        """Creates or upgrades the file. Raises migrate.MigrationError and changes nothing when it cannot."""
        self.copy_before_upgrade()
        migrate.open_db(str(self.file), str(self.changelog)).close()

    def copy_before_upgrade(self) -> None:
        if not self.file.is_file():
            return
        copy, since = self._copy_of(self.schema_version)
        part = copy.with_suffix(".part")
        try:
            with closing(sqlite3.connect(f"{self.file.absolute().as_uri()}?mode=rw", uri=True)) as source:
                owner = source.execute("PRAGMA application_id").fetchone()[0]
                version = source.execute("PRAGMA user_version").fetchone()[0]
                if owner != migrate.APP_ID or not 0 < version < self.schema_version:
                    return
                need_space(self.file, UPGRADE_SPACE)
                part.unlink(missing_ok=True)
                part.touch(mode=0o600)
                with closing(sqlite3.connect(part)) as target:
                    source.backup(target)
                    if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                        raise migrate.MigrationError(migrate.DAMAGED)
            since.unlink(missing_ok=True)  # before the new copy: an old time may never count for it
            os.replace(part, copy)
        except sqlite3.DatabaseError as e:
            raise migrate.MigrationError(f"no safety copy before the upgrade ({e})") from e
        finally:
            part.unlink(missing_ok=True)

    def _copy_of(self, version: int) -> tuple[Path, Path]:
        """The safety copy made before that version, and the file with the time from which its 30 days count."""
        name = f"{self.file.stem}.before-v{version}"
        return self.file.with_name(f"{name}.db"), self.file.with_name(f"{name}.since")

    def safety_copies(self) -> list[tuple[Path, Path]]:
        """Every name such a copy can have; the files need not exist."""
        return [self._copy_of(version) for version in migrate.versions(str(self.changelog))[1:]]

    def connect(self, read_only: bool = False) -> sqlite3.Connection:
        """The only way to the file: it must exist, and every connection gets the settings of connection_pragmas.sql."""
        conn = sqlite3.connect(f"{self.file.absolute().as_uri()}?mode=rw", uri=True, isolation_level=None)
        try:
            migrate.connection_pragmas(conn, str(self.changelog))
            if read_only:
                conn.execute("PRAGMA query_only = ON")
                conn.execute(READ_WAIT)
        except BaseException:
            conn.close()
            raise
        return conn

    @contextmanager
    def write(self, wait: Wait | None = None) -> Iterator[sqlite3.Connection]:
        """One write transaction: everything in it is stored, or nothing. A second writer waits, at most 5 s.

        `wait` is "fetch" for the storing of a Fetch, whose owner is still waiting, and "none" for the housekeeping
        after it: a busy file is left alone, the next call does it."""
        if (joined := self._in_together()) is not None:
            yield joined
            return
        with closing(self.connect()) as conn:
            if wait:
                conn.execute(WAITS[wait])
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
                conn.execute("COMMIT")
            except BaseException:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise

    def _in_together(self) -> sqlite3.Connection | None:
        return getattr(self._joined, "conn", None)

    @contextmanager
    def together(self) -> Iterator[sqlite3.Connection]:
        """Every write and read of this thread inside it joins one transaction: all of them are stored, or none."""
        waiting: list[tuple[Callable[[], None], Callable[[], None]]] = []
        try:
            with self.write() as conn:
                self._joined.conn, self._joined.waiting = conn, waiting
                try:
                    yield conn
                finally:
                    self._joined.conn = None
        except BaseException:
            for _, undo in waiting:
                undo()
            raise
        for work, _ in waiting:
            work()

    def after_commit(self, work: Callable[[], None], undo: Callable[[], None]) -> None:
        """Does the work once the transaction of `together` is stored, or `undo` when it is not; without one, now."""
        if self._in_together() is None:
            work()
        else:
            self._joined.waiting.append((work, undo))

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        """One view of the file: every statement in it sees the same moment."""
        if (joined := self._in_together()) is not None:
            yield joined
            return
        with closing(self.connect(read_only=True)) as conn:
            conn.execute("BEGIN")
            yield conn
            conn.execute("ROLLBACK")

    def empty_log(self) -> int:
        """After a delete was committed: nothing deleted stays readable in the write-ahead log (DBC-43).

        It does not wait for a reader; the next delete does it then."""
        with closing(self.connect()) as conn:
            conn.execute(NO_WAIT)
            return int(conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0])

    def failed_check(self) -> str | None:
        """Name of the first health check that fails, or None when the file is ready for reads and writes."""
        step = "open"
        try:
            with closing(self.connect()) as conn:
                conn.execute(HEALTH_WAIT)
                step = "schema_version"
                if conn.execute("PRAGMA user_version").fetchone()[0] != self.schema_version:
                    return step
                step = "write"
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("ROLLBACK")
        except sqlite3.Error:
            return step
        return None
