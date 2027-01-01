import contextlib
import io
import os
import re
import runpy
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import ROOT, Base, uid  # noqa: E402
import migrate  # noqa: E402

TRACES = "NFR-FLX-001"
CYCLES = ("monthly", "quarterly", "halfYearly", "annual", "atMaturity")
HEAVY = os.path.join(ROOT, "tools", "db-physical", "p3_workload.py")


def names(c):
    return sorted(r[0] for r in c.execute("SELECT name FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"))


def content(c):
    return {t: sorted(map(repr, c.execute(f"SELECT * FROM {t}"))) for t in names(c) if t != "data_source"}


class PaymentCycles(Base):
    def test_each_cycle_is_stored_and_another_word_is_refused(self):
        for cycle in CYCLES:
            self.c.execute("UPDATE bond_instrument SET payout_cycle = ? WHERE id = ?", (cycle, uid("B1")))
        self.refused(self.c.execute, "UPDATE bond_instrument SET payout_cycle = 'weekly' WHERE id = ?", (uid("B1"),))

    def test_a_raw_copy_takes_the_same_cycles(self):
        self.c.execute("INSERT INTO fetch_run(id, started_at, trigger_code) VALUES (?, 1, 'isinEntry')", (uid("F"),))
        add = ("INSERT INTO source_snapshot(fetch_run_id, bond_instrument_id, data_source_id, fetch_outcome, fetched_at, payout_cycle)"
               " SELECT ?, ?, id, 'ok', 1, ? FROM data_source WHERE source_code = ?")
        for cycle, source in zip(CYCLES, ("indiabondinfo", "nsdl", "cdsl", "nse", "bse")):
            self.c.execute(add, (uid("F"), uid("B1"), cycle, source))
        self.refused(self.c.execute, add, (uid("F"), uid("B1"), "weekly", "rbi"))


class Upgrade(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.old = os.path.join(self.dir, "old")
        shutil.copytree(os.path.join(ROOT, "db", "on-device"), self.old, ignore=shutil.ignore_patterns("v002", "v003", "v004", "v005", "v006", "v007", "v008"))
        self.next = os.path.join(self.dir, "next")
        shutil.copytree(os.path.join(ROOT, "db", "on-device"), self.next, ignore=shutil.ignore_patterns("v003", "v004", "v005", "v006", "v007", "v008"))

    def heavy_version_1(self):
        argv, sys.argv = sys.argv, ["p3_workload.py", os.path.join(ROOT, "design", "db", "erd", "physical_erd.json")]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                heavy = runpy.run_path(HEAVY)["c"]
        finally:
            sys.argv = argv
        c = sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        self.addCleanup(heavy.close)
        migrate.migrate(c, self.old)
        triggers = [r[0] for r in c.execute("SELECT sql FROM sqlite_schema WHERE type = 'trigger'")]
        for (name,) in c.execute("SELECT name FROM sqlite_schema WHERE type = 'trigger'").fetchall():
            c.execute(f"DROP TRIGGER {name}")
        c.execute("DELETE FROM data_source")
        for table in names(c):
            columns = ", ".join(r[1] for r in c.execute(f"PRAGMA table_info({table})"))
            rows = heavy.execute(f"SELECT {columns} FROM {table}").fetchall()
            marks = ", ".join("?" * len(columns.split(", ")))
            c.executemany(f"INSERT INTO {table} ({columns}) VALUES ({marks})", rows)
        for sql in triggers:
            c.execute(sql)
        return c

    def test_ten_years_of_rows_stay_the_same(self):
        c = self.heavy_version_1()
        before = content(c)
        self.assertGreater(len(before["monthly_payment"]), 29000)
        started = time.monotonic()
        self.assertEqual(migrate.migrate(c, self.next), (1, 2))
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(content(c), before)
        self.assertEqual(c.execute("PRAGMA quick_check").fetchone()[0], "ok")
        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_an_upgraded_file_equals_a_new_file(self):
        upgraded, fresh = sqlite3.connect(":memory:"), sqlite3.connect(":memory:")
        self.addCleanup(upgraded.close)
        self.addCleanup(fresh.close)
        migrate.migrate(upgraded, self.old)
        migrate.migrate(upgraded)
        migrate.migrate(fresh)
        query = "SELECT type, name, sql FROM sqlite_schema ORDER BY type, name"
        self.assertEqual(upgraded.execute(query).fetchall(), fresh.execute(query).fetchall())

    def test_the_rebuild_copies_every_column(self):
        c = sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        migrate.migrate(c, self.old)
        with open(os.path.join(ROOT, "db", "on-device", "v002", "010_payment_cycles.sql"), encoding="utf-8") as f:
            copies = dict(re.findall(r"INSERT INTO \w+ \(([^)]+)\)\nSELECT [^;]+ FROM (\w+);", f.read()))
        self.assertEqual(sorted(copies.values()), ["bond_instrument", "source_snapshot"])
        for columns, table in copies.items():
            self.assertEqual(columns.split(", "), [r[1] for r in c.execute(f"PRAGMA table_info({table})")])


if __name__ == "__main__":
    unittest.main()
