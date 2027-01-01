"""Query-to-index map (backend checklist S5-L5-9.2): loads the DB lane's heavy 10-year volume
(tools/db-physical/p3_workload.py, random.seed(1), so the data is the same on every run), runs
EXPLAIN QUERY PLAN for every designed repository query and writes design/backend/data-access/query-index-map.json.
Timings are machine-dependent and are kept in the DB lane's P8 record, not here; plans are deterministic for
one SQLite version; --check compares everything except the SQLite version of this computer and the day in the head.
    python3 -B tools/be-design/gen_query_index_map.py          # write
    python3 -B tools/be-design/gen_query_index_map.py --check  # fresh | stale
"""
import contextlib, io, json, os, re, runpy, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt  # noqa: E402

W = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = lambda *a: os.path.join(W, *a)
OUT = P("design/backend/data-access/query-index-map.json")
VER = "1.6.0+failed-jobs-are-kept"

argv = sys.argv[:]
sys.argv = ["p3_workload.py", P("design/db/erd/physical_erd.json")]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(P("tools/db-physical/p3_workload.py"))
sys.argv = argv
c, U = g["c"], g["U"]
have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'view'")}
for name, text in [(m[1], m[0]) for m in re.finditer(r"CREATE VIEW (\w+) AS.*?;\n", open(P("design/db/schema.sql"), encoding="utf-8").read(), re.S)]:
    if name not in have: c.execute(text)

# (id, repository method, used by, SQL with named parameters, sample parameters, note)
Q = [
 ("R1", "issuer_company.find_by_normalised_name", "createBond, lookupIsin (DB Q1)",
  "SELECT id, issuer_code, company_name FROM issuer_company WHERE normalised_name = :n", {"n": "company 7"}, ""),
 ("R2", "bond_instrument.find_by_isin", "lookupIsin, createBond, applyLookup, triggerSync and refresh merges (DB Q9)",
  "SELECT id, issuer_company_id, bond_name FROM bond_instrument WHERE isin = :isin", {"isin": "INE0007070001"}, ""),
 ("R3", "monthly_payment.matrix_year", "getCashflowMatrix (DB Q2)",
  "SELECT holding_id, payout_month, principal_minor, received_minor FROM monthly_payment WHERE holding_id IN (SELECT bond_position_id FROM holding) AND payout_month > :y0 AND payout_month < :y1",
  {"y0": "2026-00", "y1": "2026-13"}, ""),
 ("R4", "monthly_payment.open_from_month", "getDashboard next payouts, getPayoutSchedule page (DB Q3, keyset)",
  "SELECT id, holding_id, payout_month, principal_minor FROM monthly_payment WHERE recorded_at IS NULL AND payout_month >= :from AND (payout_month, id) > (:k, :id) ORDER BY payout_month, id LIMIT :n",
  {"from": "2026-12", "k": "2026-12", "id": "", "n": 101}, "the index gives the order of the first sort key; only rows that tie on it are sorted by id (temporary b-tree for the last ORDER BY term), within the LIMIT"),
 ("R5", "monthly_payment.received_per_month", "getDashboard returns ledger (DB Q4)",
  "SELECT payout_month, sum(received_minor) FROM monthly_payment WHERE recorded_at IS NOT NULL GROUP BY payout_month", {},
  "full scan by design: every paid row is summed; an index was measured slower (DB P3 §3)"),
 ("R6", "monthly_payment.page_of_holding", "getPayments page (DB Q5, keyset)",
  "SELECT id, payout_month, cycle_number, received_minor FROM monthly_payment WHERE holding_id = :h AND (payout_month, id) > (:k, :id) ORDER BY payout_month, id LIMIT :n",
  {"h": U("P", 7), "k": "", "id": "", "n": 101}, ""),
 ("R7", "alert.feed_page", "getDashboard recentAlerts (DB Q6, keyset)",
  "SELECT id, alert_type, severity, title, raised_at FROM alert WHERE dismissed_at IS NULL AND raised_at > :cleared AND (raised_at, id) < (:k, :id) ORDER BY raised_at DESC, id DESC LIMIT :n",
  {"cleared": 0, "k": 9e18, "id": "~", "n": 51}, "the index gives the order of the first sort key; only rows that tie on it are sorted by id (temporary b-tree for the last ORDER BY term), within the LIMIT"),
 ("R8", "alert.purge_batch", "midnight_job_run alert retention (DB Q7, batch of 500)",
  "DELETE FROM alert WHERE rowid IN (SELECT rowid FROM alert WHERE raised_at < :before LIMIT 500)", {"before": 2000}, ""),
 ("R9", "change_log.history_page", "getBondHistory page (DB Q8, keyset)",
  "SELECT id, action_code, changed_field, old_value, new_value, logged_at FROM change_log WHERE bond_position_id = :p AND (logged_at, id) < (:k, :id) ORDER BY logged_at DESC, id DESC LIMIT :n",
  {"p": U("P", 7), "k": 9e18, "id": "~", "n": 101}, "the sort uses a temporary b-tree over the rows of one position (≤ ~100)"),
 ("R10", "fetch_run.last", "getSyncState, getDashboard top bar (DB Q10)",
  "SELECT id, started_at, finished_at, run_outcome FROM fetch_run ORDER BY started_at DESC LIMIT 1", {}, "walks uq_fetch_run_started_at from the newest end and stops after one row"),
 ("R11", "bond_position.linked_to_goal", "getGoalDetail linkedBonds (DB Q11)",
  "SELECT id, bond_instrument_id, planned_amount_minor FROM bond_position WHERE goal_id = :g LIMIT 500", {"g": U("G", 1)},
  "the heavy load has no goals, so ANALYZE makes the planner scan; with goals it uses ix_bond_position_goal_id (DB test_p3_indexes.py)"),
 ("R12", "bond_position.watched", "getBonds, view watching; the engine works out the status and cuts the pages by company (FEAT-022)",
  "SELECT p.id, p.bond_instrument_id, p.own_values, f.company_name, f.maturity_on FROM bond_position p JOIN v_bond_fact f ON f.bond_position_id = p.id JOIN v_bond_position v ON v.bond_position_id = p.id WHERE v.watch_state = 'watching' AND v.is_active ORDER BY p.saved_at, p.id",
  {}, "≤ 400 positions, all read once: the counts and the order need every row"),
 ("R13", "goal.page", "getGoals page (keyset)",
  "SELECT id, goal_name, monthly_amount_minor, start_on, end_on, goal_status FROM goal WHERE (start_on, id) > (:k, :id) ORDER BY start_on, id LIMIT :n",
  {"k": "", "id": "", "n": 101}, "≤ 20 goals (inputs §8): a scan is cheaper than any index"),
 ("R14", "bond_instrument.facts_page", "browseFacts page (keyset)",
  "SELECT id, isin, bond_name, credit_rating FROM bond_instrument WHERE (bond_name, id) > (:k, :id) ORDER BY bond_name, id LIMIT :n",
  {"k": "", "id": "", "n": 101}, "≤ 400 instruments: scan + sort"),
 ("R15", "search.entities", "searchEntities (LIKE with ESCAPE)",
  "SELECT b.id, b.isin, b.bond_name, i.company_name FROM bond_instrument b JOIN issuer_company i ON i.id = b.issuer_company_id WHERE b.bond_name LIKE :q ESCAPE '\\' OR b.isin LIKE :q ESCAPE '\\' OR i.company_name LIKE :q ESCAPE '\\' ORDER BY b.bond_name, b.id LIMIT :n",
  {"q": "%abc%", "n": 101}, "a contains-search cannot use a b-tree index; ≤ 400 instruments + 400 companies"),
 ("R16", "monthly_payment.update_versioned", "updatePayment (optimistic, S5-L1-1.4)",
  "UPDATE monthly_payment SET note = :note WHERE id = :id AND row_version = :v", {"note": "x", "id": U("M", 1), "v": 1}, ""),
 ("R17", "holding.update_versioned", "changes of a holding (primary key bond_position_id); updateBond refuses a bought bond",
  "UPDATE holding SET broker_ref = :r WHERE bond_position_id = :id AND row_version = :v", {"r": "x", "id": U("P", 7), "v": 1}, ""),
 ("R18", "job_run.claim", "every MaintenanceService job: midnight_job_run, watchlist_expiry, alert_rules, sync_on_the_auto_fetch_setting, update_check, feedback_outbox_retry (S5-L2-4.7)",
  "INSERT INTO job_run (id, job_type, run_on, started_at, created_at, updated_at) VALUES (:id, :t, :d, :now, :now, :now) ON CONFLICT (job_type, run_on) DO UPDATE SET run_outcome = 'running', attempt_number = attempt_number + 1, started_at = excluded.started_at, finished_at = NULL WHERE job_run.run_outcome = 'failed' OR (job_run.run_outcome = 'running' AND job_run.started_at < :stale_before)",
  {"id": "0" * 26, "t": "rawDataClear", "d": "2026-12-15", "now": 1, "stale_before": 0}, "an INSERT has no query plan; the conflict check uses uq_job_run_1 (job_type, run_on); 1 row changed = claimed, 0 = done or a fresh run is going (CX-S4-5)"),
 ("R19", "feedback_outbox.pending", "feedback_outbox_retry job, retryFeedback",
  "SELECT id, message_body, send_attempts FROM feedback_outbox WHERE send_status = 'pending' ORDER BY submitted_at LIMIT 50", {},
  "a few rows until sent (inputs §8): scan"),
 ("R20", "app_settings.get", "getPrefs, updatePrefs, autoFetchConsent, autoFetchSync, testEmailAlert, startGmailConnect, oauthCallback, disconnectGmail, getDashboard",
  "SELECT id, is_amounts_hidden, is_startup_amounts_hidden, row_version FROM app_settings LIMIT 1", {}, "single-row table (trigger ONE)"),
 ("R21", "app_settings.update_versioned", "updatePrefs, autoFetchConsent, oauthCallback, disconnectGmail (optimistic, S5-L1-1.4)",
  "UPDATE app_settings SET is_amounts_hidden = :h WHERE id = :id AND row_version = :v", {"h": 0, "id": "0" * 26, "v": 1}, ""),
 ("R22", "update_check.get", "getAbout, dismissUpdate, checkUpdates, update_check job",
  "SELECT id, check_status, latest_version, is_update_dismissed, row_version FROM update_check LIMIT 1", {}, "single-row table (trigger ONE)"),
 ("R23", "feedback_outbox.find_by_key", "sendFeedback replay (S5-L2-4.8)",
  "SELECT id, send_status FROM feedback_outbox WHERE idempotency_key = :k", {"k": "00000000-0000-4000-8000-000000000000"}, ""),
 ("R24", "app_settings.backup_state", "getPrefs, listBackups, createBackup, setExtraLock, removeExtraLock, disconnectDrive (the key, the address and the grant are in the SecretStore)",
  "SELECT id, is_drive_connected, last_backup_at, snapshot_status, last_backup_schema_version, last_backup_hash_algorithm, row_version FROM app_settings LIMIT 1", {}, "single-row table (trigger ONE)"),
 ("R25", "app_settings.update_backup_state", "createBackup, setExtraLock, removeExtraLock after the upload is checked (optimistic, S5-L1-1.4)",
  "UPDATE app_settings SET last_backup_at = :t, snapshot_status = :s, last_backup_schema_version = :n, last_backup_hash_algorithm = :a WHERE id = :id AND row_version = :v", {"t": 1, "s": "fresh", "n": 1, "a": "SHA-256", "id": "0" * 26, "v": 1}, ""),
 ("R26", "app.is_empty", "restoreBackup (BK-4): refused as soon as one bond or goal is saved",
  "SELECT EXISTS (SELECT 1 FROM bond_position) OR EXISTS (SELECT 1 FROM goal)", {}, "stops at the first row"),
 ("R27", "app.count_restored", "restoreBackup answer: number of bonds and goals",
  "SELECT (SELECT COUNT(*) FROM bond_position), (SELECT COUNT(*) FROM goal)", {}, "once per restore, at most some hundred rows: scan"),
 ("R28", "app_settings.set_drive_connected", "oauthCallback (Drive grant stored), disconnectDrive (the time of the last backup stays) (optimistic, S5-L1-1.4)",
  "UPDATE app_settings SET is_drive_connected = :c WHERE id = :id AND row_version = :v", {"c": 1, "id": "0" * 26, "v": 1}, ""),
 ("R29", "alert.feed", "getAlerts (FEAT-006): every alert that stands, the dangerous first; the engine cuts the page",
  "SELECT id, severity, raised_at, new_grade FROM alert WHERE dismissed_at IS NULL AND ended_at IS NULL ORDER BY CASE severity WHEN 'Danger' THEN 0 WHEN 'Mismatch' THEN 1 ELSE 2 END, raised_at DESC, id DESC", {},
  "every alert that stands is counted for the chips: scan and sort"),
 ("R30", "alert.open_lowerings", "createBond, lookupIsin, refreshWatchlist: the alerts of one bond that no later rating ended",
  "SELECT id, rating_agency, agency_name, new_grade, changed_on FROM alert WHERE bond_instrument_id = :b AND direction = 'downgrade' AND new_grade IS NOT NULL AND ended_at IS NULL ORDER BY raised_at, id", {"b": U("B", 7)},
  "a few alerts of one bond"),
 ("R31", "bond_instrument.watched_isins", "refreshWatchlist: the bond asked longest ago first",
  "SELECT DISTINCT b.isin, b.last_fetched_at FROM bond_instrument b JOIN v_bond_position v ON v.bond_instrument_id = b.id WHERE v.watch_state = 'watching' AND v.is_active ORDER BY coalesce(b.last_fetched_at, 0), b.isin", {},
  "≤ 400 positions, once for each Sync"),
 ("R32", "fetch_run.last_sync", "getSyncState after a start",
  "SELECT max(finished_at) FROM fetch_run WHERE trigger_code = 'refreshIcon' AND run_outcome <> 'failed'", {}, "once after a start: scan"),
 ("R33", "market_day.known_days", "getLiquidity, getBonds, the reading of the trading days",
  "SELECT trade_on, day_outcome, read_at FROM market_day", {}, "about 35 rows, all of them needed: scan"),
 ("R34", "market_trade.of_bonds", "getBonds, getWatchDetail, getLiquidity, lookupIsin: the trades of all asked bonds at once (FEAT-022)",
  "SELECT t.isin, t.trade_on, t.bonds_traded, t.value_minor, t.trades, t.last_price_minor FROM market_day d CROSS JOIN json_each(:i) a CROSS JOIN market_trade t ON t.trade_on = d.trade_on AND t.isin = a.value WHERE d.trade_on BETWEEN :a AND :b ORDER BY d.trade_on DESC",
  {"i": '["INE000A07018"]', "a": "2026-11-01", "b": "2026-12-18"}, "the scan is the list of the asked bonds; each trade is found by its key (day, ISIN)"),
 ("R35", "market_day.drop_before", "the reading of the trading days", "DELETE FROM market_day WHERE trade_on < :on", {"on": "2026-11-01"}, ""),
 ("R36", "app_settings.watchlist_sort", "getBonds without a sort: the order the owner chose (FEAT-045)",
  "SELECT watchlist_sort FROM app_settings", {}, "single-row table (trigger ONE)"),
 ("R37", "app_settings.keep_watchlist_sort", "setWatchSort (FEAT-045)",
  "UPDATE app_settings SET watchlist_sort = :s WHERE watchlist_sort <> :s", {"s": "company"}, "single-row table (trigger ONE)"),
 ("R38", "bond_instrument.read_bonds", "getBonds, getWatchDetail, createBond, updateBond, getWatchMonths and the merges: facts, first Save, last look and last Fetch of all asked bonds at once (FEAT-022, FEAT-047)",
  "SELECT b.isin, b.id, b.last_fetched_at, coalesce(b.changes_seen_at, 0), coalesce((SELECT min(p.saved_at) FROM bond_position p WHERE p.bond_instrument_id = b.id), 0), c.company_name, b.field_sources FROM bond_instrument b JOIN issuer_company c ON c.id = b.issuer_company_id WHERE b.isin IN (SELECT value FROM json_each(:i))", {"i": '["INE002A08534"]'}, "the scan is the list of the asked bonds; each bond is found by its ISIN"),
 ("R39", "instrument_change.changes_after", "getBonds, getWatchDetail: what the websites changed at all asked bonds, each after its own first Save (FEAT-022, FEAT-047)",
  "SELECT h.bond_instrument_id, h.changed_field, h.old_value, h.new_value, h.changed_at FROM json_each(:m) a JOIN instrument_change h ON h.bond_instrument_id = a.key AND h.changed_at > a.value ORDER BY h.bond_instrument_id, h.changed_at, h.id", {"m": '{"00000000000000000000000000": 0}'}, "the scan is the list of the asked bonds; the rows of each are found by an index"),
 ("R40", "bond_instrument.keep_seen", "markChangesSeen (FEAT-047)",
  "UPDATE bond_instrument SET changes_seen_at = max(:at, coalesce((SELECT max(h.changed_at) FROM instrument_change h WHERE h.bond_instrument_id = bond_instrument.id), 0)) WHERE isin = :i", {"at": 1, "i": "INE002A08534"}, "one row by its ISIN"),
 ("R41", "instrument_change.free_moment", "refreshBondFacts, triggerSync: a moment after the last change, look and Save (FEAT-047)",
  "SELECT max(coalesce((SELECT max(h.changed_at) FROM instrument_change h WHERE h.bond_instrument_id = b.id), 0), coalesce((SELECT min(p.saved_at) FROM bond_position p WHERE p.bond_instrument_id = b.id), 0), coalesce(b.changes_seen_at, 0)) FROM bond_instrument b WHERE b.id = :b", {"b": "0" * 26}, "only the rows of one bond"),
 ("R42", "instrument_rating.ratings_of", "getBonds, getWatchDetail and the merges: every rating of all asked bonds, as written (FEAT-022, FEAT-237)",
  "SELECT r.bond_instrument_id, r.id, s.source_code, r.statement_kind, r.first_seen_at, r.last_seen_at, r.grade FROM instrument_rating r LEFT JOIN data_source s ON s.id = r.data_source_id WHERE r.bond_instrument_id IN (SELECT value FROM json_each(:b)) ORDER BY r.bond_instrument_id, r.rowid", {"b": '["00000000000000000000000000"]'}, "the scans are the list of the asked bonds and the 17 websites; the ratings are found by an index"),
 ("R43", "saved_answer.find", "every operation with an Idempotency-Key: the answer of the first request (FEAT-118)",
  "SELECT request_digest, answer_status, answer_body, version_tag, location FROM saved_answer WHERE idempotency_key = :k", {"k": "00000000-0000-4000-8000-000000000000"}, ""),
 ("R44", "saved_answer.clean", "every operation with an Idempotency-Key: answers older than a day",
  "DELETE FROM saved_answer WHERE abs(:now - answered_at) > 86400000", {"now": 1}, "the writes of one day: scan"),
 ("R46", "saved_answer.forget", "deleteWatchBond: the answers that name the entry (DBC-32)",
  "DELETE FROM saved_answer WHERE instr(answer_body, :b) > 0", {"b": U("B", 7)}, "the writes of one day: scan"),
 ("R47", "failed_job.keep", "Sync and the reading of the trading days: a run that was given up",
  "INSERT INTO failed_job (job_key, job_type, attempt_number, error_code, failed_at) VALUES (:k, 'sync', 1, 'websites', :now) ON CONFLICT (job_key) DO UPDATE SET attempt_number = attempt_number + excluded.attempt_number, error_code = excluded.error_code, failed_at = excluded.failed_at", {"k": "00000000-0000-4000-8000-000000000000", "now": 1}, ""),
 ("R48", "failed_job.forget", "Sync and the reading of the trading days: a good run",
  "DELETE FROM failed_job WHERE job_type = 'sync'", {}, "a few rows: scan"),
 ("R49", "failed_job.clean", "start of the engine: rows older than 30 days",
  "DELETE FROM failed_job WHERE abs(:now - failed_at) > 2592000000", {"now": 1}, "a few rows: scan"),
]

def plan(sql, p):
    return " | ".join(r[3] for r in c.execute("EXPLAIN QUERY PLAN " + sql, p))

rows = []
for qid, method, used, sql, p, note in Q:
    pl = plan(sql, p)
    idx = sorted(set(re.findall(r"(?:INDEX|PRIMARY KEY) ?([a-z_0-9]*)", pl)) - {""})
    if "PRIMARY KEY" in pl or "INTEGER PRIMARY KEY" in pl: idx.append("primary key")
    scans = [x for x in pl.split(" | ") if x.startswith("SCAN ") and " USING " not in x]
    rows.append({"id": qid, "repository_method": method, "used_by": used, "sql": sql, "plan": pl,
                 "indexes": idx or ["none"], "full_scan": bool(scans), "why_ok": note or ("index lookup" if idx else "")})
bad = [r["id"] for r in rows if r["full_scan"] and not r["why_ok"]]
doc = {"id": "backend-query-index-map", "kind": "query_index_map", "title": "Every query of the engine with its plan and its index", "checkpoint": "S5-L5-9.2", "version": VER,
       "generated_by": "tools/be-design/gen_query_index_map.py",
       "data": "DB lane P3 heavy 10-year load (random.seed(1)): 400 companies / instruments / positions, 250 holdings × 120 months = 30,000 payments, ~5,400 alerts, 20,000 change-log rows",
       "sqlite": sqlite3.sqlite_version,
       "rule": "every repository query is listed here with its plan; a full scan needs a written reason; a new or changed query adds its row in the same change (S5-L3-5.12)",
       "queries": rows, "unexplained_full_scans": bad}
doc = rt.headed(OUT, doc)
text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
def alike(row):
    """The same row for each SQLite: 3.45 and older say RIGHT PART where newer ones say LAST TERM or LAST 2 TERMS."""
    return row | {"plan": re.sub(r"(?:LAST (?:\d+ )?TERMS?|RIGHT PART) OF ORDER BY", "PART OF ORDER BY", row["plan"])}

if "--check" in argv:   # --check FILE compares another copy, for the test
    file = argv[argv.index("--check") + 1] if argv[-1] != "--check" else OUT
    old = json.load(open(file, encoding="utf-8")) if os.path.exists(file) else {"queries": []}
    before = {r["id"]: alike(r) for r in old["queries"]}
    other = [r["id"] for r in rows if before.get(r["id"]) != alike(r)]
    # another SQLite always gets the day of today from headed(); the day must stand there, but which one it is says nothing
    day = {"updatedOn": bool(old.get("updatedOn"))}
    same = not other and old | day | {"sqlite": "", "queries": len(before)} == doc | {"updatedOn": True, "sqlite": "", "queries": len(rows)}
    print("fresh" if same else f"stale (SQLite {sqlite3.sqlite_version}, rows: {', '.join(other) or 'the head'})", "| unexplained full scans:", len(bad))
    for r in rows:
        if r["id"] in other[:3]:
            print(f"  {r['id']} now: {r['plan']}")
    sys.exit(0 if same and not bad else 1)
open(OUT, "w", encoding="utf-8").write(text)
print(len(rows), "queries | unexplained full scans:", bad)
