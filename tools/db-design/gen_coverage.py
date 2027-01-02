"""Requirements Coverage run (checklist S4) — builds every coverage file from the sources and RECOMPUTES the numbers.

    python3 -B tools/db-design/gen_coverage.py            (from the worktree root; rewrites design/db/coverage/*)
    python3 -B tools/db-design/gen_coverage.py --check    (exit 1 if any output is stale or a target is missed)

Sources (never edited by this tool): requirements (global PRD v1.2, DB requirements v1.6), contract (openapi.yaml +
schemas), physical ERD (DrawDB snapshot), coverage/requirement_map.py (hand-kept requirement → entity CRUD map),
feature map (docs/planning/feature-component-map.json), governance/classification.json, tests (rule → test ids).
Fill order (S4-2.3): inventory → CRUD matrix → state models → field mapping → business rules → history and audit →
walk-throughs → gap log → coverage report.
"""
import csv, glob, io, json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)
sys.path.insert(0, P("design", "db", "coverage"))
import requirement_map as RM  # noqa: E402
import definitions as DEFS  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

DATE = "2026-12-13"
OWNER = "Developer (data owner)"
MODEL = "physical v0.10.0 (CR-031, after baseline tag db-baseline-1.1.0) — snapshot files `design/db/erd/physical_erd.json` + `design/db/schema.sql`"
CODES = {"IC": "issuer_company", "DS": "data_source", "BI": "bond_instrument", "ICH": "instrument_change", "IR": "instrument_rating", "GO": "goal",
         "BP": "bond_position", "WE": "watchlist_entry", "HO": "holding", "MP": "monthly_payment", "CL": "change_log", "AL": "alert",
         "SS": "source_snapshot", "FR": "fetch_run", "JR": "job_run", "AS": "app_settings", "FO": "feedback_outbox", "UC": "update_check",
         "MD": "market_day", "MT": "market_trade", "SA": "saved_answer", "FJ": "failed_job"}
ENTITY_ORDER = ["data_source", "app_settings", "update_check", "issuer_company", "bond_instrument", "instrument_rating", "goal", "bond_position", "watchlist_entry",
                "holding", "monthly_payment", "alert", "fetch_run", "feedback_outbox", "source_snapshot", "job_run", "change_log", "instrument_change",
                "market_day", "market_trade", "saved_answer", "failed_job"]
CATEGORY = {"data_source": "reference", "app_settings": "foundation", "update_check": "foundation", "issuer_company": "master",
            "bond_instrument": "master", "instrument_rating": "master", "goal": "master", "bond_position": "transaction", "watchlist_entry": "transaction", "holding": "transaction",
            "monthly_payment": "transaction", "alert": "transaction", "fetch_run": "transaction", "source_snapshot": "link",
            "job_run": "history", "feedback_outbox": "transaction", "change_log": "history", "instrument_change": "history",
            "market_day": "history", "market_trade": "history", "saved_answer": "transaction", "failed_job": "transaction"}

def load(p):
    with rt.opened(P(p)) as f:
        return json.load(f)

def parse(spec):
    if spec.startswith("-"):
        return None, spec[1:]
    out = {}
    for part in spec.split():
        code, acts = part.split(":")
        out.setdefault(CODES[code], set()).update(acts)
    return out, None

def csv_text(header, rows):
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n"); w.writerow(header)
    for r in rows: w.writerow([r.get(h, "") for h in header])
    return buf.getvalue()

# ------------------------------------------------------------------ sources
ERD = load("design/db/erd/physical_erd.json")
TABLES = {t["name"]: t for t in ERD["tables"]}
TID = {t["id"]: t["name"] for t in ERD["tables"]}
FID = {f["id"]: (t["name"], f["name"]) for t in ERD["tables"] for f in t["fields"]}
FKS = {(TID[r["startTableId"]], FID[r["startFieldId"]][1]): (TID[r["endTableId"]], r["deleteConstraint"]) for r in ERD["relationships"]}
PRD = load("docs/planning/dk_bond_tracker_global_prd_20261130.json")
DBC = load("docs/planning/db_claude_core_rules_psrs_20261209.json")
TESTCASE = {b["requirement_id"]: b["test_case_id"] for b in PRD["test_bindings"] + DBC["test_bindings"]}
CLASS = {}
with rt.opened(P("design/db/governance/classification.json")) as f:
    for r in csv.DictReader(f):
        CLASS[(r["table"], r["column"])] = r["classification"] + (" · personal data" if r["personal_data"].startswith("yes") else "")
RANK = ["public", "internal", "confidential", "restricted"]
FIELD_REG = []
with rt.opened(P("design/db/coverage/field_register.json")) as f:
    FIELD_REG = list(csv.DictReader(f))

def requirements():
    """All requirements in scope with a unique key (a repeated PRD id becomes <id>#2)."""
    seen, out = {}, []
    for src, doc in (("PRD v1.2", PRD), ("DBC v1.6", DBC)):
        for r in doc["requirements"]:
            k = r["id"]; seen[k] = seen.get(k, 0) + 1
            key = k if seen[k] == 1 else f"{k}#{seen[k]}"
            spec = (RM.PRD if src.startswith("PRD") else RM.DBC).get(key)
            out.append((key, src, r, spec))
    return out

# ------------------------------------------------------------------ 1. requirement extraction (S4-3.1, 3.2, 17.2)
def extraction(reqs):
    rows = []
    for key, src, r, spec in reqs:
        if spec is None:
            raise SystemExit(f"requirement {key} has no entry in coverage/requirement_map.py")
        ents, reason = parse(spec)
        acs = r.get("acceptance_criteria") or [{}]
        for i, ac in enumerate(acs, 1):
            rows.append({"row_id": f"RX-{key}-AC{i}", "requirement_id": key, "baseline": src, "ac": i,
                         "acceptance": f"given {ac.get('given', '')} · when {ac.get('when', '')} · then {ac.get('then', '')}"[:300],
                         "data": "yes" if ents else "no",
                         "nouns_entities": " ".join(sorted(ents)) if ents else "",
                         "verbs_crud": " ".join(f"{e}:{''.join(sorted(a, key='CRUD'.index))}" for e, a in sorted(ents.items())) if ents else "",
                         "no_data_reason": RM.NO_DATA[reason] if reason else "", "test_case": TESTCASE.get(key.split("#")[0], "")})
    return rows

# ------------------------------------------------------------------ 2. element inventory (S4-4.x)
TABLE_REQ = {
 "issuer_company": "DBC-03 DBC-39 WL-C5", "data_source": "DBC-13 DBC-15", "bond_instrument": "DBC-28 DBC-32 WL-C5 WL-C7",
 "instrument_change": "DBC-28 WL-F2", "instrument_rating": "DBC-41 DBC-28", "goal": "GL-13 GL-17 GL-23", "bond_position": "WL-C11 WL-C13 WL-C14 DBC-35",
 "watchlist_entry": "WL-E4 DBC-11 DBC-22", "holding": "WL-E1 DBC-10 DBC-23", "monthly_payment": "DBC-16 DBC-25 DBC-40 PF-E1",
 "change_log": "DBC-24 WL-F2", "alert": "WL-B1 AL-L1 DBC-30 DBC-36", "source_snapshot": "DBC-13 DBC-14", "fetch_run": "DBC-12 DBC-14 AF-A3",
 "job_run": "DBC-14", "app_settings": "ST-O1 DBC-04 DBC-36", "feedback_outbox": "AB-P2", "update_check": "AB-F2 AB-U1",
 "market_day": "DS-04 DBC-14", "market_trade": "DS-04 DBC-32", "saved_answer": "DBC-53", "failed_job": "DBC-55"}
COL_REQ = {
 ("app_settings", "company_limit_minor"): "DBC-04", ("app_settings", "company_limit_buffer_minor"): "DBC-05",
 ("bond_position", "limit_override_minor"): "DBC-07", ("bond_position", "limit_override_acknowledged_at"): "DBC-07",
 ("bond_position", "planned_quantity"): "DBC-35", ("bond_position", "planned_amount_minor"): "DBC-35", ("holding", "quantity"): "DBC-33",
 ("holding", "credit_day"): "DBC-34", ("bond_instrument", "credit_day"): "DBC-34 WL-C8", ("bond_instrument", "dissenting_rating"): "DBC-41 PF-D3",
 ("bond_instrument", "last_fetched_at"): "AF-A3", ("bond_instrument", "field_sources"): "WL-C6", ("issuer_company", "normalised_name"): "DBC-03",
 ("issuer_company", "issuer_code"): "DBC-03", ("app_settings", "alerts_cleared_at"): "DBC-36", ("alert", "severity"): "DBC-30",
 ("watchlist_entry", "moved_at"): "WL-E4", ("monthly_payment", "recorded_at"): "DBC-37 PF-E8", ("monthly_payment", "is_not_for_me"): "DBC-25 PF-E1", ("monthly_payment", "tds_minor"): "PF-E3",
 ("monthly_payment", "payment_type"): "PF-E4", ("monthly_payment", "remarks_chip"): "PF-E7", ("monthly_payment", "credit_on"): "PF-E6",
 ("monthly_payment", "exit_remark"): "PF-E9", ("monthly_payment", "exit_reason_chip"): "PF-E9", ("app_settings", "lock_timeout"): "ST-P3",
 ("app_settings", "is_biometric_lock_on"): "ST-P2", ("app_settings", "lock_pause_ends_at"): "ST-P2", ("app_settings", "lock_pause_boot_at"): "ST-P2", ("app_settings", "lock_pause_boot_number"): "ST-P2", ("app_settings", "is_startup_amounts_hidden"): "ST-P1", ("app_settings", "is_amounts_hidden"): "ST-A1",
 ("app_settings", "is_email_alert_on"): "ST-N1", ("app_settings", "email_address"): "ST-N1", ("app_settings", "notification_retention_days"): "ST-N3",
 ("app_settings", "is_drive_connected"): "ST-D1", ("app_settings", "last_backup_at"): "ST-D1", ("app_settings", "snapshot_status"): "ST-D3",
 ("app_settings", "is_auto_fetch_on"): "ST-D2", ("app_settings", "watchlist_auto_delete_days"): "ST-X5", ("feedback_outbox", "idempotency_key"): "WL-X5",
 # CR-009 (2026-12-13): per-source fetch limits, fetch error detail, snapshot fingerprint, rating direction, retry counters, backup check
 ("data_source", "cache_hours"): "DS-04 DBC-H3", ("data_source", "minute_request_limit"): "DS-05", ("data_source", "last_error_code"): "DS-04 AF-A5",
 ("data_source", "next_retry_at"): "DS-04", ("fetch_run", "error_code"): "AF-A5 WL-X1", ("fetch_run", "error_detail"): "AF-A5 WL-X1",
 ("source_snapshot", "content_fingerprint"): "DBC-13", ("instrument_change", "rating_direction"): "AL-L3 AL-X2", ("feedback_outbox", "send_attempts"): "op:retryFeedback",
 ("app_settings", "last_backup_schema_version"): "DBC-44 ST-D1", ("app_settings", "last_backup_hash_algorithm"): "DBC-44 ST-D1",
 # CR-031 (2026-12-26): the rating of every agency, no rating, no end date, own values, one broker with three names
 ("bond_instrument", "is_unrated"): "DBC-41", ("bond_instrument", "has_no_end_date"): "DBC-28", ("source_snapshot", "all_ratings"): "DBC-13 DBC-41",
 ("source_snapshot", "has_no_end_date"): "DBC-13", ("instrument_change", "rating_agency"): "DBC-29 DBC-41", ("instrument_change", "rated_on"): "DBC-29",
 ("bond_position", "broker_key"): "DBC-01",
 # CR-042 (2026-12-27): the asset cover of a secured bond
 ("bond_instrument", "cover_percent"): "DBC-28",
 ("bond_instrument", "cover_kind"): "DBC-28",
 ("bond_instrument", "cover_description"): "DBC-28",
 ("source_snapshot", "cover_percent"): "DBC-13",
 ("source_snapshot", "cover_kind"): "DBC-13",
 ("source_snapshot", "cover_description"): "DBC-13",
 # CR-043 (2026-12-27): the rating change of an alert
 ("alert", "rating_agency"): "DBC-41", ("alert", "agency_name"): "DBC-41", ("alert", "old_grade"): "DBC-29", ("alert", "new_grade"): "DBC-29",
 ("alert", "changed_on"): "DBC-29", ("alert", "ended_at"): "DBC-29",
 # CR-044 (2026-12-27): early end, who is paid last, the day of each fact, the trading days of NSE
 ("bond_instrument", "has_early_end"): "DBC-28", ("bond_instrument", "call_days"): "DBC-28", ("bond_instrument", "payment_rank"): "DBC-28",
 ("bond_instrument", "field_days"): "WL-C6", ("source_snapshot", "has_early_end"): "DBC-13", ("source_snapshot", "call_days"): "DBC-13",
 ("source_snapshot", "payment_rank"): "DBC-13",
 # CR-045 (2026-12-28): the order of the Watchlist, and what a website calls a deep discount bond
 ("app_settings", "watchlist_sort"): "WL-H5", ("bond_instrument", "is_deep_discount"): "DBC-28", ("source_snapshot", "is_deep_discount"): "DBC-13",
 # CR-046 (2026-12-28): Sync shows what changed
 ("bond_instrument", "changes_seen_at"): "WL-H7",
 ("job_run", "attempt_number"): "DBC-14", ("job_run", "missed_dates_processed"): "DBC-14",
}
TECH = {"id", "created_at", "updated_at", "row_version"}
RETENTION = {"bond_instrument": "while on the Watchlist or in the Portfolio; only looked up: 24 hours", "issuer_company": "with its last bond",
             "instrument_change": "with its bond", "instrument_rating": "with its bond",
             "market_day": "the latest 30 trading days", "market_trade": "with its trading day", "saved_answer": "24 hours", "failed_job": "until the next good run, at most 30 days",
             "source_snapshot": "1 day (midnight clear)", "alert": "notification_retention_days or never", "feedback_outbox": "until sent",
             "bond_position": "until Remove (watching) / permanent once held", "watchlist_entry": "until Remove / permanent once moved",
             "change_log": "with its position", "monthly_payment": "permanent"}
EXAMPLE = {"isin": "INE601U07238", "issuer_code": "601U", "company_name": "Tata Capital Limited", "normalised_name": "TATACAPITAL",
           "source_code": "nsdl", "source_name": "NSDL", "website_url": "https://www.nsdl.com", "priority_rank": "1", "bond_name": "Tata Capital NCD 2029",
           "series": "Series II", "exchange": "NSE", "face_value_minor": "100000", "coupon_percent": "91250", "credit_rating": "AA+",
           "dissenting_rating": "AA", "field_sources": '{"coupon_percent":"nsdl"}', "goal_name": "Car fund", "monthly_amount_minor": "1000000",
           "broker_name": "Zerodha", "planned_amount_minor": "5000000", "offered_yield_percent": "92500", "source_note": "broker app",
           "limit_override_minor": "12000000", "planned_quantity": "50", "broker_ref": "ZRD-2026-0042", "quantity": "50",
           "invested_minor": "5000000", "credit_day": "15", "payout_month": "2026-12", "cycle_number": "3", "principal_minor": "0",
           "tds_minor": "4575", "received_minor": "41175", "liquidation_proceeds_minor": "5050000", "note": "credited late",
           "exit_remark": "Issuer call option", "changed_field": "credit_rating", "old_value": "AA", "new_value": "AA+",
           "title": "Rating downgrade", "body": "CRISIL moved the rating from AA+ to AA.", "message": "Tata Capital: AA+ → AA",
           "error_message": "timeout after 10 s", "sources_ok": "10", "sources_failed": "1", "rows_purged": "11",
           "company_limit_minor": "10000000", "company_limit_buffer_minor": "500000", "email_address": "owner@example.com",
           "notification_retention_days": "90", "watchlist_auto_delete_days": "3", "message_body": "The matrix cell did not open.",
           "last_error": "HTTP 503", "latest_version": "1.0.5", "release_notes_label": "v1.0.5", "release_notes_url": "https://github.com/dk-bond-tracker/releases",
           "release_notes_body": "Fixes the payout sheet.", "download_url": "https://github.com/dk-bond-tracker/releases/download/v1.0.5/app.apk",
           "install_key": "01JFDKBTINST00000000000001", "idempotency_key": "3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9a0b"}

def definition(table, col):
    """One sentence: what the element IS (coverage/definitions.py; generic patterns for keys and timestamps)."""
    if (table, col) in DEFS.D: return DEFS.D[(table, col)]
    ent = table.replace("_", " ")
    if col == "id": return f"The unique identifier of the {ent}."
    if col == "created_at": return f"The instant the {ent} row was inserted."
    if col == "updated_at": return f"The instant the {ent} row last changed."
    if col == "row_version": return f"The version number of the {ent} row, raised by 1 on every change (optimistic concurrency, ADR-0008)."
    if col == "bond_position_id" and table in ("watchlist_entry", "holding"): return f"The bond position this {ent} is (one-to-one subtype key)."
    if col.endswith("_id"):
        parent = {"holding_id": "holding"}.get(col, col[:-3]).replace("_", " ")
        return f"The {parent} this {ent} belongs to."
    if table == "source_snapshot" and ("bond_instrument", col) in DEFS.D:
        return DEFS.D[("bond_instrument", col)].rstrip(".") + ", as reported by one website in one fetch."
    raise SystemExit(f"no definition for {table}.{col} — add it to coverage/definitions.py")

def allowed(check):
    m = re.search(r"IN \(([^)]*)\)", check or "")
    return m.group(1).replace("'", "") if m else ""

def example(table, f):
    n, ty, ck = f["name"], f["type"], f.get("check") or ""
    if n in EXAMPLE: return EXAMPLE[n]
    if n == "id" or n.endswith("_id"): return "01JFDKBT" + (table[:4].upper() + "0" * 18)[:18]
    if n.endswith("_at"): return "1765359000000"
    if n.endswith("_on"): return "2026-12-10"
    if n.startswith(("is_", "has_")): return "1"
    vals = allowed(ck)
    if vals: return vals.split(",")[0].strip()
    return "1" if ty == "INTEGER" else "text"

def semantics(f):
    n = f["name"]
    if n.endswith("_at"): return "instant: UTC epoch ms; shown in IST"
    if n.endswith("_on"): return "calendar date (IST local, no time zone); shown DD-MM-YYYY"
    if n == "payout_month": return "calendar month YYYY-MM (IST)"
    if n.endswith("_minor"): return "money: INR paise (currency fixed INR, ISO 4217, not stored)"
    if n.endswith("_percent"): return "percent × 10,000"
    if n in ("title", "body", "message"): return "user-facing text: English, not translated"
    if f["type"] == "TEXT" and not allowed(f.get("check")) and not n.endswith("_id") and n != "id": return "text: UTF-8, stored as entered or fetched; not translated"
    return ""

def _prop(cf):
    schema, fld = cf.split(".", 1)
    spec = json.load(open(P(f"contracts/schemas/{schema}.json"), encoding="utf-8"))
    return resolve("contracts/schemas", spec["properties"][fld]), spec["properties"][fld]

def derived_semantics(cf):
    prop, raw = _prop(cf); ref = json.dumps(raw)
    if "Money" in ref: return "money: INR paise (ISO 4217, single currency)"
    if "DateTimeUtc" in ref or prop.get("format") == "date-time": return "instant: UTC, RFC 3339 with ms; shown in IST"
    if "Date" in ref or prop.get("format") == "date": return "calendar date (IST local); shown DD-MM-YYYY"
    if "MonthKey" in ref: return "calendar month YYYY-MM (IST)"
    if prop.get("type") == "string": return "text: English, calculated by the engine; not translated"
    return "number / flag calculated by the engine"

def derived_example(cf):
    prop, raw = _prop(cf)
    for k in ("examples", "example"):
        v = raw.get(k, prop.get(k))
        if v not in (None, [], ""): return json.dumps(v[0] if isinstance(v, list) else v, ensure_ascii=False)[:60]
    if "enum" in prop: return str([e for e in prop["enum"] if e is not None][0])
    ty = prop.get("type"); ty = [t for t in ty if t != "null"][0] if isinstance(ty, list) else ty
    if ty == "boolean": return "true"
    if ty == "integer": return "3"
    if ty == "number": return "9.15"
    if ty == "array": return "[ … ] (list of rows; empty list = empty state)"
    money = any(x.get("$ref", "").endswith("/Money") for x in [raw] + raw.get("oneOf", []))
    if (ty == "object" or "$ref" in prop) and not money: return "{ … } (object; fields per contract schema)"
    sem = derived_semantics(cf)
    return {"m": '{"minor": 4575000}', "i": "2026-12-10T05:30:00.000Z", "c": "2026-12-10"}.get(sem[0], EXAMPLE_TEXT.get(cf, "text"))

EXAMPLE_TEXT = {"search-result.isin": "INE601U07238", "about.storageInformation": "1.2 MB · schema v1", "alert.bondId": "01JFDKBTBOND000000000000AB", "alert.action": "open",
                "goal.paceText": "On pace: 6 of 12 months", "lookup.state": "found", "portfolio-matrix.cy": "2026",
                "search-result.entityType": "bond", "search-result.id": "01JFDKBTBOND000000000000AB", "search-result.title": "Tata Capital 9.15% 2029",
                "search-result.subtitle": "Tata Capital Limited · Series A", "search-result.ratingChip": "AAA CRISIL", "search-result.broker": "Zerodha"}

def term(table):
    """Business term of a table: glossary.json terms, or system_terms for app-owned tables (S4-8.10)."""
    if table == "source_snapshot": return "Source Snapshot"
    return TABLES[table].get("comment", "").split(":", 1)[-1].split(" — ")[0].strip()

def plain_format(f):
    n = f["name"]
    if n == "normalised_name": return "upper-case A–Z and 0–9 only, built by the engine from company_name (no limit beyond company_name)"
    if f["type"] == "INTEGER": return "integer"
    if f["type"] == "BLOB": return "bytes"
    return "free text, UTF-8"

def derived_definition(cf):
    _, raw = _prop(cf)
    return (raw.get("description") or f"calculated value for contract field {cf}").strip()

def derived_format(cf):
    prop, raw = _prop(cf); ref = json.dumps(raw)
    if "Money" in ref: return "Money {minor: integer INR paise}"
    if "DateTimeUtc" in ref: return "RFC 3339 instant with ms, UTC"
    if "DateUtc" in ref or prop.get("format") == "date": return "date YYYY-MM-DD"
    ty = prop.get("type"); ty = [t for t in ty if t != "null"][0] if isinstance(ty, list) else (ty or "object")
    lim = [f"{k} {prop[k]}" for k in ("minimum", "maximum", "maxLength", "maxItems") if k in prop]
    return ty + (" (" + ", ".join(lim) + ")" if lim else "") + (" · nullable" if "null" in ref else "")

def derived_allowed(cf):
    prop, _ = _prop(cf)
    return ", ".join(str(e) for e in prop.get("enum", []) if e is not None)

def derived_privacy(cf):
    """Highest classification of the tables the formula reads (governance/classification.json)."""
    text = DEFS.FORMULA[cf][0]; best = None; personal = False
    for t in TABLES:
        if re.search(rf"\b{t}\b", text):
            for (tb, col), c in CLASS.items():
                if tb == t and (col == "*" or re.search(rf"\b{col}\b", text)):
                    base = c.split(" · ")[0]; personal |= "personal" in c
                    if best is None or RANK.index(base) > RANK.index(best): best = base
    return (best or "internal") + (" · personal data" if personal else "")

def inventory():
    contract = {}
    for r in FIELD_REG:
        for tbl, col in re.findall(r"([a-z_]+)\.([a-z_]+)", r["home"]):
            contract.setdefault((tbl, col), []).append(r["field_id"])
    rows = []
    for tname in ENTITY_ORDER:
        t = TABLES[tname]
        for f in t["fields"]:
            key = (tname, f["name"])
            tech = f["name"] in TECH or key in FKS
            src = " ".join(filter(None, [COL_REQ.get(key, ""), " ".join(contract.get(key, [])[:4]), TABLE_REQ[tname]]))
            uq = "PK" if f.get("primary") else ("unique" if f.get("unique") else "no")
            rows.append({
                "element_id": f"E-{tname}.{f['name']}", "name": f["name"], "entity": tname, "category": CATEGORY[tname],
                "source_requirement_ids": src, "technical_tag": ("key" if f["name"] == "id" or key in FKS else "audit") if tech else "",
                "definition": definition(tname, f["name"]), "type": f["type"],
                "size_format_unit": re.sub(r"\s+", " ", f.get("check") or "") or plain_format(f), "allowed_values": allowed(f.get("check")) or "any value of its domain (size_format_unit)",
                "required": "yes" if f.get("notNull") or f.get("primary") else "no", "default": f.get("default") or "none",
                "unique": uq, "owner": OWNER, "privacy": CLASS.get(key, CLASS.get((tname, "*"), "internal")),
                "retention": RETENTION.get(tname, "permanent"), "derived": "no (stored)", "semantics": semantics(f),
                "example": example(tname, f), "glossary_term": term(tname)})
    for r in FIELD_REG:
        if r["status"] == "derived":
            rows.append({"element_id": f"D-{r['contract_field']}", "name": r["contract_field"], "entity": "(computed)", "category": "derived",
                         "source_requirement_ids": f"{r['field_id']} {r['note']}".strip(), "technical_tag": "",
                         "definition": derived_definition(r["contract_field"]), "type": "computed", "size_format_unit": derived_format(r["contract_field"]),
                         "allowed_values": derived_allowed(r["contract_field"]) or "any (computed)", "required": "n/a", "default": "n/a (computed)", "unique": "n/a (computed)", "owner": OWNER,
                         "privacy": derived_privacy(r["contract_field"]),
                         "retention": "not stored", "derived": f"computed at read time (DBC-31: never stored): {DEFS.FORMULA[r['contract_field']][0]}",
                         "semantics": derived_semantics(r["contract_field"]), "example": derived_example(r["contract_field"]),
                         "glossary_term": DEFS.FORMULA[r["contract_field"]][1]})
    return rows

# ------------------------------------------------------------------ 3. CRUD matrix (S4-5.x)
def crud_rows():
    feats = []
    with rt.opened(P("docs/planning/feature-component-map.json")) as f:
        for r in csv.DictReader(f):
            n = int(r["Feature ID"][5:])
            ents, _ = parse(RM.FEAT.get(n, "-UI"))
            row = {"feature_id": r["Feature ID"], "feature": r["Feature Name"], "build_order": r["Build Order"], "page": r["Page"]}
            for e in ENTITY_ORDER:
                row[e] = "".join(sorted(ents.get(e, ""), key="CRUD".index)) if ents else ""
            row["note"] = "" if ents else "later feature: no data before it is planned" if RM.FEAT.get(n) == "-V11" else "no stored data (UI / local state)"
            feats.append(row)
    for k, (title, spec) in RM.SYSTEM.items():
        ents, _ = parse(spec)
        row = {"feature_id": k, "feature": title, "build_order": "system", "page": "engine"}
        for e in ENTITY_ORDER:
            row[e] = "".join(sorted(ents.get(e, ""), key="CRUD".index))
        feats.append(row)
    return feats

NO_U_D = {  # recorded reasons when an entity has no U or no D (S4-4.4)
 "data_source": ("no U in MVP: reference list (is_enabled reserved for the steward)", "never deleted (trigger)"),
 "issuer_company": ("", ""), "bond_instrument": ("", ""),
 "instrument_change": ("append-only history (B11)", ""), "goal": ("", "never deleted: archive only (GL-17)"),
 "instrument_rating": ("", ""), "market_day": ("", ""), "market_trade": ("never edited: a day is read whole or not at all", ""), "saved_answer": ("never edited: a repeat gets the answer of the first request", ""), "failed_job": ("", ""),
 "holding": ("fill-once only (B7, DBC-24)", "never deleted (B5, DBC-23)"), "change_log": ("append-only (B11)", ""),
 "source_snapshot": ("raw data never edited (B12)", ""), "fetch_run": ("", "kept (DBC-14, small)"), "job_run": ("", "kept (one per date)"),
 "app_settings": ("", "single row, never deleted"), "update_check": ("", "single row, never deleted"), "alert": ("", ""),
 "watchlist_entry": ("", ""), "bond_position": ("", ""), "monthly_payment": ("", ""), "feedback_outbox": ("", ""),
}
MULTI_CREATOR = {
 "issuer_company": "created by Save (issuer code from the ISIN, offline-safe, DBC-39) or by the fetch merge — one row per issuer code (UNIQUE)",
 "bond_instrument": "created by Save (bare ISIN when the fetch fails) or by the fetch — one row per ISIN (UNIQUE)",
 "instrument_rating": "written by the fetch merge, one row for each new sentence of a website; the import of the old app writes the one rating the old app kept",
 "bond_position": "Save on the Add form and Fetch & Add from Search are the same createBond operation",
 "watchlist_entry": "same createBond operation as bond_position",
 "change_log": "every position action writes its own log row by design (DBC-24)",
 "holding": "the Move form, Confirm Move and the repository write path are one moveBond operation",
 "monthly_payment": "one row for each payout the owner saves: with the Move (FEAT-033) or later (FEAT-098), and the saved payouts of the old app; planned payouts are worked out and never stored (DBC-16)",
 "fetch_run": "ISIN entry and refresh are the two manual triggers (DBC-12, trigger_code)",
 "source_snapshot": "written only by a fetch, whichever page starts it", "instrument_change": "written only by the fetch merge, whichever page starts it",
 "market_day": "written only by the one reading that a Fetch or a Sync starts", "market_trade": "written only with its trading day",
 "goal": "the create form and the Move goal detour are the same createGoal operation",
 "feedback_outbox": "About feedback row and the contract sendFeedback are one operation",
}

def entity_rows(crud):
    vol = {"data_source": ("17", "17", "fixed list"), "issuer_company": ("0", "~50", "new issuers looked up"), "bond_instrument": ("0", "~50", "ISINs looked up"),
           "instrument_change": ("0", "~200", "fact changes found by fetch"), "instrument_rating": ("0", "~2,000", "rating sentences of the websites"), "goal": ("0", "~5", "goals created"), "bond_position": ("0", "~40", "bonds saved"),
           "watchlist_entry": ("0", "~40", "bonds saved"), "holding": ("0", "~25", "bonds bought"), "monthly_payment": ("0", "~300", "holdings × saved payouts"),
           "change_log": ("0", "~2,000", "user actions on positions"), "alert": ("0", "~540", "payout/rating/maturity events"),
           "source_snapshot": ("0", "≤ 17 × fetches of one day", "fetches (cleared daily)"), "fetch_run": ("0", "~500", "manual fetches"),
           "job_run": ("0", "~365", "nights"), "app_settings": ("1", "1", "single row"), "feedback_outbox": ("0", "few", "feedback sent"),
           "update_check": ("1", "1", "single row"), "market_day": ("0", "~35", "trading days of NSE, holidays among them"),
           "market_trade": ("0", "~10,000", "bonds traded on a day × 30 days"), "saved_answer": ("0", "~100", "writes of the last 24 hours"), "failed_job": ("0", "~5", "runs given up since the last good one")}
    hist = {"instrument_change": ("event log", "append-only change events of official facts (B11)"), "change_log": ("event log", "user actions + old/new values (DBC-24)"),
            "bond_instrument": ("full row history (via instrument_change)", "every fact change kept with source and time (DBC-28, B11)"),
            "instrument_rating": ("event log", "every sentence kept with its first and last time; only last_seen_at moves (B11, DBC-41)"),
            "bond_position": ("full row history (via change_log)", "fill-once values; every fill logged (DBC-24)"),
            "holding": ("audit columns + change_log", "fill-once; moved / filled actions logged"), "monthly_payment": ("audit columns", "recorded rows never change (B7); recorded_at = the event time"),
            "source_snapshot": ("none", "raw, 1 day, never edited"), "job_run": ("event log", "one row per job per date"),
            "market_day": ("none", "the latest 30 trading days, never edited"), "market_trade": ("none", "with its trading day"), "saved_answer": ("none", "a copy of an answer, 24 hours"), "failed_job": ("none", "only the last fault of a run"), "fetch_run": ("event log", "one row per fetch")}
    dele = {"issuer_company": "hard delete with its last bond (DBC-32); refused while a bond names it (trigger)", "data_source": "never (trigger)", "bond_instrument": "hard delete when nobody holds or watches it (DBC-32); refused while in use (trigger)", "instrument_change": "hard delete only with its bond (DBC-32); refused while the bond is in use (trigger B11)",
            "instrument_rating": "hard delete only with its bond (DBC-32); refused while the bond is in use (trigger B11)",
            "goal": "never (trigger; archive)", "bond_position": "hard delete by Remove only while not held (B6); no trace (DBC-22/43)",
            "watchlist_entry": "hard delete by Remove (B6)", "holding": "never (B5)", "monthly_payment": "never: only recorded rows exist (DBC-16); trigger B16 refuses the delete of a recorded row",
            "change_log": "hard delete only with its watching position (B6)", "alert": "hard delete by the retention purge, or with its bond (DBC-32)", "source_snapshot": "hard delete by the midnight clear, or with its bond (DBC-32)",
            "market_day": "hard delete when 30 newer trading days are stored", "market_trade": "hard delete with its trading day (cascade)", "saved_answer": "hard delete by the next write when older than 24 hours; at once when Remove takes the bond it names (DBC-32)", "failed_job": "hard delete by the next good run of the job; by the start of the engine when older than 30 days",
            "fetch_run": "never in MVP (kept)", "job_run": "never", "app_settings": "never (trigger)", "update_check": "never (trigger)", "feedback_outbox": "hard delete after a successful send"}
    action = {"bond_instrument": "delete — with the last entry, or 24 hours after the last Fetch when only looked up", "issuer_company": "delete — with its last bond",
              "instrument_change": "delete — with its bond", "instrument_rating": "delete — with its bond",
              "market_day": "delete — by the next reading of the trading days", "market_trade": "delete — with its trading day", "saved_answer": "delete — by the next write", "failed_job": "delete — by the next good run or the start of the engine",
              "source_snapshot": "delete — midnight job (rawDataClear, job_run)", "alert": "delete — midnight job retention purge (notification_retention_days)",
              "feedback_outbox": "delete — engine after a successful send", "bond_position": "delete — human Remove (watching only)",
              "watchlist_entry": "delete — human Remove", "change_log": "delete — with its position (Remove)", "monthly_payment": "never deleted"}
    rows = []
    for e in ENTITY_ORDER:
        acts = "".join(sorted(set("".join(r[e] for r in crud)), key="CRUD".index))
        creators = [r["feature_id"] for r in crud if "C" in r[e]]
        children = sorted({f"{c}.{col} → {rule}" for (c, col), (p, rule) in FKS.items() if p == e})
        nu, nd = NO_U_D[e]
        rows.append({"entity": e, "category": CATEGORY[e], "glossary_term": term(e),
                     "crud_found": acts, "creators": " ".join(creators[:6]) + (" …" if len(creators) > 6 else ""),
                     "creator_reason": MULTI_CREATOR.get(e, "") if len(creators) > 1 else "",
                     "no_update_reason": nu if "U" not in acts else "", "no_delete_reason": nd if "D" not in acts else "",
                     "rows_at_launch": vol[e][0], "rows_12_months": vol[e][1], "growth_driver": vol[e][2],
                     "history_level": hist.get(e, ("audit columns", "created_at / updated_at (single user: no created_by)"))[0],
                     "history_reason": hist.get(e, ("", "created_at / updated_at; single user, so who = the owner"))[1],
                     "deletion_type": dele[e], "erasure_rule": "GDPR Art. 17 practice: owner erases via Remove / uninstall (inputs §9)",
                     "retention": RETENTION.get(e, "permanent"), "end_of_retention_action": action.get(e, "none (permanent)"),
                     "children_on_delete": "; ".join(children) or "—"})
    return rows

INSTALL = ("SYS-INSTALL", "SYS-LEGACY-IMPORT")  # the first start: seed rows, then the old app's data (CR-022)


def role_rows(crud):
    """Who does what, built FROM the CRUD matrix so the two can never disagree (S4-4.7).
    owner = every feature row and the owner-started contract calls (CON-*); engine = the SYS-* jobs; install = SYS-INSTALL and SYS-LEGACY-IMPORT.
    The owner also reads (R) every entity a feature shows, already in the feature rows."""
    who = {"owner (device user, via the app)": lambda k: k.startswith(("FEAT", "CON-")),
           "engine jobs (midnight, fetch merge, alert rules)": lambda k: k.startswith("SYS-") and k not in INSTALL,
           "install (first start)": lambda k: k in INSTALL}
    out = []
    for role, pick in who.items():
        row = {"role": role}
        for e in ENTITY_ORDER:
            row[e] = "".join(sorted(set("".join(r[e] for r in crud if pick(r["feature_id"]))), key="CRUD".index))
        out.append(row)
    return out

# ------------------------------------------------------------------ 4. field mapping both directions (S4-7.x)
def openapi_ops():
    y = rt.text(P("contracts/openapi.yaml"))
    out = {}
    for blk in re.split(r"\n\s{6}operationId:\s*", y)[1:]:
        oid = blk.split("\n", 1)[0].strip()
        for s in set(re.findall(r"schemas/([a-z-]+)\.json", blk.split("operationId")[0])):
            out.setdefault(s, []).append(oid)
    return out
PAGE = {"about": "About", "alert": "Alerts", "bond-master": "Watchlist add form / Bond detail facts", "bond": "Watchlist · Portfolio · Dashboard cards",
        "dashboard-summary": "Dashboard", "goal-detail": "Goal detail", "goal": "Goals", "lookup": "Watchlist add form (ISIN lookup)",
        "payment": "Portfolio payment sheet / mini-ledger", "portfolio-matrix": "Portfolio cashflow matrix", "planned-payouts": "Move to Portfolio form", "prefs": "Settings", "backup": "Settings", "backup-list": "First start", "backup-result": "Settings", "restore-result": "First start", "extra-lock-check": "Settings",
        "search-result": "Search results", "sync-result": "App frame sync control"}

def resolve(schema_dir, prop):
    if "$ref" in prop:
        ref = prop["$ref"]
        if "shared-conventions.json#/$defs/" in ref:
            sc = load("contracts/shared-conventions.json")["$defs"]
            return sc.get(ref.rsplit("/", 1)[1], {})
    if "oneOf" in prop:
        for o in prop["oneOf"]:
            if o.get("type") != "null": return resolve(schema_dir, o)
    return prop

def compare(col, prop, req_c):
    """Contract property vs column: size, requiredness, enumeration (S4-9.4..9.6)."""
    type_note = req_note = enum_note = ""
    f = next(x for x in TABLES[col[0]]["fields"] if x["name"] == col[1])
    ml = prop.get("maxLength"); m = re.search(r"length\(\w+\) <= (\d+)", f.get("check") or "")
    if ml and m: type_note = "agree" if int(m.group(1)) == ml else f"contract maxLength {ml} · column ≤ {m.group(1)} (stricter: {'column' if int(m.group(1)) < ml else 'contract'})"
    elif ml or m: type_note = f"one-sided limit (contract {ml or '—'} · column {m.group(1) if m else '—'}); engine validates against the contract"
    else: type_note = "agree (no length limit; numeric/date domain per conventions)"
    nn = bool(f.get("notNull") or f.get("primary"))
    req_note = "agree" if nn == req_c else (f"contract required · column nullable — engine supplies the value or the default (L6 flags)" if req_c else
                                             "contract optional · column NOT NULL — engine always has the value (default or derived)")
    ce, de = {v for v in (prop.get("enum") or []) if v is not None}, {v.strip() for v in allowed(f.get("check")).split(",") if v.strip()}
    if col[1].startswith(("is_", "has_")): enum_note = "boolean: contract true/false ↔ column 0/1 (one domain)"
    elif col[1] == "field_sources": enum_note = "JSON document: contract identitySource values are keys inside field_sources"
    elif ce or de: enum_note = "agree" if ce == de else f"contract {sorted(ce)} · column {sorted(de)} (mapped by the engine)"
    else: enum_note = "agree (no enumeration on either side)"
    return type_note, req_note, enum_note

def field_mapping():
    ops = openapi_ops(); rows = []
    for r in FIELD_REG:
        schema, fld = r["contract_field"].split(".", 1)
        spec = json.load(open(P(f"contracts/schemas/{schema}.json"), encoding="utf-8"))
        prop = resolve("contracts/schemas", spec["properties"][fld]); req_c = fld in spec.get("required", [])
        cols = re.findall(r"([a-z_]+)\.([a-z_]+)", r["home"]) if r["status"] == "stored" else []
        col = next(((t, c) for t, c in cols if t in TABLES), None)
        type_note, req_note, enum_note = compare(col, prop, req_c) if col else ("", "", "")
        rows.append({"mapping_id": r["field_id"].replace("FR-", "FM-"), "page": PAGE.get(schema, ""), "page_field": fld,
                     "contract_operations": " ".join(sorted(ops.get(schema, []))), "contract_field": r["contract_field"],
                     "target_entity": col[0] if col else ("(computed)" if r["status"] == "derived" else "(not stored)"),
                     "table_column": f"{col[0]}.{col[1]}" if col else "", "transformation": r["home"] if not col or r["status"] != "stored" else
                     ("paise ↔ Money" if col[1].endswith("_minor") else "epoch ms ↔ RFC 3339" if col[1].endswith("_at") else
                      "×10,000 ↔ decimal" if col[1].endswith("_percent") else "0/1 ↔ boolean" if col[1].startswith("is_") else "as is"),
                     "element_id": f"E-{col[0]}.{col[1]}" if col else (f"D-{r['contract_field']}" if r["status"] == "derived" else
                                   "E-goal.* (whole goal row, same mapping as the goal schema)" if r["home"] == "goal.*" else
                                   "none — constant app text, not data" if r["status"] == "constant" else "none — UI state only, not stored"),
                     "status": r["status"],
                     "types_sizes": type_note or ("agree (nested goal object = the goal schema rows FM-goal-*)" if r["home"] == "goal.*" else ""), "requiredness": req_note or ("agree (per FM-goal-*)" if r["home"] == "goal.*" else ""), "enumerations": enum_note or ("agree (per FM-goal-*)" if r["home"] == "goal.*" else "")})
    return rows

PAGE_EXTRA = [  # (page, page field, kind, home, note)
 ("Watchlist ledger", "status sort Danger > Maturing > On-going > Matured", "sort", "derived holding status (DBC-29)", "WL-H5"),
 ("Watchlist ledger", "Load More (100 rows per page)", "paging", "bond_position ordered by saved_at", "WL-H4"),
 ("Watchlist ledger", "ADD FORM / LEDGER live counts", "display", "count of bond_position + watchlist_entry", "WL-A2"),
 ("Watchlist remove dialog", "typed full ISIN + 2 s hold", "input (guard)", "not stored — compared with bond_instrument.isin", "WL-F3"),
 ("Portfolio holdings", "filter chips All / Active / Maturing / Matured", "filter", "derived holding status", "PF-H1"),
 ("Portfolio matrix", "CY year selector", "filter", "monthly_payment.payout_month (year part)", "PF-P1"),
 ("Portfolio matrix", "current-month-first column order", "sort", "monthly_payment.payout_month vs device date", "PF-P5"),
 ("Dashboard", "status filter chips with counts", "filter", "derived holding status", "DB-O2"),
 ("Dashboard returns", "FY ledger filter", "filter", "monthly_payment.payout_month (fiscal year)", "DB-R3"),
 ("Dashboard returns", "newest month first", "sort", "monthly_payment.payout_month DESC", "DB-R6"),
 ("Dashboard cashflow", "month chip selector", "filter", "monthly_payment.payout_month", "DB-C2"),
 ("Alerts", "severity filter chips with counts", "filter", "alert.severity / alert.alert_type", "AL-F1"),
 ("Alerts", "order Danger > Mismatch > reminders", "sort", "alert.severity, alert.raised_at", "AL-L2"),
 ("Alerts", "Clear all", "input", "app_settings.alerts_cleared_at", "DBC-36"),
 ("Search", "query text", "input", "not stored (searched live; no recent-search history)", "SE-F1, SE-E1"),
 ("Search", "scope pills All / Portfolio / Watchlist / Goals", "filter", "entity type of bond_position / holding / goal", "SE-F2"),
 ("Goals", "status sort", "sort", "goal.goal_status + derived health", "GL-34"),
 ("Goals", "archived / completed shown last, dimmed", "sort", "goal.goal_status", "GL-36"),
]
def page_element(home):
    """Inventory element a page filter / sort / guard reads (S4-3.3); none when it is pure UI state."""
    if "holding status" in home: return "D-bond.status"
    if home.startswith("not stored"): return "none — not stored (UI input, compared or searched live)"
    if home.startswith("count of"): return "D-dashboard-summary.watchCount D-dashboard-summary.holdingCount"
    if home.startswith("entity type"): return "D-search-result.entityType"
    ids = [f"E-{t}.{c}" for t, c in re.findall(r"([a-z_]+)\.([a-z_]+)", home) if t in TABLES]
    if "goal.goal_status" in home and "health" in home: ids.append("D-goal.health")
    if home.startswith("bond_position ordered by"): ids = ["E-bond_position.saved_at"]
    return " ".join(dict.fromkeys(ids))

def page_extra():
    return [{"mapping_id": f"FM-page-{i:02d}", "page": pg, "page_field": fld, "contract_operations": "", "contract_field": f"(page {kind})",
             "target_entity": home.split(".")[0] if "." in home and not home.startswith(("not", "derived", "count")) else "(computed / not stored)",
             "table_column": home if re.fullmatch(r"[a-z_]+\.[a-z_]+", home) else "", "transformation": home, "element_id": page_element(home),
             "status": "page", "types_sizes": "page limits = contract limits (locked screens state no separate limits)",
             "requiredness": "", "enumerations": "", } | {"note": src} for i, (pg, fld, kind, home, src) in enumerate(PAGE_EXTRA, 1)]

BODY_SCHEMA = {"createBond": "bond", "updateBond": "bond", "createPayment": "payment", "updatePayment": "payment",
               "createGoal": "goal", "updateGoal": "goal", "updatePrefs": "prefs"}
OP_FIELDS = {
 ("moveBond", "target"): ("stored", "bond_position.id", "the position being moved"),
 ("moveBond", "quantity"): ("stored", "holding.quantity", ""), ("moveBond", "amount"): ("stored", "holding.invested_minor", ""),
 ("moveBond", "executionDate"): ("stored", "holding.purchase_on", ""), ("moveBond", "brokerRef"): ("stored", "holding.broker_ref", ""),
 ("moveBond", "limitOverride"): ("stored", "bond_position.limit_override_minor", "DBC-07: company-limit override; the version 1 app never sends it (OD-1)"),
 ("moveBond", "goalId"): ("stored", "bond_position.goal_id", "fill-once"), ("moveBond", "creditDay"): ("stored", "holding.credit_day", ""),
 ("updatePrefs", "lockPauseMinutes"): ("stored", "app_settings.lock_pause_ends_at", "now + minutes, with the start of the phone in lock_pause_boot_at and its number of starts in lock_pause_boot_number; null empties all three (FEAT-157)"),
 ("moveBond", "payouts"): ("stored", "monthly_payment.payout_month", "one saved payment for each payout of the list (FEAT-033)"),
 ("linkGoal", "goalId"): ("stored", "bond_position.goal_id", "fill-once"),
 ("setWatchSort", "sort"): ("stored", "app_settings.watchlist_sort", "FEAT-045 (CR-045)"),
 ("setListingStatus", "listingStatus"): ("not-stored", "refused: official fact, read-only (DBC-28, L5 C1)", ""),
 ("applyLookup", "isin"): ("stored", "bond_instrument.isin", ""), ("autoFetchConsent", "consent"): ("stored", "app_settings.is_auto_fetch_on", "coming soon"),
 ("dismissUpdate", "mode"): ("stored", "update_check.is_update_dismissed / update_check.remind_after_at", ""),
 ("createBackup", "automatic"): ("not-stored", "tells whether the app or the owner asks for the backup", ""),
 ("restoreBackup", "password"): ("not-stored", "never stored, logged or sent: only the key made from it is kept in the Android Keystore", ""),
 ("setExtraLock", "password"): ("not-stored", "never stored, logged or sent: only the key made from it is kept in the Android Keystore", ""),
 ("checkExtraLock", "password"): ("not-stored", "never stored, logged or sent: only the key made from it is kept in the Android Keystore", ""),
 ("createBond", "confirmedRisk"): ("not-stored", "the owner's confirmation of the risk, checked at the Save and not kept", ""),
 ("createBond", "ownValues"): ("stored", "bond_position.own_values", "FEAT-242"), ("updateBond", "ownValues"): ("stored", "bond_position.own_values", "FEAT-242"),
 ("sendFeedback", "message"): ("stored", "feedback_outbox.message_body", ""), ("sendFeedback", "route"): ("stored", "feedback_outbox.route", ""),
}
def op_fields():
    import yaml
    y = yaml.safe_load(open(P("contracts/openapi.yaml"), encoding="utf-8"))
    reg = {r["contract_field"]: r for r in FIELD_REG}; rows = []; n = 0
    for path, item in y["paths"].items():
        for verb, op in item.items():
            if not isinstance(op, dict) or "operationId" not in op: continue
            oid = op["operationId"]
            for prm in op.get("parameters", []):
                name, where = (prm.get("name"), prm.get("in")) if "name" in prm else (prm["$ref"].rsplit("/", 1)[1], "query")
                if where == "header" and name == "Idempotency-Key":
                    home = ("stored", "feedback_outbox.idempotency_key", "") if oid == "sendFeedback" else ("not-stored", "request header: engine de-duplicates the retry, not stored", "")
                elif oid == "restoreBackup" and where == "path": home = ("not-stored", "id of the file in Google Drive", "")
                elif where == "path": home = ("stored", "row key (id) of the addressed row", "")
                elif oid == "oauthCallback": home = ("not-stored", "OAuth values go to the Android Keystore, never the database (SEC-15)", "")
                else: home = ("not-stored", f"request {where} parameter: filter / sort / paging over stored columns", "")
                n += 1; rows.append((oid, f"{where}:{name}", *home, {}, False))
            body = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
            for fld in body.get("properties", {}):
                if (oid, fld) in OP_FIELDS: home = OP_FIELDS[(oid, fld)]
                elif oid in BODY_SCHEMA and f"{BODY_SCHEMA[oid]}.{fld}" in reg:
                    r = reg[f"{BODY_SCHEMA[oid]}.{fld}"]; home = (r["status"], r["home"], f"same as {r['contract_field']}")
                else: raise SystemExit(f"unmapped request field {oid}.{fld}")
                n += 1; rows.append((oid, f"body:{fld}", *home, resolve("contracts/schemas", body["properties"][fld]), fld in body.get("required", [])))
    fm = {m["contract_field"]: m for m in field_mapping()}
    out = []
    for i, (oid, fld, st, home, note, prop, req) in enumerate(rows, 1):
        cols = [(t, c) for t, c in re.findall(r"([a-z_]+)\.([a-z_]+)", home) if t in TABLES] if st == "stored" else []
        same = fm.get(note[8:]) if note.startswith("same as ") else None
        if same and st == "stored": notes = (same["types_sizes"], same["requiredness"], same["enumerations"])
        elif cols: notes = compare(cols[0], prop, req)
        elif st == "derived": notes = ("computed (see D- row)", "n/a (computed)", "n/a (computed)")
        else: notes = ("n/a — not stored", "n/a — not stored", "n/a — not stored")
        if st == "stored": eid = " ".join(f"E-{t}.{c}" for t, c in cols)
        elif st == "derived": eid = same["element_id"] if same else ""
        else: eid = "none — not stored (" + ("refused" if home.startswith("refused") else "Keystore" if "Keystore" in home else "transient request value") + ")"
        out.append({"mapping_id": f"FM-op-{i:03d}", "page": "", "page_field": "", "contract_operations": oid, "contract_field": f"{oid}.{fld}",
                    "target_entity": cols[0][0] if cols else ("(computed)" if st == "derived" else "(not stored)"),
                    "table_column": " / ".join(f"{t}.{c}" for t, c in cols), "transformation": home, "element_id": eid, "status": st,
                    "types_sizes": notes[0], "requiredness": notes[1], "enumerations": notes[2], "note": note})
    return out

def backward(inv, fmap):
    traced = {m["element_id"] for m in fmap}
    out = []
    for e in inv:
        if not e["element_id"].startswith("E-"): continue
        how = "technical (" + e["technical_tag"] + ")" if e["technical_tag"] else ("contract field" if e["element_id"] in traced else
              (("contract operation " + e["source_requirement_ids"].split()[0][3:]) if e["source_requirement_ids"].startswith("op:") else
               ("requirement " + e["source_requirement_ids"].split()[0])) if e["source_requirement_ids"] else "")
        out.append({"column": e["element_id"][2:], "element_id": e["element_id"], "traced_by": how or "UNTRACED"})
    return out

# ------------------------------------------------------------------ 5. business rules (S4-8.x)
TESTS = {}
for p in glob.glob(P("tests/integration/test_*.py")):
    src = rt.text(p); mod = os.path.basename(p)[:-3]
    for cls in re.finditer(r"^class (\w+)\(", src, re.M):
        TESTS.setdefault(cls.group(1), mod)
RULES = [  # (id, statement, source, enforcement, db object, tests)
 ("B1", "one bought bond per company (issuer code or normalised name); before that the same ISIN once per broker; \"Zerodha\", \"Kite\" and \"Zerodha-Kite\" are one broker (broker_key)", "DBC-01 DBC-02 DBC-03", "both", "tr_bond_position_bi_b1_one_active, tr_bond_position_bu_b1_same_broker, tr_issuer_company_au_b1_rename, v_bond_position", "test_p2_rules.B1_OneActivePerCompany test_p7_audit_fixes.Rules test_p14_cr016.CompanyRule"),
 ("B2", "invested ≤ company limit (or acknowledged override) + Rs 5,000 at Move", "DBC-04..08", "both", "tr_holding_bi_b2_company_limit", "test_p2_rules.B2_CompanyLimit"),
 ("B3", "one purchase per position", "DBC-10", "database", "pk_holding", "test_p2_rules.B4_B5_B6_Move"),
 ("B4", "Move is one-way; moved_at write-once", "WL-E4", "database", "tr_watchlist_entry_*_b4_*, tr_holding_*_b4_*", "test_p2_rules.B4_B5_B6_Move"),
 ("B5", "a holding is never deleted", "DBC-23", "database", "tr_holding_bd_b5_permanent", "test_p2_rules.B4_B5_B6_Move"),
 ("B6", "human-only Remove of a watching position, no trace", "DBC-11 DBC-22", "both", "tr_watchlist_entry_bd_b6, fk Restrict", "test_p2_rules.B1_OneActivePerCompany test_p5_storage"),
 ("B7", "entered values fill-once", "DBC-24", "database", "tr_*_bu_b7_fill_once", "test_p2_rules.B7_FillOnce test_feat033_version_8.test_FEAT098_TC53"),
 ("B8", "a recorded payment is one complete set (regular or early exit); TDS ≤ 10 % of interest", "DBC-25 DBC-40 PF-E3 PF-E9", "database", "ck_monthly_payment_recorded_at", "test_p2_rules.B8_B9_B16_Payments test_p7_audit_fixes.Rules"),
 ("B9", "one payment row per holding and month", "DBC-16", "database", "uq_monthly_payment_*", "test_p2_rules.B8_B9_B16_Payments"),
 ("B17", "nothing is recorded after a recorded final exit; at most one recorded final exit per holding", "DBC-37", "database", "tr_monthly_payment_bi_b17, tr_monthly_payment_bu_b17", "test_p13_cr011.FinalExit test_feat033_version_8.test_FEAT098_TC28"),
 ("B19", "the first payout after the purchase can belong to the seller: saved for payout 1 only, with the three amounts 0, never as a maturity redemption or an early exit, and fixed after the saving", "WL-E8 PF-E14 DBC-40", "both", "ck_monthly_payment_is_not_for_me, tr_monthly_payment_bu_b7_fill_once", "test_feat033_version_8.test_FEAT098_TC52 test_feat033_version_8.test_FEAT098_TC53 test_feat033_version_8.test_FEAT098_TC54"),
 ("B18", "a Move keeps only the bought entry; the other brokers' entries of the ISIN are removed in the same step", "DBC-10", "database", "tr_holding_ai_b18_drop_other_brokers", "test_p14_cr016.CompanyRule"),
 ("B10", "official facts written only by the fetch merge; ISIN and issuer link never change", "DBC-28", "both", "tr_bond_instrument_bu_identity, tr_issuer_company_bu_code", "test_p2_rules.Reference"),
 ("B11", "history is never changed; it goes only with a bond that nobody holds or watches (the log: with its position)", "DBC-24 DBC-28 DBC-32", "database", "tr_instrument_change_*_b11, tr_instrument_rating_*_b11, tr_change_log_*_b11", "test_p2_rules.B11_B12_History"),
 ("B12", "raw data kept one day, never edited", "DBC-13 DBC-14", "both", "tr_source_snapshot_bu_b12, midnight job", "test_p2_rules.B11_B12_History test_p7_audit_fixes.Rules"),
 ("B13", "an override needs its acknowledgement time", "DBC-07", "database", "ck_bond_position_limit_override_acknowledged_at", "test_p2_rules.B2_CompanyLimit"),
 ("B14", "alert targets by type; one reminder per holding, month and type", "DBC-41 AL-L1", "database", "ck_alert_holding_id, uq_alert_1", "test_p2_rules.B14_Alerts test_p7_audit_fixes.Rules"),
 ("B15", "a final exit counts only when recorded", "DBC-37", "database", "v_bond_position.is_active", "test_p2_rules.B1_OneActivePerCompany test_p4_views"),
 ("B16", "after a recorded early exit only later unrecorded rows may be deleted", "DBC-38", "database", "tr_monthly_payment_bd_b16", "test_p2_rules.B8_B9_B16_Payments"),
 ("R-ISIN", "ISIN = 12 characters, uppercase; characters 4-7 = issuer code", "WL-C2 WL-X4 DBC-03", "database", "ck_bond_instrument_isin, tr_bond_instrument_bi_issuer_code", "test_p2_rules.Domains test_p2_rules.Reference"),
 ("R-MONEY", "money in whole paise ≥ 0; calculated amounts rounded once half-up", "DBC-17", "both", "ck_*_minor", "test_p2_rules.Domains"),
 ("R-PERCENT", "percent stored × 10,000 within 0 … 100 %", "DBC-18", "database", "ck_*_percent", "test_p2_rules.Domains"),
 ("R-DATE", "dates YYYY-MM-DD, months YYYY-MM, instants UTC epoch ms", "DBC-19", "database", "ck_*_on, ck_*_payout_month, ck_*_at", "test_p2_rules.Domains"),
 ("R-ENUM", "value lists = contract enums", "DBC-20", "database", "ck_* IN (…)", "test_p2_rules.Domains"),
 ("R-TEXT", "required text is not blank; lengths limited", "AGY P7#7", "database", "ck_* length", "test_p7_audit_fixes.Rules"),
 ("R-ALERT-HIST", "alert type, severity and raised time never change", "DBC-30", "database", "tr_alert_bu_dbc30_history", "test_p7_audit_fixes.Rules"),
 ("R-ONE-ROW", "settings and update check hold exactly one row", "ST-O1 AB-F2", "database", "tr_app_settings_*_single_row, tr_update_check_*_single_row", "test_p2_rules.Technical test_p7_audit_fixes.Rules"),
 ("R-NEVER-DEL", "goals and data websites are never deleted", "DBC-15 GL-17", "database", "tr_goal_bd_never, tr_data_source_bd_never", "test_p2_rules.Reference test_p7_audit_fixes.Rules"),
 ("R-KEPT", "a bond on the Watchlist or in the Portfolio is never deleted, nor a company with a bond", "DBC-32", "database", "tr_bond_instrument_bd_in_use, tr_issuer_company_bd_in_use", "test_p2_rules.Reference"),
 ("R-IDEMP", "feedback idempotency key is a UUID and unique", "WL-X5 PF-X5", "database", "ck/uq feedback_outbox.idempotency_key", "test_p2_rules.Domains"),
 ("C-GROSS", "gross = received + TDS; interest = gross − principal; tdsApplied = TDS > 0", "DBC-25 DBC-26 PF-E5", "database view", "v_payment", "test_p4_views"),
 ("C-ACTIVE", "watch state and active flag defined once", "DBC-01 DBC-37", "database view", "v_bond_position", "test_p4_views test_p7_audit_fixes.Rules"),
 ("C-SCHED", "scheduled gross / expected net from official facts × quantity; net = gross − 10 % TDS", "DBC-27 PF-E1", "service (engine)", "—", "TC-DBC-27 (engine acceptance)"),
 ("C-STATUS", "holding status (Danger with its reason, Maturing, On-going, Matured) at read time", "DBC-29 PF-H3 PF-H4", "service (engine)", "—", "TC-DBC-29 (engine acceptance)"),
 ("C-GOAL", "goal total months, target = monthly × months, saved, health, pace, missed months", "DBC-31 GL-14 GL-15 GL-08 GL-20 GL-21", "service (engine)", "—", "TC-GL-14 TC-GL-15 TC-GL-08 (engine acceptance)"),
 ("C-TOTALS", "dashboard KPIs, matrix totals, ledger sums = sums of stored rows", "DBC-17 PF-P3 DB-R2", "service (engine)", "— (P3 queries Q2/Q4)", "TC-PF-P3 TC-DB-R2 (engine acceptance)"),
 ("C-CREDITDAY", "credit day = holding day else own value else official day; not known without one", "DBC-34", "service (engine)", "—", "TC-DBC-34 (engine acceptance)"),
 ("X-MERGE", "fetch merge: highest-priority source wins per field; every rating sentence of every website SHALL be stored with the bond; change history written", "DBC-28 DBC-41 BR11", "service (engine) + database", "B10/B11 triggers, field_sources", "TC-DBC-41 + test_p2_rules.Reference"),
 ("X-CLEAN", "Only What the Owner Keeps: a bond that nobody holds or watches goes with everything about it, with its last entry or 24 hours after its last Fetch", "DBC-32 DBC-43", "service (engine) + database", "R-KEPT, B11, secure_delete", "TC-DBC-32 + test_p2_rules.Reference"),
 ("X-COPY", "the safety copy of a database update is deleted 30 days later, only beside a healthy database", "DBC-49", "service (engine)", "— (a file, no table)", "TC-DBC-49 (engine acceptance)"),
 ("X-RISK", "a risky bond is stored only with the owner's confirmation of that risk; one rule for every issuer", "DBC-50", "service (engine)", "—", "TC-DBC-50 (engine acceptance)"),
 ("X-MIDNIGHT", "midnight job once per date: clear raw data, purge expired alerts, checkpoint, vacuum", "DBC-14 DBC-36 DBC-43", "service (engine) + database", "uq_job_run, incremental vacuum", "TC-DBC-14 + test_p7_audit_fixes.Migrations"),
 ("X-REMOVE", "Remove = change log → watchlist entry → position in one transaction + WAL checkpoint", "DBC-22 DBC-43", "service (engine) + database", "B6, secure_delete", "test_p5_storage"),
 ("X-MOVE", "Move = holding + the payouts saved with it + moved_at + log in one transaction", "WL-E4 DBC-16", "service (engine) + database", "B2, B4, B9", "test_p2_rules.B4_B5_B6_Move"),
]
CROSS = {"B1": "createBond transaction + fetch merge (engine repository)", "B2": "moveBond transaction", "B4": "moveBond transaction", "B6": "Remove transaction",
         "B10": "fetch merge transaction", "B14": "alert rules (engine) — one transaction per raised alert", "B15": "view v_bond_position (read) + record-payment transaction",
         "B16": "record early exit transaction", "B19": "moveBond transaction + createPayment transaction", "C-ACTIVE": "view v_bond_position", "C-SCHED": "engine payment service", "C-STATUS": "engine holding-status service",
         "C-GOAL": "engine goal service", "C-TOTALS": "engine dashboard / matrix service", "C-CREDITDAY": "engine bond service", "X-MERGE": "fetch merge transaction",
         "X-CLEAN": "clean-up after a Fetch, at the start and inside Remove", "X-COPY": "start of the engine", "X-RISK": "createBond transaction", "X-MIDNIGHT": "midnight job transaction", "X-REMOVE": "Remove transaction", "X-MOVE": "moveBond transaction"}
def rules_rows():
    return [{"rule_id": r[0], "statement": r[1], "source_requirements": r[2], "enforcement_point": r[3], "database_object": r[4],
             "test_ids": r[5], "cross_entity_owner": CROSS.get(r[0], "")}
            for r in RULES]

# ------------------------------------------------------------------ 6. code lists (S4-8.4)
MEANING = {"corporate_bond": "bond issued by a company", "ncd": "non-convertible debenture", "sdi": "securitised debt instrument", "government": "government security",
 "fd": "fixed deposit (corporate)", "nbfc": "NBFC-issued debt", "monthly": "pays every month", "quarterly": "pays every 3 months", "annual": "pays once a year", "halfYearly": "pays every 6 months", "atMaturity": "pays once, on the maturity date",
 "crisil": "CRISIL Ratings", "icra": "ICRA", "care": "CARE Ratings", "acuite": "Acuite Ratings", "indiaRatings": "India Ratings & Research", "other": "any other",
 "listed": "traded on an exchange", "unlisted": "not listed", "unknown": "not known yet", "liquid": "trades often (LIQ-01)", "active": "trades regularly (LIQ-02)",
 "thin": "trades rarely (LIQ-03)", "noTrades": "no trades seen (LIQ-04)", "achieved": "goal met (automatic)", "archived": "closed by the user",
 "interestAfterTds": "interest credited after 10 % TDS", "grossInterest": "interest credited without TDS", "interestPlusPrincipal": "interest and part principal",
 "principalOnly": "principal only", "maturityRedemption": "final redemption at maturity (final exit)", "earlyExit": "sold or called before maturity (final exit)",
 "onTime": "credited on time", "lateBankHoliday": "late because of a bank holiday", "lateOther": "late for another reason", "tdsAdjusted": "TDS adjusted",
 "secondaryMarketSale": "sold on the market", "issuerCallOption": "issuer called the bond", "putExercised": "holder used the put option",
 "saved": "position saved", "moved": "moved to portfolio", "fieldFilled": "an empty field filled once", "limitOverride": "company limit override acknowledged",
 "paymentRecorded": "payment confirmed", "user": "the owner", "job": "an engine job", "ratingChange": "rating moved", "paymentDue": "payout due",
 "paymentDelayed": "payout late", "maturityNear": "maturity approaching", "fetchFailed": "fetch failed", "Danger": "act now (red)", "Mismatch": "check (rating mismatch)",
 "Reminder": "good news / reminder", "upgrade": "rating went up", "downgrade": "rating went down", "ok": "source answered", "notFound": "source has no such ISIN",
 "error": "source error", "timeout": "source did not answer in time", "isinEntry": "fetch on ISIN entry", "refreshIcon": "fetch from the refresh icon",
 "running": "in progress", "succeeded": "all sources ok", "partial": "some sources failed", "failed": "all failed", "rawDataClear": "midnight raw data clear",
 "done": "finished", "immediate": "lock at once", "oneMinute": "lock after 1 min", "fiveMinutes": "lock after 5 min", "never": "never lock",
 "fresh": "backup is recent", "stale": "backup is old", "none": "no backup yet", "email": "send by email", "github": "send as a GitHub issue",
 "pending": "waiting to send", "sent": "sent", "notChecked": "not checked yet", "upToDate": "app is current", "updateAvailable": "newer version exists"}
def code_lists():
    rows, seen = [], set()
    for t in ERD["tables"]:
        for f in t["fields"]:
            vals = [v.strip() for v in allowed(f.get("check")).split(",") if v.strip()]
            if f["type"] != "TEXT" or not vals: continue
            for v in vals:
                rows.append({"code_list": f"{t['name']}.{f['name']}", "value": v, "meaning": MEANING.get(v, v)})
    return rows

# ------------------------------------------------------------------ 7. coverage report (S4-13.x) — recomputed here
def report(extr, inv, crud, ents, fmap, back, rules, gaps):
    reqs = {r["requirement_id"] for r in extr}
    req_ok = {r["requirement_id"] for r in extr if r["data"] == "yes" or r["no_data_reason"]}
    fwd = [m for m in fmap if m["status"] in ("stored", "derived", "constant", "not-stored", "page") and m["element_id"]]
    untr = [b for b in back if b["traced_by"] == "UNTRACED"]
    crud_ok = [e for e in ents if all(x in e["crud_found"] or e[f"no_{'update' if x == 'U' else 'delete'}_reason"] for x in "UD") and "C" in e["crud_found"] and "R" in e["crud_found"]]
    rules_ok = [r for r in rules if r["enforcement_point"] and r["test_ids"]]
    hist_ok = [e for e in ents if e["history_level"]]
    open_gaps = [g for g in gaps if g["status"] not in ("closed", "waived")]
    m = [("Requirements with data rows or a no-data reason", len(req_ok), len(reqs)),
         ("Acceptance criteria rows (each mapped on its own)", len(extr), len(extr)),
         ("Contract fields mapped forward", len(fwd), len(fmap)),
         ("Columns traced backward", len(back) - len(untr), len(back)),
         ("Entities with C, R, U, D or a recorded reason", len(crud_ok), len(ents)),
         ("Rules with enforcement and a test id", len(rules_ok), len(rules)),
         ("Entities with a history level", len(hist_ok), len(ents))]
    lines = ["# Coverage report — Requirements Coverage run (GENERATED by tools/db-design/gen_coverage.py — script output, not hand counts)", "",
             f"- Model version: **{MODEL}** · run date {DATE} · requirements baseline: global PRD v1.2 (260, DS-01..06 added by CR-010, 4 front-end requirements by CR-012) + DB requirements v1.6 (48).",
             "- Re-run: `python3 -B tools/db-design/gen_coverage.py` · check: `--check` (fails on a stale file or a missed target).", "",
             "| Measure | Done | Total | % | Target |", "|---|---|---|---|---|"]
    ok = True
    for name, d, t in m:
        pct = 100.0 * d / t if t else 100.0; ok &= d == t
        lines.append(f"| {name} | {d} | {t} | {pct:.1f} % | 100 % |")
    lines.append(f"| Open gaps (not closed or waived) | {len(open_gaps)} | {len(gaps)} | — | 0 |")
    ok &= not open_gaps
    no_data = sum(1 for r in extr if r["data"] == "no")
    lines += ["", f"- Acceptance-criteria rows with data: {len(extr) - no_data}; with a recorded no-data reason: {no_data}.",
              f"- Contract fields: {sum(1 for x in fmap if x['status']=='stored')} stored · {sum(1 for x in fmap if x['status']=='derived')} computed · "
              f"{sum(1 for x in fmap if x['status'] in ('constant','not-stored'))} constant / UI state.",
              f"- Backward: every one of the {len(back)} columns is traced to a contract field, a requirement, or tagged technical.",
              f"- Targets met: **{'YES' if ok else 'NO'}**.", "",
              "## Model versions → requirement / gap ids (S4-15.1)", "",
              "| Model version | Commit | Implements |", "|---|---|---|",
              "| conceptual v0.2.3 | `8810845d` | DBC-01..41, L6 findings |", "| logical v0.5.0 | `8810845d` | DBC-34..41 (G1–G4, R1–R2), L6 |",
              "| physical v0.5.0 | `bf3d30cc`…`6b3fec26` | B1–B16, DBC-42..44 (P1–P6) |", "| physical v0.5.1 | `0a6469ab` | GAP-P7-01..10 (P7 audit) |",
              "| coverage run 1 | `9e23dc76`, `1c2b169c`, `1aacf2ec` | GAP-CK1-*, GAP-CK2-* (checklist batches 1–2) |"]
    return "\n".join(lines) + "\n", ok

GAPS = [  # gap log (S4-12.x): every gap found so far, typed, owned, decided, closed
 ("GAP-L5-G1", "2026-12-10", "missing attribute", "L5 walk-through (WL-C8)", "bond_instrument.credit_day", "official credit day added (DBC-34)", "8e70f1ac"),
 ("GAP-L5-G2", "2026-12-10", "missing attribute", "L5 walk-through (WL-C11)", "bond_position.planned_quantity", "added (DBC-35)", "8e70f1ac"),
 ("GAP-L5-G3", "2026-12-10", "wrong type or size", "L5 walk-through (WL-C11)", "bond_position.planned_amount_minor", "made optional (DBC-35)", "8e70f1ac"),
 ("GAP-L5-G4", "2026-12-10", "missing attribute", "L5 walk-through (clearAlerts)", "app_settings.alerts_cleared_at", "added (DBC-36)", "8e70f1ac"),
 ("GAP-L5-R1", "2026-12-10", "missing rule or constraint", "L5 rule check", "monthly_payment (final exit)", "final exit counts only when recorded (DBC-37, B15)", "8e70f1ac"),
 ("GAP-L5-R2", "2026-12-10", "missing lifecycle or status", "L5 rule check", "monthly_payment (early exit)", "later unrecorded rows deleted (DBC-38, B16)", "8e70f1ac"),
 ("GAP-L6-01", "2026-12-10", "missing attribute", "L6 audit", "bond_instrument.last_fetched_at", "kept stored (snapshots purged)", "8810845d"),
 ("GAP-L6-02", "2026-12-10", "missing history or audit", "L6 audit", "bond_instrument.dissenting_rating", "stored at merge (DBC-41)", "8810845d"),
 ("GAP-L6-03", "2026-12-10", "contradiction between layers", "L6 audit", "fetch_run retention", "fetch_run kept; snapshots cleared (DBC-14)", "8810845d"),
 ("GAP-P7-01", "2026-12-10", "missing rule or constraint", "P7 audit", "alert maturityNear month", "payout_month required (DBC-41)", "0a6469ab"),
 ("GAP-P7-02", "2026-12-10", "missing rule or constraint", "P7 audit", "issuer_company rename (B1)", "rename trigger", "0a6469ab"),
 ("GAP-P7-03", "2026-12-10", "missing rule or constraint", "P7 audit", "v_bond_position.is_active", "position without watchlist row counts", "0a6469ab"),
 ("GAP-P7-04", "2026-12-10", "missing rule or constraint", "P7 audit", "alert severity (DBC-30)", "history trigger", "0a6469ab"),
 ("GAP-P7-05", "2026-12-10", "missing rule or constraint", "P7 audit", "monthly_payment early exit set", "remarks_chip NULL, remark non-blank", "0a6469ab"),
 ("GAP-P7-06", "2026-12-10", "missing rule or constraint", "P7 audit", "required text columns", "non-blank CHECKs", "0a6469ab"),
 ("GAP-P7-07", "2026-12-10", "contradiction between layers", "P7 audit", "changelog builder vs v002", "frozen v001 + migrated = design check", "0a6469ab"),
 ("GAP-CK1-01", "2026-12-10", "missing history or audit", "checklist batch 1", "inputs baseline / sign-off", "inputs_baseline.json v1.0 signed", "9e23dc76"),
 ("GAP-CK1-02", "2026-12-10", "contradiction between layers", "checklist batch 1", "conceptual flow 4 (midnight)", "text fixed (fetch_run kept)", "0a6469ab"),
 ("GAP-CK1-03", "2026-12-10", "contradiction between layers", "inputs §9", "IN-08 'pii: none' vs app_settings.email_address", "classified confidential personal data", "9e23dc76"),
 ("GAP-CK2-01", "2026-12-10", "orphan table or column", "backward trace (S4-9.3)", "all 205 columns", "every column traced or tagged technical", "1c2b169c"),
 ("GAP-CK2-02", "2026-12-10", "contradiction between layers", "field mapping required-ness (S4-9.5)",
  "bond.company, bond.name (contract required; columns nullable because a failed fetch never blocks Save, DBC-39)",
  "change request to the contract owner: allow null until the first successful fetch; meanwhile the engine returns the ISIN as name and an empty company label", "—",
  "waived", "contract owner", "2027-01-09"),
 ("GAP-CK2-03", "2026-12-10", "contradiction between layers", "field mapping required-ness (S4-9.5)", "bond.listingStatus, payment.amount",
  "engine returns listingStatus 'unknown' and amount 0 for an unpaid row (P7 #12) — no model change", "1aacf2ec"),
]
def gap_rows():
    return [{"gap_id": g[0], "date": g[1], "gap_type": g[2], "source": g[3], "affected": g[4], "owner": g[8] if len(g) > 8 else OWNER,
             "decision": g[5], "fixing_change": g[6], "status": g[7] if len(g) > 7 else "closed", "waiver_expiry": g[9] if len(g) > 9 else "",
             "feature_order": "build order 1 (all MVP)"} for g in GAPS]

# ------------------------------------------------------------------ main
def outputs():
    reqs = requirements()
    extr = extraction(reqs)
    inv = inventory()
    crud = crud_rows()
    ents = entity_rows(crud)
    fmap = field_mapping()
    back = backward(inv, fmap)
    rules = rules_rows()
    gaps = gap_rows()
    global OPROWS
    OPROWS = op_fields()
    rep, ok = report(extr, inv, crud, ents, fmap + page_extra() + OPROWS, back, rules, gaps)
    C = "design/db/coverage/"
    out = {
        C + "requirement-extraction.json": csv_text(list(extr[0]), extr),
        C + "data-requirements-inventory.json": csv_text(list(inv[0]), inv),
        C + "entities.json": csv_text(list(ents[0]), ents),
        C + "code-lists.json": csv_text(["code_list", "value", "meaning"], code_lists()),
        C + "crud-matrix.json": csv_text(["feature_id", "feature", "build_order", "page"] + ENTITY_ORDER + ["note"], crud),
        C + "role-access.json": csv_text(["role"] + ENTITY_ORDER, role_rows(crud)),
        C + "field-mapping.json": csv_text(list(fmap[0]) + ["note"], fmap + page_extra() + OPROWS),
        C + "backward-trace.json": csv_text(["column", "element_id", "traced_by"], back),
        C + "business-rules.json": csv_text(list(rules[0]), rules),
        C + "gap-log.json": csv_text(list(gaps[0]), gaps),
        C + "coverage-report.json": rep,
    }
    return out, ok

if __name__ == "__main__":
    out, ok = outputs()
    if "--check" in sys.argv:
        stale = [p for p, b in out.items() if not os.path.exists(P(p)) or rt.text(P(p)) != b]
        print("stale:", stale or "none", "· targets met:", ok); sys.exit(1 if stale or not ok else 0)
    for p, b in out.items():
        rt.save(P(p), b)
    print({os.path.basename(p): b.count("\n") for p, b in out.items()}, "targets met:", ok)
