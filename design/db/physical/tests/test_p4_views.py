"""P4 view tests — the shared derived values are correct, read-only and never depend on 'now'.

Run:  python3 -m unittest design/db/physical/tests/test_p4_views.py   (from the worktree root)
"""
import os, re, sys, sqlite3, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import Base, VIEWS, uid

class PositionState(Base):
    def state(self, ptag):
        return self.c.execute("SELECT watch_state, has_final_exit, is_active FROM v_bond_position WHERE bond_position_id = ?", (uid(ptag),)).fetchone()
    def test_lifecycle(self):
        self.watch("P1", "B1")
        self.assertEqual(self.state("P1"), ("watching", 0, 1))                    # on the watchlist: active
        self.move("P1"); self.pay_row("P1", 1, "2026-02", "maturityRedemption")
        self.assertEqual(self.state("P1"), ("holding", 0, 1))                     # held, exit only expected: active
        self.record("P1", 1, received=5041175, tds=4575, principal=5000000, ptype="maturityRedemption")
        self.assertEqual(self.state("P1"), ("holding", 1, 0))                     # recorded final exit: finished
    def test_company_columns(self):
        self.watch("P1", "B1")
        r = self.c.execute("SELECT isin, issuer_company_id, normalised_name FROM v_bond_position").fetchone()
        self.assertEqual(r, ("INE601U07238", uid("C1"), "TATACAPITAL"))

class PaymentMath(Base):
    def setUp(self):
        super().setUp(); self.watch("P1", "B1"); self.move("P1")
        self.pay_row("P1", 1, "2026-02"); self.pay_row("P1", 2, "2026-03"); self.pay_row("P1", 3, "2026-04")
    def row(self, n):
        return self.c.execute("SELECT is_paid, gross_minor, interest_minor, is_tds_applied FROM v_payment WHERE id = ?", (uid("MP1", n),)).fetchone()
    def test_interest_after_tds(self):          # PF-E3: ₹41,175 received + ₹4,575 TDS = ₹45,750 gross, all interest
        self.record("P1", 1)
        self.assertEqual(self.row(1), (1, 4575000 // 100, 4575000 // 100, 1))
    def test_redemption_tds_on_interest_only(self):   # ₹50,41,175 received + ₹4,575 TDS − ₹50,00,000 principal
        self.record("P1", 2, received=5041175, tds=4575, principal=5000000, ptype="maturityRedemption")
        self.assertEqual(self.row(2), (1, 5045750, 45750, 1))
    def test_gross_interest_no_tds(self):
        self.record("P1", 3, received=45750, tds=0, principal=0, ptype="grossInterest")
        self.assertEqual(self.row(3), (1, 45750, 45750, 0))
    def test_unrecorded_row(self):
        self.assertEqual(self.row(1), (0, None, None, None))

class Rules(Base):
    def test_views_read_only(self):
        with self.assertRaises(sqlite3.DatabaseError):
            self.c.execute("DELETE FROM v_payment")
    def test_no_now_in_views(self):
        with open(VIEWS) as f:
            sql = re.sub(r"--[^\n]*", "", f.read()).lower()
        self.assertNotIn("now", sql)
        self.assertNotIn("current_", sql)

if __name__ == "__main__":
    unittest.main()
