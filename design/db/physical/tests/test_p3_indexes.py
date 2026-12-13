"""P3 index tests — the screens' key queries must use the intended index (SQLite EXPLAIN QUERY PLAN).

Run:  python3 -m unittest design/db/physical/tests/test_p3_indexes.py   (from the worktree root)
"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import build, uid  # same in-memory build (tables + triggers)

class Plans(unittest.TestCase):
    def setUp(self):
        self.c = build(); self.addCleanup(self.c.close)
    def plan(self, q):
        return " | ".join(r[3] for r in self.c.execute("EXPLAIN QUERY PLAN " + q))
    def test_b1_name_match_uses_index(self):
        self.assertIn("ix_issuer_company_normalised_name", self.plan("SELECT id FROM issuer_company WHERE normalised_name = 'TATACAPITAL'"))
    def test_unpaid_months_use_partial_index(self):
        p = self.plan("SELECT holding_id, payout_month FROM monthly_payment WHERE recorded_at IS NULL AND payout_month >= '2026-12' ORDER BY payout_month LIMIT 20")
        self.assertIn("ix_monthly_payment_open", p); self.assertNotIn("TEMP B-TREE", p)
    def test_alert_feed_and_purge_use_index(self):
        self.assertIn("ix_alert_raised_at", self.plan("SELECT id FROM alert WHERE dismissed_at IS NULL AND raised_at > 3000 ORDER BY raised_at DESC LIMIT 50"))
        self.assertIn("ix_alert_raised_at", self.plan("DELETE FROM alert WHERE raised_at < 2000"))
    def test_payments_of_one_holding_use_business_key(self):
        self.assertIn("uq_monthly_payment_1", self.plan(f"SELECT * FROM monthly_payment WHERE holding_id = '{uid('P1')}' ORDER BY payout_month"))
    def test_isin_lookup_uses_unique_index(self):
        self.assertIn("isin=?", self.plan("SELECT id FROM bond_instrument WHERE isin = 'INE601U07238'"))
    def test_goal_detail_uses_goal_index(self):
        self.assertIn("ix_bond_position_goal_id", self.plan(f"SELECT id FROM bond_position WHERE goal_id = '{uid('G1')}'"))
    def test_last_sync_uses_started_at_key(self):
        self.assertIn("uq_fetch_run_started_at", self.plan("SELECT * FROM fetch_run ORDER BY started_at DESC LIMIT 1"))

if __name__ == "__main__":
    unittest.main()
