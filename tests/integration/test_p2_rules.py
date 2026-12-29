"""P2 rule tests — every L4 rule is tried with good data (must pass) and bad data (must be refused).

Run:  python3 -m unittest tests/integration/test_p2_rules.py   (from the worktree root)
Builds an in-memory SQLite database with the real migration (tools/db-changelog/migrate.py → db/on-device),
which is generated from the design sources. Standard library only.
"""
import os, sqlite3, subprocess, sys, tempfile, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PHYS = os.path.join(ROOT, "design", "db", "erd", "physical_erd.json")
TOOLS = os.path.join(ROOT, "tools", "db-physical")
TRIG = os.path.join(ROOT, "design", "db", "physical", "P2_triggers.sql")
VIEWS = os.path.join(ROOT, "design", "db", "physical", "P4_views.sql")

sys.path.insert(0, os.path.join(ROOT, "tools", "db-changelog"))
import migrate  # noqa: E402  — the SAME migration the phone runs (db/on-device)
SRC = "01JFDKBTSRC000000000000001"   # seeded reference row: NSDL (db/on-device v001 040_seed_reference.sql)

def build():
    """In-memory database built by the real migration: tables → views → triggers → seed (P6)."""
    c = sqlite3.connect(":memory:")
    migrate.migrate(c)
    c.isolation_level = ""          # back to Python's default transaction handling for the tests
    c.execute("PRAGMA foreign_keys = ON")
    return c

def uid(tag, n=0):  # 26-char test id
    return (tag + str(n)).ljust(26, "0")[:26]

class Base(unittest.TestCase):
    def setUp(self):
        self.c = build()
        self.addCleanup(self.c.close)
        x = self.c.execute
        x("INSERT INTO app_settings(id, install_key) VALUES (?, ?)", (uid("SET"), uid("INST")))
        self.company("C1", "601U", "Tata Capital Ltd")
        self.bond("B1", "INE601U07238", "C1")
        self.bond("B2", "INE601U07246", "C1")
        self.company("C2", "532F", "Edelweiss Financial Services Limited")
        self.bond("B3", "INE532F07BY2", "C2")

    # helpers -----------------------------------------------------------------
    def company(self, tag, code, name):
        self.c.execute("INSERT INTO issuer_company(id, issuer_code, company_name) VALUES (?,?,?)", (uid(tag), code, name))
    def bond(self, tag, isin, ctag):
        self.c.execute("INSERT INTO bond_instrument(id, isin, issuer_company_id, last_fetched_at) VALUES (?,?,?,?)", (uid(tag), isin, uid(ctag), 1))
    def watch(self, ptag, btag, **kw):
        cols = {"id": uid(ptag), "bond_instrument_id": uid(btag), "broker_name": "Zerodha", "saved_at": 1}
        cols.update(kw)
        self.c.execute(f"INSERT INTO bond_position({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", tuple(cols.values()))
        self.c.execute("INSERT INTO watchlist_entry(bond_position_id) VALUES (?)", (uid(ptag),))
    def move(self, ptag, invested=5000000):
        self.c.execute("INSERT INTO holding(bond_position_id, purchase_on, quantity, invested_minor) VALUES (?,?,?,?)", (uid(ptag), "2026-01-10", 50, invested))
    def pay_row(self, ptag, n, month, ptype="interestAfterTds"):
        self.c.execute("INSERT INTO monthly_payment(id, holding_id, payout_month, cycle_number, payment_type) VALUES (?,?,?,?,?)", (uid("M" + ptag, n), uid(ptag), month, n, ptype))
    def record(self, ptag, n, received=41175, tds=4575, principal=0, ptype="interestAfterTds"):
        self.c.execute("UPDATE monthly_payment SET payment_type=?, received_minor=?, tds_minor=?, principal_minor=?, remarks_chip='onTime', recorded_at=? WHERE id=?",
                       (ptype, received, tds, principal, 5, uid("M" + ptag, n)))
    def exit_(self, ptag, n):
        self.c.execute("UPDATE monthly_payment SET payment_type='earlyExit', exit_on='2026-04-15', liquidation_proceeds_minor=5050000, exit_reason_chip='issuerCallOption', exit_remark='call', recorded_at=? WHERE id=?", (9, uid("M" + ptag, n)))
    def refused(self, fn, *a, code=None):
        with self.assertRaises(sqlite3.DatabaseError) as e:
            fn(*a)
        if code: self.assertIn(code, str(e.exception))

class Domains(Base):
    def test_bad_values_refused(self):
        x = self.c.execute
        self.refused(x, "INSERT INTO issuer_company(id, issuer_code) VALUES (?, ?)", ("short", "999A"))                       # id length
        self.refused(x, "INSERT INTO issuer_company(id, issuer_code) VALUES (?, ?)", (uid("C9"), "99a"))                        # issuer code
        self.refused(x, "INSERT INTO bond_instrument(id, isin, issuer_company_id, last_fetched_at) VALUES (?,?,?,?)", (uid("B9"), "ine601u07238", uid("C1"), 1))  # ISIN case
        self.refused(x, "INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) VALUES (?,?,?,?,?,?)", (uid("G"), "Car", -1, "2026-01-01", "2027-01-01", "active"))  # money < 0
        self.refused(x, "INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) VALUES (?,?,?,?,?,?)", (uid("G"), "Car", 100, "2026-02-30", "2027-01-01", "active"))  # bad date
        self.refused(x, "INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) VALUES (?,?,?,?,?,?)", (uid("G"), "Car", 100, "2027-01-01", "2026-01-01", "active"))  # end before start
        self.refused(x, "INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) VALUES (?,?,?,?,?,?)", (uid("G"), "Car", 100, "2026-01-01", "2027-01-01", "done"))    # enum
        self.refused(x, "UPDATE app_settings SET lock_timeout = 'tenMinutes'")
        self.refused(x, "UPDATE app_settings SET is_amounts_hidden = 2")
        self.refused(x, "UPDATE app_settings SET notification_retention_days = 0")
        self.refused(x, "UPDATE bond_instrument SET coupon_percent = 1000001 WHERE id = ?", (uid("B1"),))
        self.refused(x, "UPDATE bond_instrument SET field_sources = '{bad' WHERE id = ?", (uid("B1"),))
    def test_feedback_idempotency_key_is_uuid(self):
        q = "INSERT INTO feedback_outbox(id, idempotency_key, message_body, route, submitted_at) VALUES (?,?,?,?,?)"
        self.c.execute(q, (uid("FB"), "3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9a0b", "hello", "email", 1))
        self.refused(self.c.execute, q, (uid("FB", 2), uid("NOTUUID"), "hello", "email", 1))
        self.refused(self.c.execute, q, (uid("FB", 3), "3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9a0c", "hello", "fax", 1))
    def test_good_values_and_defaults(self):
        s = self.c.execute("SELECT company_limit_minor, company_limit_buffer_minor, is_biometric_lock_on, lock_timeout, is_email_alert_on FROM app_settings").fetchone()
        self.assertEqual(s, (10000000, 500000, 1, "immediate", 0))
        self.c.execute("UPDATE bond_instrument SET coupon_percent = 91250, maturity_on = '2028-03-14', field_sources = '{}' WHERE id = ?", (uid("B1"),))
    def test_normalised_name(self):
        self.company("C3", "777Z", "TATA CAPITAL PRIVATE LIMITED")
        n = self.c.execute("SELECT normalised_name FROM issuer_company WHERE id IN (?, ?)", (uid("C1"), uid("C3"))).fetchall()
        self.assertEqual({r[0] for r in n}, {"TATACAPITAL"})

class Reference(Base):
    def test_isin_must_match_issuer_code(self):
        self.refused(self.bond, "B9", "INE999Z07238", "C1", code="L4-4")
    def test_isin_never_changes_and_master_never_deleted(self):
        self.refused(self.c.execute, "UPDATE bond_instrument SET isin = 'INE601U07999' WHERE id = ?", (uid("B1"),), code="B10")
        self.watch("P3", "B3")
        self.refused(self.c.execute, "DELETE FROM bond_instrument WHERE id = ?", (uid("B3"),), code="CRUD")
        self.refused(self.c.execute, "DELETE FROM issuer_company WHERE id = ?", (uid("C2"),), code="CRUD")
    def test_a_bond_that_nobody_holds_or_watches_can_go(self):
        self.c.execute("INSERT INTO instrument_change(id, bond_instrument_id, data_source_id, changed_field, changed_at) VALUES (?,?,?,?,?)", (uid("IC"), uid("B3"), SRC, "credit_rating", 1))
        self.refused(self.c.execute, "DELETE FROM issuer_company WHERE id = ?", (uid("C2"),), code="CRUD")
        self.c.execute("DELETE FROM instrument_change WHERE bond_instrument_id = ?", (uid("B3"),))
        self.c.execute("DELETE FROM bond_instrument WHERE id = ?", (uid("B3"),))
        self.c.execute("DELETE FROM issuer_company WHERE id = ?", (uid("C2"),))

class B1_OneActivePerCompany(Base):
    def test_other_isin_same_company_blocked(self):
        self.watch("P1", "B1")
        self.refused(self.watch, "P2", "B2", code="B1")
    def test_same_isin_again_blocked(self):
        self.watch("P1", "B1")
        self.refused(self.watch, "P2", "B1", code="B1")
    def test_same_name_other_code_blocked(self):
        self.company("C3", "777Z", "TATA CAPITAL LIMITED"); self.bond("B9", "INE777Z07011", "C3")
        self.watch("P1", "B1")
        self.refused(self.watch, "P2", "B9", code="B1")
    def test_other_company_allowed(self):
        self.watch("P1", "B1"); self.watch("P2", "B3")
    def test_freed_by_remove(self):
        self.watch("P1", "B1")
        self.c.execute("DELETE FROM change_log WHERE bond_position_id = ?", (uid("P1"),))
        self.c.execute("DELETE FROM watchlist_entry WHERE bond_position_id = ?", (uid("P1"),))
        self.c.execute("DELETE FROM bond_position WHERE id = ?", (uid("P1"),))
        self.watch("P2", "B2")
    def test_holding_blocks_until_recorded_final_exit(self):
        self.watch("P1", "B1"); self.move("P1"); self.pay_row("P1", 1, "2026-02", "maturityRedemption")
        self.refused(self.watch, "P2", "B2", code="B1")          # expected type only: still active (B15)
        self.record("P1", 1, received=5041175, tds=4575, principal=5000000, ptype="maturityRedemption")
        self.watch("P2", "B2")                                   # recorded: company free
    def test_freed_by_recorded_early_exit(self):
        self.watch("P1", "B1"); self.move("P1"); self.pay_row("P1", 1, "2026-02"); self.exit_("P1", 1)
        self.watch("P2", "B2")

class B2_CompanyLimit(Base):
    def test_limit_plus_buffer(self):
        self.watch("P1", "B1"); self.refused(self.move, "P1", 10500001, code="B2")
        self.move("P1", 10500000)
    def test_override_for_this_company_only(self):
        self.watch("P1", "B1", limit_override_minor=12000000, limit_override_acknowledged_at=7)
        self.move("P1", 12500000)
        self.watch("P2", "B3"); self.refused(self.move, "P2", 12500000, code="B2")
    def test_override_needs_acknowledgement_B13(self):
        self.refused(lambda: self.watch("P1", "B1", limit_override_minor=12000000), code="CHECK")

class B4_B5_B6_Move(Base):
    def test_move_sets_moved_at_once(self):
        self.watch("P1", "B1"); self.move("P1")
        self.assertIsNotNone(self.c.execute("SELECT moved_at FROM watchlist_entry").fetchone()[0])
        self.refused(self.c.execute, "UPDATE watchlist_entry SET moved_at = 1", code="B4")
        self.refused(self.move, "P1")                             # second holding
    def test_holding_needs_watchlist_entry(self):
        self.c.execute("INSERT INTO bond_position(id, bond_instrument_id, saved_at) VALUES (?,?,?)", (uid("P1"), uid("B1"), 1))
        self.refused(self.move, "P1", code="B4")
    def test_moved_at_cannot_be_faked(self):
        self.watch("P1", "B1")
        self.refused(self.c.execute, "UPDATE watchlist_entry SET moved_at = 5", code="B4")
    def test_holding_permanent(self):
        self.watch("P1", "B1"); self.move("P1")
        self.refused(self.c.execute, "DELETE FROM holding", code="B5")
        self.refused(self.c.execute, "DELETE FROM watchlist_entry", code="B6")
        self.refused(self.c.execute, "DELETE FROM bond_position")

class B7_FillOnce(Base):
    def test_position(self):
        self.c.execute("INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) VALUES (?,?,?,?,?,?)", (uid("G"), "Car", 100, "2026-01-01", "2027-01-01", "active"))
        self.watch("P1", "B1", broker_name=None)
        self.c.execute("UPDATE bond_position SET goal_id = ?, broker_name = 'Coin', planned_quantity = 50", (uid("G"),))   # empty -> filled
        self.c.execute("UPDATE bond_position SET broker_name = 'Zerodha', planned_quantity = 60")                          # watched: it can change (FEAT-242)
        self.refused(self.c.execute, "UPDATE bond_position SET goal_id = NULL", code="B7")
        self.refused(self.c.execute, "UPDATE bond_position SET saved_at = 99", code="B7")
        self.move("P1")
        self.refused(self.c.execute, "UPDATE bond_position SET broker_name = 'Coin'", code="B7")
        self.refused(self.c.execute, "UPDATE bond_position SET own_values = '{}'", code="B7")
    def test_holding(self):
        self.watch("P1", "B1"); self.move("P1")
        self.c.execute("UPDATE holding SET credit_day = 15")
        self.refused(self.c.execute, "UPDATE holding SET credit_day = 16", code="B7")
        self.refused(self.c.execute, "UPDATE holding SET quantity = 51", code="B7")

class B8_B9_B16_Payments(Base):
    def setUp(self):
        super().setUp(); self.watch("P1", "B1"); self.move("P1")
        for n, m in enumerate(["2026-02", "2026-03", "2026-04", "2026-05", "2026-06"], 1): self.pay_row("P1", n, m)
    def test_regular_set(self):
        self.record("P1", 1)                                                   # 41,175 + 4,575 TDS
        self.refused(self.c.execute, "UPDATE monthly_payment SET received_minor = 100, recorded_at = 5 WHERE id = ?", (uid("MP1", 2),))   # partial set
        self.refused(self.record, "P1", 3, 40000, 6000, 0)                     # TDS above 10% of interest
        self.refused(self.c.execute, "UPDATE monthly_payment SET received_minor = 1 WHERE id = ?", (uid("MP1", 1),), code="B7")   # recorded never changes
    def test_exit_set(self):
        self.refused(self.c.execute, "UPDATE monthly_payment SET payment_type='earlyExit', received_minor=1, tds_minor=0, principal_minor=0, exit_on='2026-04-15', liquidation_proceeds_minor=1, exit_reason_chip='other', exit_remark='x', recorded_at=5 WHERE id=?", (uid("MP1", 3),))
        self.exit_("P1", 3)
    def test_one_row_per_month(self):
        self.refused(self.pay_row, "P1", 9, "2026-02")
    def test_early_exit_cleanup(self):
        self.record("P1", 1); self.exit_("P1", 3)
        self.refused(self.c.execute, "DELETE FROM monthly_payment WHERE id = ?", (uid("MP1", 2),), code="B16")   # earlier unpaid stays
        self.refused(self.c.execute, "DELETE FROM monthly_payment WHERE id = ?", (uid("MP1", 1),), code="B16")   # recorded stays
        self.c.execute("DELETE FROM monthly_payment WHERE id IN (?, ?)", (uid("MP1", 4), uid("MP1", 5)))          # later unpaid go
    def test_no_delete_without_exit(self):
        self.refused(self.c.execute, "DELETE FROM monthly_payment WHERE id = ?", (uid("MP1", 5),), code="B16")

class B11_B12_History(Base):
    def test_append_only(self):
        self.c.execute("INSERT INTO instrument_change(id, bond_instrument_id, data_source_id, changed_field, changed_at) VALUES (?,?,?,?,?)", (uid("IC"), uid("B1"), SRC, "credit_rating", 1))
        self.refused(self.c.execute, "UPDATE instrument_change SET new_value = 'AA'", code="B11")
        self.watch("P1", "B1")
        self.refused(self.c.execute, "DELETE FROM instrument_change", code="B11")
        self.c.execute("INSERT INTO change_log(id, bond_position_id, action_code, actor, logged_at) VALUES (?,?,?,?,?)", (uid("CL"), uid("P1"), "saved", "user", 1))
        self.refused(self.c.execute, "UPDATE change_log SET actor = 'job'", code="B11")
        self.move("P1")
        self.refused(self.c.execute, "DELETE FROM change_log", code="B11")
    def test_two_fields_same_moment(self):
        self.watch("P1", "B1")
        for i, f in enumerate(["planned_amount_minor", "planned_quantity"]):
            self.c.execute("INSERT INTO change_log(id, bond_position_id, action_code, changed_field, actor, logged_at) VALUES (?,?,?,?,?,?)", (uid("CL", i), uid("P1"), "fieldFilled", f, "user", 5))
    def test_snapshot_never_edited(self):
        self.c.execute("INSERT INTO fetch_run(id, started_at, trigger_code) VALUES (?,?,?)", (uid("F"), 1, "isinEntry"))
        self.c.execute("INSERT INTO source_snapshot(fetch_run_id, bond_instrument_id, data_source_id, fetch_outcome, fetched_at) VALUES (?,?,?,?,?)", (uid("F"), uid("B1"), SRC, "ok", 1))
        self.refused(self.c.execute, "UPDATE source_snapshot SET credit_rating = 'AAA'", code="B12")

class B14_Alerts(Base):
    def test_targets_and_one_reminder(self):
        self.watch("P1", "B1"); self.move("P1")
        a = "INSERT INTO alert(id, bond_instrument_id, holding_id, alert_type, severity, message, payout_month, raised_at, direction) VALUES (?,?,?,?,?,?,?,?,?)"
        self.c.execute(a, (uid("A", 1), uid("B1"), None, "ratingChange", "Danger", "AA -> A", None, 1, "downgrade"))
        self.c.execute(a, (uid("A", 2), uid("B1"), None, "ratingChange", "Danger", "A -> BBB", None, 2, "downgrade"))  # rating alerts may repeat
        self.c.execute(a, (uid("A", 3), None, uid("P1"), "paymentDue", "Reminder", "due", "2026-02", 3, None))
        self.refused(self.c.execute, a, (uid("A", 4), None, uid("P1"), "paymentDue", "Reminder", "due", "2026-02", 4, None))   # duplicate reminder
        self.refused(self.c.execute, a, (uid("A", 5), uid("B1"), uid("P1"), "ratingChange", "Danger", "x", None, 5, None))     # wrong target
        self.refused(self.c.execute, a, (uid("A", 6), None, uid("P1"), "paymentDue", "Reminder", "x", None, 6, None))          # no month
        self.refused(self.c.execute, a, (uid("A", 7), None, None, "fetchFailed", "Danger", "x", None, 7, "upgrade"))           # direction only for rating

class Technical(Base):
    def test_updated_at_and_created_at(self):
        before = self.c.execute("SELECT created_at, updated_at FROM app_settings").fetchone()
        self.c.execute("UPDATE app_settings SET updated_at = 1")            # pretend old
        self.c.execute("UPDATE app_settings SET is_amounts_hidden = 1")
        self.assertGreater(self.c.execute("SELECT updated_at FROM app_settings").fetchone()[0], 1)
        self.refused(self.c.execute, "UPDATE app_settings SET created_at = 5", code="TECH")
    def test_single_row(self):
        self.refused(self.c.execute, "INSERT INTO app_settings(id, install_key) VALUES (?, ?)", (uid("SET", 2), uid("INST", 2)), code="ONE")
        self.refused(self.c.execute, "DELETE FROM app_settings", code="ONE")

if __name__ == "__main__":
    unittest.main()
