"""Phone-side migration runner — applies db/changelog/vNNN/*.sql in order, tracked by PRAGMA user_version.

Liquibase (Java) cannot run on Android, so the engine applies the SAME SQL files Liquibase uses in dev/CI.
Standard library only. Usage from the engine:   conn = open_db("/data/data/<app>/files/bonds.db")

Rules (design/db/physical/P0 §7, P5 §3, P6):
  * SQLite >= 3.37 required (STRICT tables) — refuse otherwise.
  * application_id must be 'DKBT' (or 0 for a brand-new file) — refuse a foreign file.
  * user_version newer than this app knows — refuse (never downgrade).
  * each version is applied in ONE transaction (BEGIN IMMEDIATE … COMMIT); any error rolls it back.
  * *_notx.sql files (create-time PRAGMAs) run outside the transaction, only on a brand-new file.
"""
import glob, os, sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CHANGELOG = os.path.join(HERE, "..", "changelog")
APP_ID = 1145848404          # 0x444B4254 'DKBT'
MIN_SQLITE = (3, 37, 0)

class MigrationError(RuntimeError):
    pass

def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()

def versions(changelog=CHANGELOG):
    return sorted(int(os.path.basename(d)[1:]) for d in glob.glob(os.path.join(changelog, "v[0-9][0-9][0-9]")))

def migrate(conn, changelog=CHANGELOG):
    """Bring an open connection up to the latest schema version. Returns (from_version, to_version)."""
    if sqlite3.sqlite_version_info < MIN_SQLITE:
        raise MigrationError(f"SQLite {sqlite3.sqlite_version} is too old; 3.37.0 or newer is required")
    conn.isolation_level = None                       # we control transactions ourselves
    app_id = conn.execute("PRAGMA application_id").fetchone()[0]
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    is_new = app_id == 0 and current == 0 and conn.execute("SELECT count(*) FROM sqlite_schema").fetchone()[0] == 0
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
        for f in files:
            if f.endswith("_notx.sql") and is_new:
                conn.executescript(_read(f))
        body = "\n".join(_read(f) for f in files if not f.endswith("_notx.sql"))
        try:
            conn.executescript("BEGIN IMMEDIATE;\n" + body + "\nCOMMIT;")
        except sqlite3.Error as e:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise MigrationError(f"migration to v{v} failed and was rolled back: {e}") from e
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        if current != v:
            raise MigrationError(f"v{v} did not set user_version")
        is_new = False
    return start, current

def connection_pragmas(conn, changelog=CHANGELOG):
    conn.executescript(_read(os.path.join(changelog, "connection_pragmas.sql")))

def open_db(path, changelog=CHANGELOG):
    """Open (or create) bonds.db: migrate, then apply the every-connection settings and startup checks."""
    conn = sqlite3.connect(path)
    try:
        migrate(conn, changelog)
        connection_pragmas(conn, changelog)
        if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise MigrationError("database file is damaged; restore from the Google Drive backup")
        if conn.execute("PRAGMA foreign_key_check").fetchall():
            raise MigrationError("database links are broken; restore from the Google Drive backup")
    except BaseException:
        conn.close()                    # never leave a refused file open
        raise
    return conn
