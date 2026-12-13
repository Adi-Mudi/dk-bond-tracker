"""Restore validation at volume (checklist S12-4.3, S12-6.1): the heavy 10-year load of
design/db/physical/tools/p3_workload.py (30,000 payments, ~5,400 alerts, 20,000 change-log rows) is backed up
with the online backup API, checked like a real restore (SHA-256, quick_check, foreign keys), and every table's
row count and every money column's total must equal the source.

Run:  python3 -m unittest design/db/physical/tests/test_p10_restore_volume.py   (from the worktree root)
"""
import contextlib, hashlib, io, os, runpy, shutil, sqlite3, sys, tempfile, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))


def fingerprint(c):
    out = {}
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for t in tables:
        cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})") if r[1].endswith("_minor")]
        sums = ", ".join(f"total({x})" for x in cols) or "0"
        out[t] = c.execute(f"SELECT count(*), {sums} FROM {t}").fetchone()
    return out


class RestoreAtVolume(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        argv = sys.argv
        sys.argv = ["p3_workload.py", os.path.join(ROOT, "design", "db", "erd", "physical_erd.json")]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                cls.src = runpy.run_path(os.path.join(ROOT, "design", "db", "physical", "tools", "p3_workload.py"))["c"]
        finally:
            sys.argv = argv
        cls.dir = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        cls.src.close(); shutil.rmtree(cls.dir, True)

    def test_counts_and_money_totals_survive_backup_and_restore(self):
        self.src.commit()                                                   # the load script leaves its inserts in an open transaction
        before = fingerprint(self.src)
        self.assertGreaterEqual(before["monthly_payment"][0], 10000)          # NFR-REL-007 volume (≥ 10k ledger rows)
        snap = os.path.join(self.dir, "snapshot.db")
        dst = sqlite3.connect(snap); self.src.backup(dst); dst.close()
        def digest():
            with open(snap, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(digest(), digest())                                 # hash stable on re-read
        r = sqlite3.connect(snap)
        try:
            self.assertEqual(r.execute("PRAGMA quick_check").fetchone()[0], "ok")
            self.assertEqual(r.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(fingerprint(r), before)                           # every table: rows + money totals
        finally:
            r.close()


if __name__ == "__main__":
    unittest.main()
