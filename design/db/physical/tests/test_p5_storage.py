"""P5 storage/security tests — a real bonds.db FILE built with the P5 settings.

Run:  python3 -m unittest design/db/physical/tests/test_p5_storage.py   (from the worktree root)
Covers: settings applied, hardened schema still works, Remove leaves no trace in the file bytes,
backup snapshot + SHA-256 + verified restore (the checks the engine must run, written as a spec).
"""
import hashlib, os, shutil, sqlite3, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import PHYS, TOOLS, TRIG, VIEWS

PRAGMAS = os.path.join(os.path.dirname(__file__), "..", "P5_pragmas.sql")
APP_ID = 1145848404          # 'DKBT'
SCHEMA_VERSION = 1           # set by the P6 migration runner (PRAGMA user_version)

def block(name):
    text = open(PRAGMAS).read()
    part = text.split(f"-- @block {name}")[1].split("-- @block")[0]
    return [l.split("--")[0].strip() for l in part.splitlines() if l.strip().startswith("PRAGMA")]

def create(path):
    out = os.path.join(os.path.dirname(path), "tables.sql")
    subprocess.run([sys.executable, os.path.join(TOOLS, "gen_ddl.py"), PHYS, out], check=True, capture_output=True)
    c = sqlite3.connect(path)
    for p in block("ON-CREATE"): c.execute(p)
    with open(out) as a, open(VIEWS) as v, open(TRIG) as t:
        c.executescript(a.read() + v.read() + t.read())
    c.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    c.close()

def connect(path):
    c = sqlite3.connect(path)
    for p in block("EVERY-CONNECTION"): c.execute(p)
    return c

def verify_restore_candidate(path, app_schema_version=SCHEMA_VERSION, expected_sha=None):
    """Spec of the engine's restore check (DBC-44). Returns None if safe, else the reason."""
    if expected_sha and hashlib.sha256(open(path, "rb").read()).hexdigest() != expected_sha:
        return "hash mismatch"
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        if c.execute("PRAGMA application_id").fetchone()[0] != APP_ID: return "not a DK Bond Tracker database"
        if c.execute("PRAGMA user_version").fetchone()[0] > app_schema_version: return "backup is newer than this app"
        if c.execute("PRAGMA quick_check").fetchone()[0] != "ok": return "damaged"
        if c.execute("PRAGMA foreign_key_check").fetchall(): return "broken links"
    finally:
        c.close()
    return None

U = lambda t: t.ljust(26, "0")

class Storage(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "bonds.db"); create(self.path)
        self.c = connect(self.path); self.addCleanup(self.c.close)
        x = self.c.execute
        x("INSERT INTO app_settings(id, install_key) VALUES (?, ?)", (U("S"), U("I")))
        x("INSERT INTO issuer_company(id, issuer_code, company_name) VALUES (?,?,?)", (U("C"), "601U", "Tata Capital Ltd"))
        x("INSERT INTO bond_instrument(id, isin, issuer_company_id, last_fetched_at) VALUES (?,?,?,?)", (U("B"), "INE601U07238", U("C"), 1))
        self.c.commit()

    def test_settings_applied(self):
        q = lambda p: self.c.execute(f"PRAGMA {p}").fetchone()[0]
        self.assertEqual((q("foreign_keys"), q("journal_mode"), q("synchronous"), q("busy_timeout"), q("secure_delete"), q("trusted_schema")),
                         (1, "wal", 1, 5000, 1, 0))
        self.assertEqual((q("application_id"), q("auto_vacuum"), q("user_version")), (APP_ID, 2, SCHEMA_VERSION))

    def test_hardened_schema_still_works(self):   # defaults, generated column, B1 view-trigger under trusted_schema=OFF
        self.c.execute("INSERT INTO bond_position(id, bond_instrument_id, broker_name, saved_at) VALUES (?,?,?,?)", (U("P"), U("B"), "Zerodha", 1))
        self.c.execute("INSERT INTO watchlist_entry(bond_position_id) VALUES (?)", (U("P"),))
        self.assertEqual(self.c.execute("SELECT normalised_name FROM issuer_company").fetchone()[0], "TATACAPITAL")
        self.assertGreater(self.c.execute("SELECT created_at FROM bond_position").fetchone()[0], 0)

    def test_remove_leaves_no_trace_in_file(self):   # DBC-22 / DBC-43
        secret = "PRIVATE-NOTE-7731"
        self.c.execute("INSERT INTO bond_position(id, bond_instrument_id, broker_name, saved_at, source_note) VALUES (?,?,?,?,?)", (U("P"), U("B"), "Zerodha", 1, secret))
        self.c.execute("INSERT INTO watchlist_entry(bond_position_id) VALUES (?)", (U("P"),)); self.c.commit()
        self.c.execute("DELETE FROM watchlist_entry"); self.c.execute("DELETE FROM bond_position"); self.c.commit()
        self.c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        raw = open(self.path, "rb").read()
        if os.path.exists(self.path + "-wal"): raw += open(self.path + "-wal", "rb").read()
        self.assertNotIn(secret.encode(), raw)

    def test_backup_snapshot_and_verified_restore(self):   # DBC-44
        snap = os.path.join(self.dir, "snapshot.db")
        dst = sqlite3.connect(snap); self.c.backup(dst); dst.close()          # consistent copy even while in use (WAL)
        sha = hashlib.sha256(open(snap, "rb").read()).hexdigest()
        self.assertIsNone(verify_restore_candidate(snap, expected_sha=sha))
        with open(snap, "r+b") as f: f.seek(5000); f.write(b"\x00\xff")       # tampered / damaged in transit
        self.assertEqual(verify_restore_candidate(snap, expected_sha=sha), "hash mismatch")

    def test_restore_refuses_foreign_or_newer_files(self):
        other = os.path.join(self.dir, "other.db"); o = sqlite3.connect(other); o.execute("CREATE TABLE x(a)"); o.close()
        self.assertEqual(verify_restore_candidate(other), "not a DK Bond Tracker database")
        newer = os.path.join(self.dir, "newer.db"); dst = sqlite3.connect(newer); self.c.backup(dst)
        dst.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}"); dst.close()
        self.assertEqual(verify_restore_candidate(newer), "backup is newer than this app")

if __name__ == "__main__":
    unittest.main()
