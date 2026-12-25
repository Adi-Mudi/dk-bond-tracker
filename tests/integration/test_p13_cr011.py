"""CR-011 (2026-12-13, fixes from the AGY + OpenCode final audit): each rule proved both ways.
B17 final exit · payment fields empty until recorded · field_sources is a JSON object · DS-03 merge priority seed.

Run:  python3 -m unittest tests/integration/test_p13_cr011.py   (from the worktree root)
"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import Base, uid  # noqa: E402

MONTHS = ["2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]


class FinalExit(Base):
    def setUp(self):
        super().setUp(); self.watch("P1", "B1"); self.move("P1")
        for n, m in enumerate(MONTHS, 1): self.pay_row("P1", n, m)

    def test_nothing_recorded_after_a_recorded_exit(self):
        self.exit_("P1", 3)                                                    # early exit in April
        self.refused(self.record, "P1", 4, code="B17")                         # May cannot be recorded
        self.record("P1", 2)                                                   # March recorded late: allowed

    def test_one_final_exit_per_holding(self):
        self.exit_("P1", 3)
        self.refused(self.c.execute, "UPDATE monthly_payment SET payment_type='maturityRedemption', received_minor=1, tds_minor=0, principal_minor=1, "
                     "remarks_chip='onTime', recorded_at=7 WHERE id=?", (uid("MP1", 1),), code="B17")   # second final exit, even earlier

    def test_off_cycle_insert_after_exit_refused(self):
        self.exit_("P1", 3)
        self.refused(self.c.execute, "INSERT INTO monthly_payment(id, holding_id, payout_month, cycle_number, payment_type, received_minor, tds_minor, "
                     "principal_minor, remarks_chip, recorded_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (uid("MP1", 9), uid("P1"), "2026-07", 9, "interestAfterTds", 41175, 4575, 0, "onTime", 8), code="B17")

    def test_payments_before_exit_unaffected(self):
        self.record("P1", 1); self.record("P1", 2); self.exit_("P1", 3)
        self.assertEqual(self.c.execute("SELECT count(*) FROM monthly_payment WHERE recorded_at IS NOT NULL").fetchone()[0], 3)


class EmptyUntilRecorded(Base):
    def setUp(self):
        super().setUp(); self.watch("P1", "B1"); self.move("P1"); self.pay_row("P1", 1, "2026-02")

    def test_credit_date_and_note_wait_for_recording(self):
        x = self.c.execute
        self.refused(x, "UPDATE monthly_payment SET credit_on = '2026-02-05' WHERE id = ?", (uid("MP1", 1),))
        self.refused(x, "UPDATE monthly_payment SET note = 'early' WHERE id = ?", (uid("MP1", 1),))
        x("UPDATE monthly_payment SET received_minor=41175, tds_minor=4575, principal_minor=0, remarks_chip='onTime', credit_on='2026-02-05', "
          "note='credited', recorded_at=5 WHERE id=?", (uid("MP1", 1),))      # filled together with the recording


class FieldSourcesObject(Base):
    def test_object_only(self):
        x = self.c.execute
        x("UPDATE bond_instrument SET field_sources = '{\"coupon_percent\": \"nsdl\"}' WHERE id = ?", (uid("B1"),))
        for bad in ("[]", "123", '"nsdl"'):
            self.refused(x, "UPDATE bond_instrument SET field_sources = ? WHERE id = ?", (bad, uid("B1")))


class MergePriority(Base):
    def test_ds03_order(self):
        order = [r[0] for r in self.c.execute("SELECT source_code FROM data_source ORDER BY priority_rank")]
        self.assertEqual(order, ["indiabondinfo", "bondcentral", "indiabonds", "nsdl", "cdsl", "nse", "bse", "crisil", "acuite", "icra", "care", "indiaRatings", "grip", "ezbond", "goldenpi", "rbi", "sebi"])


if __name__ == "__main__":
    unittest.main()
