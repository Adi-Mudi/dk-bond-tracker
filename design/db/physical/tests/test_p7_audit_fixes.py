"""P7 audit-fix tests — one test per real finding of the P7 dual audit (AGY + OpenCode), plus the untested
rules both auditors listed. Run:  python3 -m unittest design/db/physical/tests/test_p7_audit_fixes.py
"""
import os, shutil, sqlite3, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import Base, ROOT, SRC, build, uid  # also puts tools/db-changelog on sys.path
import migrate, build_changelog

def text(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

ALERT = "INSERT INTO alert(id, bond_instrument_id, holding_id, alert_type, severity, message, payout_month, raised_at) VALUES (?,?,?,?,?,?,?,?)"

class Rules(Base):
    # AGY#1 / OC#3 — DBC-41: one maturity reminder per holding; the month is required
    def test_maturity_reminder_once(self):
        self.watch("P1", "B1"); self.move("P1")
        self.c.execute(ALERT, (uid("A", 1), None, uid("P1"), "maturityNear", "Reminder", "matures", "2028-03", 1))
        self.refused(self.c.execute, ALERT, (uid("A", 2), None, uid("P1"), "maturityNear", "Reminder", "matures", "2028-03", 2))
        self.refused(self.c.execute, ALERT, (uid("A", 3), None, uid("P1"), "maturityNear", "Reminder", "matures", None, 3))

    # AGY#2 — B1: a position whose watchlist row is not written yet still counts as active
    def test_position_without_watchlist_row_blocks(self):
        self.c.execute("INSERT INTO bond_position(id, bond_instrument_id, saved_at) VALUES (?,?,?)", (uid("P1"), uid("B1"), 1))
        self.refused(self.watch, "P2", "B2", code="B1")

    # OC#2 / AGY#10a — B1 second mechanism on UPDATE: a fetch that names a company like another active one is refused
    def test_rename_into_active_company_refused(self):
        self.company("C3", "777Z", None); self.bond("B9", "INE777Z07011", "C3")   # saved offline: no name yet (DBC-39)
        self.watch("P1", "B1"); self.watch("P3", "B9")
        self.refused(self.c.execute, "UPDATE issuer_company SET company_name = 'TATA CAPITAL LIMITED' WHERE id = ?", (uid("C3"),), code="B1")
        self.c.execute("UPDATE issuer_company SET company_name = 'Some Other Finance Ltd' WHERE id = ?", (uid("C3"),))   # a distinct name is fine

    def test_rename_allowed_when_other_company_inactive(self):
        self.company("C3", "777Z", None); self.bond("B9", "INE777Z07011", "C3")
        self.watch("P3", "B9")                                                     # Tata (C1) has no active position
        self.c.execute("UPDATE issuer_company SET company_name = 'TATA CAPITAL LIMITED' WHERE id = ?", (uid("C3"),))

    # OC#7 — DBC-30: severity / raised time / type are history; read state may change
    def test_alert_history_fixed(self):
        self.c.execute(ALERT, (uid("A", 1), uid("B1"), None, "ratingChange", "Danger", "AA -> A", None, 1))
        self.c.execute("UPDATE alert SET is_read = 1, dismissed_at = 5")
        for sql in ("UPDATE alert SET severity = 'Reminder'", "UPDATE alert SET raised_at = 9", "UPDATE alert SET alert_type = 'fetchFailed', bond_instrument_id = NULL"):
            self.refused(self.c.execute, sql, code="DBC-30")

    # AGY#6 / AGY#7 — early exit: no regular remarks chip, non-blank exit remark; required free text non-blank
    def test_exit_set_strict_and_no_blank_text(self):
        self.watch("P1", "B1"); self.move("P1"); self.pay_row("P1", 1, "2026-02")
        q = "UPDATE monthly_payment SET payment_type='earlyExit', exit_on='2026-04-15', liquidation_proceeds_minor=1, exit_reason_chip='other', exit_remark=?, remarks_chip=?, recorded_at=5"
        self.refused(self.c.execute, q, ("call", "onTime"))
        self.refused(self.c.execute, q, ("   ", None))
        self.c.execute(q, ("call", None))
        g = "INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) VALUES (?,?,?,?,?,?)"
        self.refused(self.c.execute, g, (uid("G"), "  ", 100, "2026-01-01", "2027-01-01", "active"))
        self.refused(self.c.execute, ALERT, (uid("A", 9), uid("B1"), None, "ratingChange", "Danger", "", None, 1))

    # OC#11 / AGY#9 — rules that had no test
    def test_reference_rows_never_deleted(self):
        self.c.execute("INSERT INTO goal(id, goal_name, monthly_amount_minor, start_on, end_on, goal_status) VALUES (?,?,?,?,?,?)", (uid("G"), "Car", 100, "2026-01-01", "2027-01-01", "active"))
        self.refused(self.c.execute, "DELETE FROM goal", code="CRUD")
        self.refused(self.c.execute, "DELETE FROM data_source WHERE id = ?", (SRC,), code="CRUD")

    def test_update_check_single_row(self):
        self.c.execute("INSERT INTO update_check(id, install_key) VALUES (?, ?)", (uid("UC"), uid("INST")))
        self.refused(self.c.execute, "INSERT INTO update_check(id, install_key) VALUES (?, ?)", (uid("UC", 2), uid("INST", 2)), code="ONE")
        self.refused(self.c.execute, "DELETE FROM update_check", code="ONE")

    def test_raw_data_goes_with_its_run(self):     # source_snapshot → fetch_run is the one Cascade link
        self.c.execute("INSERT INTO fetch_run(id, started_at, trigger_code) VALUES (?,?,?)", (uid("F"), 1, "isinEntry"))
        self.c.execute("INSERT INTO source_snapshot(fetch_run_id, bond_instrument_id, data_source_id, fetch_outcome, fetched_at) VALUES (?,?,?,?,?)", (uid("F"), uid("B1"), SRC, "ok", 1))
        self.c.execute("DELETE FROM fetch_run")
        self.assertEqual(self.c.execute("SELECT count(*) FROM source_snapshot").fetchone()[0], 0)

    def test_move_refused_without_settings_row(self):   # B2 branch: no app_settings row → no limit known → refuse
        c = build(); self.addCleanup(c.close)
        c.execute("INSERT INTO issuer_company(id, issuer_code, company_name) VALUES (?,?,?)", (uid("C1"), "601U", "Tata Capital Ltd"))
        c.execute("INSERT INTO bond_instrument(id, isin, issuer_company_id, last_fetched_at) VALUES (?,?,?,?)", (uid("B1"), "INE601U07238", uid("C1"), 1))
        c.execute("INSERT INTO bond_position(id, bond_instrument_id, saved_at) VALUES (?,?,?)", (uid("P1"), uid("B1"), 1))
        c.execute("INSERT INTO watchlist_entry(bond_position_id) VALUES (?)", (uid("P1"),))
        with self.assertRaisesRegex(sqlite3.DatabaseError, "B2"):
            c.execute("INSERT INTO holding(bond_position_id, purchase_on, quantity, invested_minor) VALUES (?,?,?,?)", (uid("P1"), "2026-01-10", 1, 100))

class Migrations(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "bonds.db")
        self.log = os.path.join(self.dir, "db", "on-device"); shutil.copytree(os.path.join(ROOT, "db", "on-device"), self.log)

    def v002(self, body, name="010_change.sql"):
        os.makedirs(os.path.join(self.log, "v002"), exist_ok=True)
        with open(os.path.join(self.log, "v002", name), "w") as f:
            f.write(body)

    # AGY#4b / OC#5 / OC#6 — damaged and broken files give the clear message, never a raw sqlite3 error
    def test_not_a_database_refused_clearly(self):
        with open(self.path, "wb") as f:
            f.write(b"this is not a database at all" * 200)
        with self.assertRaisesRegex(migrate.MigrationError, "damaged"):
            migrate.open_db(self.path)

    def test_broken_links_refused(self):
        migrate.open_db(self.path).close()
        c = sqlite3.connect(self.path)
        c.execute("PRAGMA foreign_keys = OFF")
        c.execute("INSERT INTO watchlist_entry(bond_position_id) VALUES (?)", (uid("NOPOS"),)); c.commit(); c.close()
        with self.assertRaisesRegex(migrate.MigrationError, "links are broken"):
            migrate.open_db(self.path)

    # AGY#3 / OC#1 — a v002 can be added: upgrade keeps data, fresh install gets it, v001 stays frozen, guard sees it
    def test_v002_upgrade_path(self):
        c = migrate.open_db(self.path, self.log)
        c.execute("INSERT INTO issuer_company(id, issuer_code, company_name) VALUES (?,?,?)", (uid("C1"), "601U", "Tata Capital Ltd")); c.close()
        v001_before = text(os.path.join(self.log, "v001", "010_tables.sql"))
        self.v002("--liquibase formatted sql\n--changeset db-claude:v002-010-001-ix_alert_is_read splitStatements:false\n"
                  "CREATE INDEX ix_alert_is_read ON alert (is_read);\n--changeset db-claude:v002-090-001-stmt splitStatements:false\nPRAGMA user_version = 2;\n")
        c = migrate.open_db(self.path, self.log); self.addCleanup(c.close)
        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertEqual(c.execute("SELECT count(*) FROM issuer_company").fetchone()[0], 1)          # data kept
        fresh = migrate.open_db(os.path.join(self.dir, "fresh.db"), self.log); self.addCleanup(fresh.close)
        self.assertEqual(fresh.execute("SELECT count(*) FROM sqlite_schema WHERE name = 'ix_alert_is_read'").fetchone()[0], 1)
        out = os.path.join(self.dir, "out")
        build_changelog.main(out, self.log)
        master = text(os.path.join(out, "db", "on-device", "db.changelog-master.yaml"))
        self.assertIn("v001/010_tables.sql", master); self.assertIn("v002/010_change.sql", master)
        self.assertFalse(os.path.exists(os.path.join(out, "db", "on-device", "v001")))                 # v001 frozen: not regenerated
        self.assertEqual(text(os.path.join(self.log, "v001", "010_tables.sql")), v001_before)
        self.assertEqual(build_changelog.schema_drift(self.log), ["ix_alert_is_read"])                # design not updated → caught

    # AGY#4c — user_version and links are verified BEFORE the commit
    def test_v002_without_user_version_rolls_back(self):
        migrate.open_db(self.path, self.log).close()
        self.v002("CREATE INDEX ix_alert_is_read ON alert (is_read);\n")
        with self.assertRaisesRegex(migrate.MigrationError, "rolled back.*user_version"):
            migrate.open_db(self.path, self.log)
        c = sqlite3.connect(self.path); self.addCleanup(c.close)
        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 1)
        self.assertEqual(c.execute("SELECT count(*) FROM sqlite_schema WHERE name = 'ix_alert_is_read'").fetchone()[0], 0)

    def test_v002_breaking_links_rolls_back(self):
        migrate.open_db(self.path, self.log).close()
        self.v002(f"INSERT INTO watchlist_entry(bond_position_id) VALUES ('{uid('NOPOS')}');\nPRAGMA user_version = 2;\n")
        with self.assertRaisesRegex(migrate.MigrationError, "broken link"):
            migrate.open_db(self.path, self.log)

    # AGY#10b — create-time settings only in v001
    def test_notx_only_in_v001(self):
        migrate.open_db(self.path, self.log).close()
        self.v002("PRAGMA user_version = 2;\n"); self.v002("PRAGMA page_size = 8192;\n", "000_x_notx.sql")
        with self.assertRaisesRegex(migrate.MigrationError, "only in v001"):
            migrate.open_db(self.path, self.log)

    # AGY#9 — the midnight job's incremental_vacuum returns freed pages (auto_vacuum = INCREMENTAL)
    def test_incremental_vacuum_returns_pages(self):
        c = migrate.open_db(self.path); self.addCleanup(c.close)
        c.execute("BEGIN")
        for i in range(400):
            c.execute("INSERT INTO fetch_run(id, started_at, trigger_code) VALUES (?,?,?)", (uid(f"F{i:04d}X"), i + 1, "isinEntry"))
        c.execute("COMMIT")
        c.execute("DELETE FROM fetch_run")
        freed = c.execute("PRAGMA freelist_count").fetchone()[0]
        self.assertGreater(freed, 0)
        c.execute("PRAGMA incremental_vacuum").fetchall()          # one row per freed page: read them all
        self.assertEqual(c.execute("PRAGMA freelist_count").fetchone()[0], 0)

if __name__ == "__main__":
    unittest.main()
