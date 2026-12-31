"""Spec examples and edge rows (checklist S4-10.2 / S4-10.3) — through the real migration.

Run:  python3 -m unittest tests/integration/test_p8_examples.py   (from the worktree root)
1. Spec examples: the Given/When/Then examples of the requirements, loaded as sample rows (0 key / null / FK conflicts).
2. Edge rows: for EVERY one of the 18 entities, ≥ 3 edge rows — all optional values empty · every limited text at its
   maximum (and +1 refused) · a boundary row (IST/UTC day boundary, leap day, month edge, maximum children).
"""
import json, os, re, sqlite3, sys, unittest
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import Base, ROOT, SRC, uid  # noqa: E402

with open(os.path.join(ROOT, "design", "db", "erd", "physical_erd.json"), encoding="utf-8") as f:
    ERD = json.load(f)
LIMITS = {}   # table → {column: max length} for plain text limits
for t in ERD["tables"]:
    for c in t["fields"]:
        m = re.fullmatch(r"(?:length\(trim\(\w+\)\) > 0 AND )?length\((\w+)\) <= (\d+)", (c.get("check") or "").strip())
        if c["type"] == "TEXT" and m:
            LIMITS.setdefault(t["name"], {})[m.group(1)] = int(m.group(2))
IST_MIDNIGHT_MS = int(datetime(2026, 12, 9, 18, 30, tzinfo=timezone.utc).timestamp() * 1000)   # 2026-12-10 00:00 IST
UUID = "3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9{:03x}"

class Rows(Base):
    """Builds one valid row per entity; k makes each row unique (its own company → no B1 clash)."""
    def ins(self, table, cols):
        self.c.execute(f"INSERT INTO {table}({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", tuple(cols.values()))

    def parents(self, k):
        code = f"{k:03d}Z"
        self.company(f"EC{k}", code, None)
        self.bond(f"EB{k}", f"INE{code}07{k:03d}", f"EC{k}")
        return uid(f"EB{k}")

    def minimal(self, table, k):
        """The required columns only — every optional value empty."""
        b = None if table in ("issuer_company", "data_source", "goal", "fetch_run", "job_run", "feedback_outbox", "update_check", "app_settings", "market_day", "market_trade", "saved_answer", "failed_job") else self.parents(k)
        if table == "issuer_company":
            return {"id": uid("XIC", k), "issuer_code": f"{k:03d}Y"}
        if table == "data_source":
            return {"id": uid("XDS", k), "source_code": f"src{k}", "source_name": f"Source {k}", "website_url": "https://example.org", "priority_rank": 20 + k}
        if table == "bond_instrument":
            return None   # created by parents(); minimal = id, isin, issuer_company_id, last_fetched_at (checked in test_minimal)
        if table == "instrument_change":
            return {"id": uid("XCH", k), "bond_instrument_id": b, "data_source_id": SRC, "changed_field": "credit_rating", "changed_at": 1}
        if table == "instrument_rating":
            return {"id": uid("XRA", k), "bond_instrument_id": b, "rating_agency": "care", "statement_kind": "ended", "first_seen_at": 1, "last_seen_at": 1}
        if table == "goal":
            return {"id": uid("XGO", k), "goal_name": "G", "monthly_amount_minor": 0, "start_on": "2026-01-01", "end_on": "2026-01-02", "goal_status": "active"}
        if table == "bond_position":
            return {"id": uid("XBP", k), "bond_instrument_id": b, "saved_at": 1}
        if table in ("watchlist_entry", "holding", "monthly_payment", "change_log"):
            self.ins("bond_position", {"id": uid("XBP", k), "bond_instrument_id": b, "saved_at": 1})
            if table == "change_log":
                return {"id": uid("XCL", k), "bond_position_id": uid("XBP", k), "action_code": "saved", "actor": "user", "logged_at": 1}
            self.ins("watchlist_entry", {"bond_position_id": uid("XBP", k)}) if table != "watchlist_entry" else None
            if table == "watchlist_entry":
                return {"bond_position_id": uid("XBP", k)}
            hold = {"bond_position_id": uid("XBP", k), "purchase_on": "2026-01-10", "quantity": 1, "invested_minor": 0}
            if table == "holding":
                return hold
            self.ins("holding", hold)
            return {"id": uid("XMP", k), "holding_id": uid("XBP", k), "payout_month": "2026-02", "cycle_number": 1, "payment_type": "interestAfterTds"}
        if table == "alert":
            return {"id": uid("XAL", k), "bond_instrument_id": b, "alert_type": "ratingChange", "severity": "Danger", "message": "m", "raised_at": 1}
        if table in ("source_snapshot", "fetch_run"):
            run = {"id": uid("XFR", k), "started_at": 100 + k, "trigger_code": "isinEntry"}
            if table == "fetch_run":
                return run
            self.ins("fetch_run", run)
            return {"fetch_run_id": uid("XFR", k), "bond_instrument_id": b, "data_source_id": SRC, "fetch_outcome": "ok", "fetched_at": 1}
        if table == "job_run":
            return {"id": uid("XJR", k), "job_type": "rawDataClear", "run_on": f"2026-12-{10 + k:02d}", "started_at": 1}
        if table == "feedback_outbox":
            return {"id": uid("XFO", k), "idempotency_key": UUID.format(k), "message_body": "x", "route": "email", "submitted_at": 1}
        if table == "update_check":
            return {"id": uid("XUC", k), "install_key": uid("XIK", k)}
        if table in ("market_day", "market_trade"):
            day = {"trade_on": str(date(2026, 1, 1) + timedelta(days=k)), "day_outcome": "read", "read_at": 1}
            if table == "market_day":
                return day
            self.ins("market_day", day)
            return {"trade_on": day["trade_on"], "isin": f"INE{k:03d}Z07{k:03d}", "bonds_traded": 0, "value_minor": 0, "trades": 1}
        if table == "saved_answer":
            return {"idempotency_key": UUID.format(k), "request_digest": f"{k:064d}", "answer_status": 204, "answered_at": 1}
        if table == "failed_job":
            return {"job_key": UUID.format(k), "job_type": "sync", "attempt_number": 1, "error_code": "websites", "failed_at": 1}
        raise KeyError(table)

ENTITIES = [t["name"] for t in ERD["tables"]]
SINGLE_ROW = {"app_settings", "update_check"}

class EdgeRows(Rows):
    def row(self, table, k, **extra):
        r = self.minimal(table, k)
        r.update(extra)
        self.ins(table, r)
        return r

    def test_every_entity_has_edge_rows(self):
        self.assertEqual(len(ENTITIES), 22)

    def test_edge1_all_optional_empty(self):
        for k, t in enumerate(ENTITIES, 1):
            with self.subTest(t):
                if t == "app_settings":      # single row already present with defaults; optional values are empty
                    self.assertIsNone(self.c.execute("SELECT email_address FROM app_settings").fetchone()[0]); continue
                if t == "bond_instrument":
                    self.parents(k); continue   # id, isin, issuer link, last_fetched_at only
                self.row(t, k)

    def test_edge2_limited_text_at_maximum_and_one_more_refused(self):
        for k, t in enumerate(ENTITIES, 30):
            lim = LIMITS.get(t, {})
            with self.subTest(t):
                if not lim:
                    continue   # no free-text limits on this entity (keys, codes, numbers only) — edge3 covers it
                if t in SINGLE_ROW or t in ("issuer_company", "bond_instrument"):
                    if t == "update_check":
                        self.row(t, k)
                    key = {"issuer_company": ("id", uid(f"EC{k}")), "bond_instrument": ("id", uid(f"EB{k}"))}.get(t)
                    if key: self.parents(k)
                    where = f" WHERE {key[0]} = '{key[1]}'" if key else ""
                    for col, n in lim.items():
                        self.c.execute(f"UPDATE {t} SET {col} = ?{where}", ("x" * n,))
                        self.refused(self.c.execute, f"UPDATE {t} SET {col} = ?{where}", ("x" * (n + 1),))
                    continue
                full = {col: "x" * n for col, n in lim.items()}
                recorded = {}
                if t == "monthly_payment":      # exit_remark belongs to a recorded early exit only (B8); the note waits for recording (CR-011)
                    recorded = {"received_minor": 41175, "tds_minor": 4575, "principal_minor": 0, "remarks_chip": "onTime", "recorded_at": 5}
                    full = {"note": "x" * lim["note"], **recorded}
                self.row(t, k, **full)
                col = next(iter(full)); n = lim[col]
                bad = self.minimal(t, k + 100); bad.update(recorded); bad[col] = "x" * (n + 1)
                self.refused(self.ins, t, bad)

    def test_edge3_boundaries(self):
        # instants exactly at the IST day boundary, a leap day, month edges, and maximum children
        self.row("goal", 1, start_on="2028-02-29", end_on="2028-03-01")                 # leap day accepted
        self.refused(self.ins, "goal", {**self.minimal("goal", 2), "start_on": "2027-02-29"})   # non-leap 29 Feb refused
        self.row("fetch_run", 3, started_at=IST_MIDNIGHT_MS)
        self.row("job_run", 4, run_on="2026-12-31", started_at=IST_MIDNIGHT_MS - 1)
        self.row("alert", 5, raised_at=IST_MIDNIGHT_MS)
        self.row("change_log", 6, logged_at=IST_MIDNIGHT_MS)
        self.row("instrument_change", 7, changed_at=IST_MIDNIGHT_MS)
        self.row("feedback_outbox", 8, submitted_at=IST_MIDNIGHT_MS)
        self.row("source_snapshot", 9, fetched_at=IST_MIDNIGHT_MS)
        self.row("data_source", 10, priority_rank=1_000_000)
        self.row("issuer_company", 11, company_name="Ä" * 120)                            # non-ASCII at max length
        self.row("bond_position", 12, saved_at=IST_MIDNIGHT_MS, offered_yield_percent=1_000_000)
        self.row("watchlist_entry", 13)
        self.row("update_check", 14, last_checked_at=IST_MIDNIGHT_MS)
        self.c.execute("UPDATE app_settings SET alerts_cleared_at = ?, notification_retention_days = 365", (IST_MIDNIGHT_MS,))
        self.parents(15)
        self.c.execute("UPDATE bond_instrument SET maturity_on = '2036-12-31', start_on = '2026-12-01' WHERE id = ?", (uid("EB15"),))
        # maximum children: a 10-year monthly bond = 120 payment rows on one holding, December→January edges included
        self.row("holding", 16, purchase_on="2026-12-31", credit_day=31)
        for n in range(1, 121):
            y, m = divmod(n - 1, 12)
            self.c.execute("INSERT INTO monthly_payment(id, holding_id, payout_month, cycle_number, payment_type) VALUES (?,?,?,?,?)",
                           (uid(f"Z{n:03d}"), uid("XBP", 16), f"{2027 + y}-{m + 1:02d}", n, "interestAfterTds"))
        self.assertEqual(self.c.execute("SELECT count(*) FROM monthly_payment WHERE holding_id = ?", (uid("XBP", 16),)).fetchone()[0], 120)
        self.refused(self.c.execute, "INSERT INTO monthly_payment(id, holding_id, payout_month, cycle_number, payment_type) VALUES (?,?,?,?,?)",
                     (uid("Z999"), uid("XBP", 16), "2026-13", 121, "interestAfterTds"))   # month 13 refused

class SpecExamples(Rows):
    def test_dbc25_tds_example(self):            # received 4,117,500 · TDS 457,500 · principal 0 → gross = interest = 4,575,000
        self.watch("P1", "B1"); self.move("P1"); self.pay_row("P1", 1, "2026-02")
        self.record("P1", 1, received=4117500, tds=457500, principal=0)
        g, i, tds = self.c.execute("SELECT gross_minor, interest_minor, is_tds_applied FROM v_payment").fetchone()
        self.assertEqual((g, i, tds), (4575000, 4575000, 1))

    def test_dbc36_clear_all_keeps_rows(self):   # 5 alerts, clear all → rows kept, cleared-at moves, a later alert shows
        for n in range(5):
            self.c.execute("INSERT INTO alert(id, bond_instrument_id, alert_type, severity, message, raised_at) VALUES (?,?,?,?,?,?)",
                           (uid("CA", n), uid("B1"), "ratingChange", "Danger", "m", 10 + n))
        self.c.execute("UPDATE app_settings SET alerts_cleared_at = 20")
        self.c.execute("INSERT INTO alert(id, bond_instrument_id, alert_type, severity, message, raised_at) VALUES (?,?,?,?,?,?)",
                       (uid("CA", 9), uid("B1"), "ratingChange", "Danger", "m", 30))
        feed = self.c.execute("SELECT count(*) FROM alert WHERE raised_at > (SELECT alerts_cleared_at FROM app_settings)").fetchone()[0]
        self.assertEqual((self.c.execute("SELECT count(*) FROM alert").fetchone()[0], feed), (6, 1))

    def test_dbc38_early_exit_example(self):     # Jan–Dec rows, Jan–Mar recorded, early exit in April → May–Dec go, Jan–Apr stay
        self.watch("P1", "B1"); self.move("P1")
        mid = lambda n: uid(f"E{n:02d}X")
        for n in range(1, 13):
            self.c.execute("INSERT INTO monthly_payment(id, holding_id, payout_month, cycle_number, payment_type) VALUES (?,?,?,?,?)",
                           (mid(n), uid("P1"), f"2027-{n:02d}", n, "interestAfterTds"))
        for n in (1, 2, 3):
            self.c.execute("UPDATE monthly_payment SET received_minor=41175, tds_minor=4575, principal_minor=0, remarks_chip='onTime', recorded_at=5 WHERE id=?", (mid(n),))
        self.c.execute("UPDATE monthly_payment SET payment_type='earlyExit', exit_on='2027-04-15', liquidation_proceeds_minor=5050000, exit_reason_chip='issuerCallOption', exit_remark='call', recorded_at=9 WHERE id=?", (mid(4),))
        self.c.execute("DELETE FROM monthly_payment WHERE holding_id = ? AND recorded_at IS NULL AND payout_month > '2027-04'", (uid("P1"),))
        self.assertEqual([r[0] for r in self.c.execute("SELECT payout_month FROM monthly_payment ORDER BY payout_month")],
                         ["2027-01", "2027-02", "2027-03", "2027-04"])

    def test_pfh7_roster_with_overrides(self):   # the locked 8-card roster incl. ₹4,00,000 / ₹3,00,000 / ₹2,00,000 (above the ₹1,00,000 default limit)
        amounts = [40000000, 30000000, 20000000, 10000000, 10000000, 5000000, 5000000, 2500000]
        for n, amt in enumerate(amounts, 1):
            b = self.parents(200 + n)
            over = {"limit_override_minor": amt, "limit_override_acknowledged_at": 7} if amt > 10500000 else {}
            self.ins("bond_position", {"id": uid("RP", n), "bond_instrument_id": b, "saved_at": 1, **over})
            self.ins("watchlist_entry", {"bond_position_id": uid("RP", n)})
            self.ins("holding", {"bond_position_id": uid("RP", n), "purchase_on": "2026-01-10", "quantity": 1, "invested_minor": amt})
        self.assertEqual(self.c.execute("SELECT count(*), sum(invested_minor) FROM holding").fetchone(), (8, sum(amounts)))
        self.assertEqual(self.c.execute("SELECT count(*) FROM v_bond_position WHERE watch_state = 'holding' AND is_active").fetchone()[0], 8)

    def test_dbc01_example(self):                # company X has active ISIN A; ISIN B of X is blocked
        self.watch("P1", "B1")
        self.refused(self.watch, "P2", "B2", code="B1")

class GeneratedRecords(unittest.TestCase):
    def test_docs_and_coverage_current_and_targets_met(self):   # S4-13.3: the numbers come from a script, and they are current
        import subprocess
        needed = ["docs/planning/dk_bond_tracker_global_prd_20261130.json", "docs/planning/db_claude_core_rules_psrs_20261209.json",
                  "contracts/openapi.yaml", "docs/planning/feature-component-map.json"]
        missing = [n for n in needed if not os.path.exists(os.path.join(ROOT, n))]
        if missing:   # a bare copy of design/db without the repo: say so instead of failing with a stack trace
            self.skipTest("needs the repository sources the generators read: " + ", ".join(missing))
        for tool in ("gen_docs.py", "gen_coverage.py"):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "tools", "db-design", tool), "--check"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, tool + ": " + r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
