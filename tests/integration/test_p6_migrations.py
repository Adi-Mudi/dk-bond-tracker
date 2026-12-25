"""P6 migration tests — the real bonds.db creation path (tools/db-changelog/migrate.py + db/on-device).

Run:  python3 -m unittest tests/integration/test_p6_migrations.py   (from the worktree root)
"""
import os, shutil, sqlite3, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import ROOT  # also puts tools/db-changelog on sys.path
import migrate

class Migrations(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "bonds.db")

    def test_fresh_install_creates_everything(self):
        c = migrate.open_db(self.path); self.addCleanup(c.close)
        q = lambda s: c.execute(s).fetchone()[0]
        counts = {t: q(f"SELECT count(*) FROM sqlite_schema WHERE type='{t}' AND name NOT LIKE 'sqlite_%'") for t in ("table", "view", "index", "trigger")}
        self.assertEqual(counts, {"table": 17, "view": 2, "index": 24, "trigger": 62})
        self.assertEqual((q("PRAGMA user_version"), q("PRAGMA application_id"), q("PRAGMA auto_vacuum")), (2, migrate.APP_ID, 2))
        self.assertEqual((q("PRAGMA journal_mode"), q("PRAGMA foreign_keys"), q("PRAGMA secure_delete"), q("PRAGMA trusted_schema")), ("wal", 1, 1, 0))
        self.assertEqual([r[0] for r in c.execute("SELECT source_code FROM data_source ORDER BY priority_rank")],
                         ["indiabondinfo", "bondcentral", "indiabonds", "nsdl", "cdsl", "nse", "bse", "crisil", "acuite", "icra", "care", "indiaRatings", "grip", "ezbond", "goldenpi", "rbi", "sebi"])   # DS-03 merge priority (CR-024)
        self.assertEqual(q("SELECT count(*) FROM sqlite_schema WHERE name LIKE 'DATABASECHANGELOG%'"), 0)   # no Liquibase tables on the phone

    def test_reopen_is_idempotent(self):
        migrate.open_db(self.path).close()
        c = migrate.open_db(self.path); self.addCleanup(c.close)
        self.assertEqual(migrate.migrate(c), (2, 2))
        self.assertEqual(c.execute("SELECT count(*) FROM data_source").fetchone()[0], 17)

    def test_refuses_foreign_and_newer_files(self):
        o = sqlite3.connect(self.path); o.execute("CREATE TABLE x(a)"); o.commit(); o.close()
        with self.assertRaisesRegex(migrate.MigrationError, "not a DK Bond Tracker"): migrate.open_db(self.path)
        newer = os.path.join(self.dir, "newer.db"); migrate.open_db(newer).close()
        n = sqlite3.connect(newer); n.execute("PRAGMA user_version = 99"); n.close()
        with self.assertRaisesRegex(migrate.MigrationError, "newer than this app"): migrate.open_db(newer)

    def test_failed_upgrade_rolls_back(self):
        log = os.path.join(self.dir, "changelog"); shutil.copytree(os.path.join(ROOT, "db", "on-device"), log)
        migrate.open_db(self.path, log).close()
        os.makedirs(os.path.join(log, "v003"))
        with open(os.path.join(log, "v003", "010_bad.sql"), "w") as f:
            f.write("CREATE TABLE half_done (a INTEGER) STRICT;\nINSERT INTO no_such_table VALUES (1);\nPRAGMA user_version = 3;\n")
        with self.assertRaisesRegex(migrate.MigrationError, "rolled back"): migrate.open_db(self.path, log)
        c = sqlite3.connect(self.path); self.addCleanup(c.close)
        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertEqual(c.execute("SELECT count(*) FROM sqlite_schema WHERE name = 'half_done'").fetchone()[0], 0)

    def test_changelog_matches_design(self):     # drift guard: the changelog is exactly what the design generates
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "db-changelog", "build_changelog.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
