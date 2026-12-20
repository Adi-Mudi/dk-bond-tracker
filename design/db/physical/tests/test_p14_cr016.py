"""CR-016 (2026-12-20): one company, one BOUGHT bond. While nothing is bought the Watchlist takes the same ISIN once per broker;
a Move keeps only the entry that was bought and removes the other brokers' entries in the same step (B1, B18; DBC-01, DBC-10).

Run:  python3 -m unittest design/db/physical/tests/test_p14_cr016.py   (from the worktree root)
"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import Base, uid  # noqa: E402


class CompanyRule(Base):
    def log(self, tag, ptag):
        self.c.execute("INSERT INTO change_log(id, bond_position_id, action_code, actor, logged_at) VALUES (?, ?, 'saved', 'user', ?)", (uid(tag), uid(ptag), sum(map(ord, tag))))

    def blocked(self, ptag, btag, broker):
        self.refused(lambda: self.watch(ptag, btag, broker_name=broker), code="B1")

    def ids(self, table, col):
        return sorted(r[0] for r in self.c.execute(f"SELECT {col} FROM {table}"))

    def test_same_isin_other_broker_allowed(self):                             # case 2
        self.watch("P1", "B1"); self.watch("P2", "B1", broker_name="Groww"); self.watch("P3", "B1", broker_name=None)

    def test_same_isin_same_broker_refused(self):                              # case 3: case and spaces do not count
        self.watch("P1", "B1")
        self.blocked("P2", "B1", " zerodha ")
        self.watch("P3", "B1", broker_name=None)
        self.blocked("P4", "B1", "")

    def test_other_isin_same_company_refused(self):                            # case 4
        self.watch("P1", "B1")
        self.blocked("P2", "B2", "Groww")

    def test_broker_filled_later_cannot_repeat(self):
        self.watch("P1", "B1"); self.watch("P2", "B1", broker_name=None)
        q = "UPDATE bond_position SET broker_name = ? WHERE id = ?"
        self.refused(self.c.execute, q, ("ZERODHA", uid("P2")), code="B1")
        self.c.execute(q, ("Groww", uid("P2")))

    def test_move_keeps_only_the_bought_one(self):                             # cases 5, 6 and 8
        for n, b in enumerate(("Zerodha", "Groww", "Wint"), 1):
            self.watch(f"P{n}", "B1", broker_name=b); self.log(f"L{n}", f"P{n}")
        self.watch("P9", "B3"); self.log("L9", "P9")                           # another company stays
        self.move("P2")
        keep = sorted([uid("P2"), uid("P9")])
        self.assertEqual(self.ids("bond_position", "id"), keep)
        self.assertEqual(self.ids("watchlist_entry", "bond_position_id"), keep)
        self.assertEqual(self.ids("change_log", "bond_position_id"), keep)
        self.assertEqual(self.ids("holding", "bond_position_id"), [uid("P2")])
        self.assertEqual(self.c.execute("SELECT broker_name FROM bond_position WHERE id = ?", (uid("P2"),)).fetchone()[0], "Groww")
        self.refused(self.move, "P1")

    def test_refused_move_removes_nothing(self):
        self.watch("P1", "B1"); self.watch("P2", "B1", broker_name="Groww")
        self.refused(self.move, "P1", 10500001, code="B2")                     # above the company limit
        self.assertEqual(len(self.ids("bond_position", "id")), 2)

    def test_in_portfolio_refused_from_any_broker(self):                       # case 7
        self.watch("P1", "B1"); self.move("P1")
        for b in ("B1", "B2"):
            self.blocked("P2", b, "Groww")

    def test_finished_bond_frees_the_company_and_stays(self):                  # case 9
        self.watch("P1", "B1"); self.move("P1"); self.pay_row("P1", 1, "2026-02"); self.exit_("P1", 1)
        self.watch("P2", "B1", saved_at=2); self.watch("P3", "B1", broker_name="Groww", saved_at=2); self.move("P3")
        self.assertEqual(self.ids("holding", "bond_position_id"), sorted([uid("P1"), uid("P3")]))
        self.assertEqual(self.ids("bond_position", "id"), sorted([uid("P1"), uid("P3")]))


if __name__ == "__main__":
    unittest.main()
