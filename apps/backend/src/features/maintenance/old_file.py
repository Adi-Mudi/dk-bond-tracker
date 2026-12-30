"""The file of the old app: it is only read, until the import is stored; then its Google keys leave it for good."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

SIDE_FILES = ("", "-wal", "-shm", "-journal")
Row = dict[str, object]


def is_old(path: Path) -> bool:
    """The old app's file: no application id of ours and the old tables (legacy import §1)."""
    if not path.exists():
        return False
    with closing(sqlite3.connect(f"{path.absolute().as_uri()}?mode=ro", uri=True)) as c:
        try:
            if c.execute("PRAGMA application_id").fetchone()[0] != 0:
                return False
            names = "SELECT count(*) FROM sqlite_master WHERE name IN ('bonds', 'payment_ledger')"
            return bool(c.execute(names).fetchone()[0] == 2)
        except sqlite3.DatabaseError:
            return False


def remove(path: Path) -> None:
    for side in SIDE_FILES:
        Path(str(path) + side).unlink(missing_ok=True)


@contextmanager
def opened(path: Path) -> Iterator[sqlite3.Connection]:
    with closing(sqlite3.connect(f"{path.absolute().as_uri()}?mode=ro", uri=True)) as old:
        old.row_factory = sqlite3.Row
        yield old


def finish_log(path: Path) -> None:
    """The write-ahead log of the old file goes into it before it gets its new name."""
    with closing(sqlite3.connect(path)) as c:
        c.execute("PRAGMA wal_checkpoint(TRUNCATE)")


def facts(old: sqlite3.Connection) -> list[Row]:
    return [dict(row) for row in old.execute("SELECT * FROM bond_master")]


def paid(old: sqlite3.Connection) -> list[Row]:
    asked = "SELECT id, bond_id, month, amount, tds_applied FROM payment_ledger WHERE paid = 1 ORDER BY bond_id, month"
    return [dict(row) for row in old.execute(asked)]


def goals(old: sqlite3.Connection) -> list[Row]:
    return [dict(row) for row in old.execute("SELECT * FROM financial_goals ORDER BY id")]


def bonds(old: sqlite3.Connection) -> list[Row]:
    return [dict(row) for row in old.execute("SELECT * FROM bonds")]


def remove_google_keys(kept: Path) -> None:
    """Step 6: every old Google key leaves legacy-bonds.db, the empty ones too, with secure delete (XC-3)."""
    with closing(sqlite3.connect(kept, isolation_level=None)) as c:
        if (
            c.execute("SELECT count(*) FROM sqlite_master WHERE name = 'alert_prefs'").fetchone()[0]
            and c.execute(r"SELECT count(*) FROM alert_prefs WHERE key LIKE 'gmail\_%' ESCAPE '\'").fetchone()[0]
        ):
            c.execute("PRAGMA secure_delete = ON")
            c.execute(r"DELETE FROM alert_prefs WHERE key LIKE 'gmail\_%' ESCAPE '\'")
            c.execute("VACUUM")
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
