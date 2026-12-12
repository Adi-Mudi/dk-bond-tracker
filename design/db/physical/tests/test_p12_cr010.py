"""CR-010 (2026-12-13): the schema supports the watchlist expiry job (WL-X7, ST-X5; DBC-H2 approval flow).
A job_run row can record a watchlistExpiry run once per date; the sweep deletes only watching-only entries
(position, entry and its log) — a moved entry and its holding stay protected (B6, B11, DBC-23).

Run:  python3 -m unittest design/db/physical/tests/test_p12_cr010.py   (from the worktree root)
"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import Base, uid  # noqa: E402


class WatchlistExpiry(Base):
    def job(self, tag, jtype, day):
        self.c.execute("INSERT INTO job_run(id, job_type, run_on, started_at) VALUES (?, ?, ?, 1)", (uid(tag), jtype, day))

    def sweep(self, ptag):
        """The engine's delete order for one expired watching-only entry (the same path as the guarded Remove)."""
        x = self.c.execute
        x("DELETE FROM change_log WHERE bond_position_id = ?", (uid(ptag),))
        x("DELETE FROM watchlist_entry WHERE bond_position_id = ?", (uid(ptag),))
        x("DELETE FROM bond_position WHERE id = ?", (uid(ptag),))

    def log(self, tag, ptag):
        self.c.execute("INSERT INTO change_log(id, bond_position_id, action_code, actor, logged_at) VALUES (?, ?, 'saved', 'user', ?)",
                       (uid(tag), uid(ptag), sum(map(ord, tag))))

    def test_job_type_allowed_once_per_date(self):
        self.job("J1", "watchlistExpiry", "2026-12-13")
        self.job("J2", "rawDataClear", "2026-12-13")
        self.refused(self.job, "J3", "watchlistExpiry", "2026-12-13")       # one run per type per date
        self.refused(self.job, "J4", "autoDelete", "2026-12-14")            # unknown job type

    def test_sweep_removes_watching_only_and_keeps_holdings(self):
        self.watch("P1", "B1"); self.log("L1", "P1")                         # watching only
        self.watch("P2", "B3"); self.log("L2", "P2"); self.move("P2")        # held
        self.job("J1", "watchlistExpiry", "2026-12-13")
        self.sweep("P1")
        self.assertEqual(self.c.execute("SELECT count(*) FROM bond_position WHERE id = ?", (uid("P1"),)).fetchone()[0], 0)
        self.assertEqual(self.c.execute("SELECT count(*) FROM change_log WHERE bond_position_id = ?", (uid("P1"),)).fetchone()[0], 0)
        self.refused(self.sweep, "P2")                                        # a held position is never swept
        self.assertEqual(self.c.execute("SELECT count(*) FROM holding").fetchone()[0], 1)

    def test_setting_range(self):
        x = self.c.execute
        x("UPDATE app_settings SET watchlist_auto_delete_days = 0")           # 0 = off
        x("UPDATE app_settings SET watchlist_auto_delete_days = 90")
        self.refused(x, "UPDATE app_settings SET watchlist_auto_delete_days = 91")
        self.assertEqual(x("SELECT watchlist_auto_delete_days FROM app_settings").fetchone()[0], 90)


if __name__ == "__main__":
    unittest.main()
