"""invented_bonds.py <folder>: the bonds of the measuring, all invented, and the files of a newer TEST app for the proof.

bonds-12.db and bonds-100.db: so many watched bonds and one open alert, made by the engine's own code.
newer/: bonds.db, bonds.db-wal, bonds.db-shm and bonds.before-v8.db as an app with database 8 leaves them when it is stopped.
Our base knows database 7. The two small files are not empty, so a program that opens bonds.db changes them."""

import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/backend/tests"))

SIZES = (12, 100)
NEWER = 8


def newer(folder, source):
    """Copied while a writer has it open, so the last change stands only in bonds.db-wal."""
    folder.mkdir()
    shutil.copyfile(source, folder / "bonds.before-v8.db")
    work = folder.with_name("work")
    work.mkdir()
    shutil.copyfile(source, work / "bonds.db")
    conn = sqlite3.connect(work / "bonds.db", isolation_level=None)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("CREATE TABLE only_in_version_8 (id INTEGER PRIMARY KEY, said TEXT)")
    conn.execute(f"PRAGMA user_version = {NEWER}")
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.execute("INSERT INTO only_in_version_8 (said) VALUES ('this line stands only in the -wal')")
    for end in ("", "-wal", "-shm"):
        shutil.copyfile(work / f"bonds.db{end}", folder / f"bonds.db{end}")
    conn.close()


def main(folder):
    import phone_data

    folder.mkdir(parents=True, exist_ok=True)
    for size in SIZES:
        print(f"{size} bonds: {phone_data.make(folder, size)}")
    newer(folder / "newer", folder / "bonds-12.db")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
