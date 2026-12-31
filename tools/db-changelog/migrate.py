"""Phone-side migration runner — applies db/on-device/vNNN/*.sql in order, tracked by PRAGMA user_version.

Liquibase (Java) cannot run on Android, so the engine applies the SAME SQL files Liquibase uses in dev/CI.
Standard library only. Usage from the engine:   conn = open_db("/data/data/<app>/files/bonds.db")

Rules (design/db/physical/P0 §7, P5 §3, P6, P7):
  * SQLite >= 3.37 required (STRICT tables) — refuse otherwise.
  * busy_timeout is set FIRST, before anything that needs a lock (P7).
  * a file that is not a database at all, or is damaged, is refused with MigrationError (never a raw sqlite3 error).
  * application_id must be 'DKBT' (or 0 for a brand-new file) — refuse a foreign file.
  * user_version newer than this app knows — refuse (never downgrade).
  * each version is applied in ONE transaction (BEGIN IMMEDIATE … COMMIT). BEFORE the COMMIT the runner checks that
    the version set user_version and that no link is broken (foreign_key_check); any error rolls the version back.
    foreign_keys stays OFF while a version runs, as SQLite's ALTER TABLE procedure requires; the check replaces it.
  * *_notx.sql files (create-time PRAGMAs) run outside the transaction, only on a brand-new file, and only in v001.
  * open_db() returns the connection in autocommit mode (isolation_level = None): the engine writes its own
    BEGIN IMMEDIATE … COMMIT around each unit of work.
"""
import glob, os, sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CHANGELOG = os.path.join(HERE, "..", "..", "db", "on-device")
APP_ID = 1145848404          # 0x444B4254 'DKBT'
MIN_SQLITE = (3, 37, 0)
BUSY = "PRAGMA busy_timeout = 5000"
DAMAGED = "database file is damaged; restore from the Google Drive backup"

class MigrationError(RuntimeError):
    pass

def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()

def versions(changelog=CHANGELOG):
    return sorted(int(os.path.basename(d)[1:]) for d in glob.glob(os.path.join(changelog, "v[0-9][0-9][0-9]")))

def _header(conn):
    """Read the file header values; a non-database or damaged file becomes a MigrationError."""
    try:
        app_id = conn.execute("PRAGMA application_id").fetchone()[0]
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        empty = conn.execute("SELECT count(*) FROM sqlite_schema").fetchone()[0] == 0
    except sqlite3.DatabaseError as e:
        raise MigrationError(f"{DAMAGED} ({e})") from e
    return app_id, current, empty

def _released(files):
    return "\n".join(_read(f) for f in files)

def migrate(conn, changelog=CHANGELOG):
    """Bring an open connection up to the latest schema version. Returns (from_version, to_version)."""
    if sqlite3.sqlite_version_info < MIN_SQLITE:
        raise MigrationError(f"SQLite {sqlite3.sqlite_version} is too old; 3.37.0 or newer is required")
    conn.isolation_level = None                       # we control transactions ourselves
    conn.execute(BUSY)
    app_id, current, empty = _header(conn)
    is_new = app_id == 0 and current == 0 and empty
    if not is_new and app_id != APP_ID:
        raise MigrationError("this file is not a DK Bond Tracker database")
    known = versions(changelog)
    if known and current > known[-1]:
        raise MigrationError(f"database schema v{current} is newer than this app (v{known[-1]}); update the app")
    start = current
    for v in known:
        if v <= current:
            continue
        folder = os.path.join(changelog, f"v{v:03d}")
        files = sorted(glob.glob(os.path.join(folder, "*.sql")))
        notx = [f for f in files if f.endswith("_notx.sql")]
        if notx and v != 1:
            raise MigrationError(f"v{v}: *_notx.sql (create-time settings) is allowed only in v001")
        if is_new:
            for f in notx:
                conn.executescript(_read(f))
        body = _released(f for f in files if not f.endswith("_notx.sql"))
        try:
            conn.executescript("BEGIN IMMEDIATE;\n" + body)
            if conn.execute("PRAGMA user_version").fetchone()[0] != v:
                raise MigrationError(f"v{v} did not set user_version = {v}")
            broken = conn.execute("PRAGMA foreign_key_check").fetchall()
            if broken:
                raise MigrationError(f"v{v} left {len(broken)} broken link(s), first: {broken[0]}")
            conn.execute("COMMIT")
        except (sqlite3.Error, MigrationError) as e:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise MigrationError(f"migration to v{v} failed and was rolled back: {e}") from e
        current = v
        is_new = False
    return start, current

def connection_pragmas(conn, changelog=CHANGELOG):
    conn.executescript(_read(os.path.join(changelog, "connection_pragmas.sql")))

def open_db(path, changelog=CHANGELOG):
    """Open (or create) bonds.db: migrate, then apply the every-connection settings and startup checks.
    Returns an autocommit connection (isolation_level = None) with foreign_keys ON."""
    conn = sqlite3.connect(path)
    try:
        migrate(conn, changelog)
        connection_pragmas(conn, changelog)
        if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise MigrationError(DAMAGED)
        if conn.execute("PRAGMA foreign_key_check").fetchall():
            raise MigrationError("database links are broken; restore from the Google Drive backup")
    except sqlite3.DatabaseError as e:
        conn.close()
        raise MigrationError(f"{DAMAGED} ({e})") from e
    except BaseException:
        conn.close()                    # never leave a refused file open
        raise
    return conn
