"""Concurrency rules on a real file database (checklist S8-7.4; P5 §2–§3, ADR-0007):
WAL lets a reader read while a writer writes; BEGIN IMMEDIATE + busy_timeout makes a second writer wait,
then fail cleanly (never half-done); a stale updated_at (optimistic concurrency token) updates 0 rows.

Run:  python3 -m unittest design/db/physical/tests/test_p9_concurrency.py   (from the worktree root)
"""
import os, shutil, sqlite3, sys, tempfile, time, unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import uid  # noqa: E402
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "db", "tools"))
import migrate  # noqa: E402  — the same migration the phone runs
PRAGMAS = open(os.path.join(ROOT, "db", "on-device", "connection_pragmas.sql"), encoding="utf-8").read()


class Concurrency(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = os.path.join(self.dir, "bonds.db")
        c = sqlite3.connect(self.path); migrate.migrate(c)
        c.executescript(PRAGMAS)
        c.execute("INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) "
                  "VALUES (?, 'Car', 500000, '2026-01-01', '2026-12-31', 'active')", (uid("G1"),)); c.commit(); c.close()

    def conn(self, timeout_ms=5000):
        c = sqlite3.connect(self.path, isolation_level=None, timeout=0)
        c.executescript(PRAGMAS); c.execute(f"PRAGMA busy_timeout = {timeout_ms}")
        self.addCleanup(c.close)
        return c

    def test_wal_reader_reads_while_writer_writes(self):
        w, r = self.conn(), self.conn()
        self.assertEqual(w.execute("PRAGMA journal_mode").fetchone()[0], "wal")
        w.execute("BEGIN IMMEDIATE")
        w.execute("UPDATE goal SET goal_name = 'Car 2' WHERE id = ?", (uid("G1"),))
        self.assertEqual(r.execute("SELECT goal_name FROM goal WHERE id = ?", (uid("G1"),)).fetchone()[0], "Car")  # old value, no wait
        w.execute("COMMIT")
        self.assertEqual(r.execute("SELECT goal_name FROM goal WHERE id = ?", (uid("G1"),)).fetchone()[0], "Car 2")

    def test_second_writer_waits_busy_timeout_then_fails_cleanly(self):
        a, b = self.conn(), self.conn(timeout_ms=200)
        a.execute("BEGIN IMMEDIATE")
        t = time.perf_counter()
        with self.assertRaises(sqlite3.OperationalError) as e:
            b.execute("BEGIN IMMEDIATE")
        self.assertIn("locked", str(e.exception))
        self.assertGreaterEqual(time.perf_counter() - t, 0.15)   # it waited for busy_timeout before failing
        a.execute("COMMIT")
        b.execute("BEGIN IMMEDIATE"); b.execute("COMMIT")          # free again once the first writer commits

    def test_stale_updated_at_updates_nothing(self):
        a, b = self.conn(), self.conn()
        seen = a.execute("SELECT updated_at FROM goal WHERE id = ?", (uid("G1"),)).fetchone()[0]
        self.assertEqual(seen, b.execute("SELECT updated_at FROM goal WHERE id = ?", (uid("G1"),)).fetchone()[0])
        time.sleep(0.005)                                          # updated_at is epoch ms
        first = a.execute("UPDATE goal SET note = 'a' WHERE id = ? AND updated_at = ?", (uid("G1"), seen))
        self.assertEqual(first.rowcount, 1)
        second = b.execute("UPDATE goal SET note = 'b' WHERE id = ? AND updated_at = ?", (uid("G1"), seen))
        self.assertEqual(second.rowcount, 0)                       # lost update refused: the engine returns 409 conflict
        self.assertEqual(b.execute("SELECT note FROM goal WHERE id = ?", (uid("G1"),)).fetchone()[0], "a")


    def test_row_version_refuses_a_stale_update_even_in_the_same_millisecond(self):
        """ADR-0008: the version number, not the timestamp, decides — no sleep, both edits may share one millisecond."""
        a, b = self.conn(), self.conn()
        v = a.execute("SELECT row_version FROM goal WHERE id = ?", (uid("G1"),)).fetchone()[0]
        self.assertEqual(v, b.execute("SELECT row_version FROM goal WHERE id = ?", (uid("G1"),)).fetchone()[0])
        self.assertEqual(a.execute("UPDATE goal SET note = 'a' WHERE id = ? AND row_version = ?", (uid("G1"), v)).rowcount, 1)
        self.assertEqual(b.execute("UPDATE goal SET note = 'b' WHERE id = ? AND row_version = ?", (uid("G1"), v)).rowcount, 0)
        self.assertEqual(a.execute("SELECT note, row_version FROM goal WHERE id = ?", (uid("G1"),)).fetchone(), ("a", v + 1))


if __name__ == "__main__":
    unittest.main()
