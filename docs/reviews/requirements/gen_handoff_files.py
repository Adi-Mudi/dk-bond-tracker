#!/usr/bin/env python3
"""Handoff files (requirements checklist 02 documentation: Handoff 2.3, 2.4, 2.10, 3.4; Feature Inventory 2.1–2.7, 3.9, 3.10, 4.4).

Sources, nothing typed twice:
  * docs/planning/feature-inventory.json  — THE Feature Inventory (one living file). Edit it by hand, except the
    derived columns below, which this tool refreshes on every run:
      Source, Approved by, Drafted by  — from the page (locked board + area requirement document)
      Offline                          — from the gateways of the locked back-end coverage
      Risk class                       — from the contract operations and the rule in RISK below
      Requirement links                — the contract operations of the feature (interface requirements)
  * docs/planning/feature-inventory.html — a view: its table and header line are generated from the CSV.
  * docs/planning/component-inventory.json — THE Component Inventory (derived: Design link, Used by features,
    Drafted by); docs/planning/component-inventory.html is a view generated from it. Its key "libraries" lists the parts
    of other people: name, version, owner and decision page, copied from docs/stack/stack-register.json (ADR-0065).
  * docs/planning/asset-inventory.json — icons, fonts and images with source and licence (checked for blanks).
  * design/backend/inputs/coverage.json (locked back-end coverage) -> the "API Endpoint" and "DB Table(s)"
    columns of docs/planning/feature-component-map.json (every other column of the map is kept as it is).
    A feature that no contract operation names yet (status "inferred") keeps the operations of the Feature Inventory
    and the vendor of the map: the coverage only guesses them. A new feature starts with the guess.

    python3 -B docs/reviews/requirements/gen_handoff_files.py          # write
    python3 -B docs/reviews/requirements/gen_handoff_files.py --check  # fail when stale or invalid
"""
import csv, html, io, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
VERSION = "1.6.0+later-features"

SOURCE = {
    "Watchlist": ("design/frontend/stitch/confirmed/watchlist/", "docs/planning/watchlist_psrs_20261126.json"),
    "Portfolio": ("design/frontend/stitch/confirmed/portfolio/", "docs/planning/portfolio_psrs_20261129.json"),
    "Goals": ("design/frontend/stitch/confirmed/goals/", "docs/planning/goals_psrs_20261129.json"),
    "Dashboard": ("design/frontend/stitch/confirmed/dashboard/", "docs/planning/dashboard_psrs_20261130.json"),
    "Alerts": ("design/frontend/stitch/confirmed/alerts/", "docs/planning/alerts_psrs_20261130.json"),
    "Search": ("design/frontend/stitch/confirmed/search/", "docs/planning/search_psrs_20261130.json"),
    "Settings": ("design/frontend/stitch/confirmed/settings/", "docs/planning/settings_psrs_20261130.json"),
    "About": ("design/frontend/stitch/confirmed/about/", "docs/planning/about_psrs_20261130.json"),
    "Essentials": ("design/frontend/stitch/confirmed/essentials/", "docs/planning/essentials_psrs_20261130.json"),
    "App shell (all pages)": ("design/frontend/stitch/confirmed/app_frame/", "docs/planning/app_frame_psrs_20261130.json"),
    "App frame (contract)": ("design/frontend/stitch/confirmed/app_frame/", "docs/planning/app_frame_psrs_20261130.json"),
    "Engine (no screen)": ("design/backend/async-jobs/async-catalog.json", "docs/planning/db_claude_core_rules_psrs_20261209.json"),
}
APPROVED_BY = {
    True: "the Developer (locked board; design/frontend/stitch/confirmed/STITCH_LOCK_REGISTRY.json)",
    False: "the Developer (locked back-end design; design/backend/be-lock.json, PROVISIONAL)",
}
DRAFTED_BY = "AI (Claude), checked by AGY; line check by the Developer pending"
DRAFTED_LATER = {"W19": "AI (Claude), read by the lead; line check by the Developer pending"}   # parts that AGY has not checked

# Engine features: the job they come from, for Offline and Risk class (they have no contract operation of their own).
# Offline: "offline" works without the network; "partly" needs it only for the outside call; "online" is a job
# that needs the network; while offline its outside call does not happen (each job has its own retry rule).
ENGINE = {
    "FEAT-231": ([], "partly"), "FEAT-232": ([], "offline"), "FEAT-233": (["testEmailAlert"], "online"),
    "FEAT-234": (["checkUpdates"], "online"), "FEAT-235": (["sendFeedback"], "online"), "FEAT-236": ([], "offline"),
    "FEAT-237": (["triggerSync"], "partly"), "FEAT-238": (["autoFetchSync"], "online"), "FEAT-239": (["deleteWatchBond"], "offline"),
}
ENGINE_SOURCE = {  # the locked back-end design each engine feature comes from
    "FEAT-237": "locked back-end design design/backend/service-layer-plan.json (SyncService.trigger_sync) · design/db/coverage/crud-matrix.json (SYS-FETCH-MERGE)",
}
# Screen features whose outside call is not a gateway in the back-end coverage (held features).
# Registered for a later version and not planned yet: no board, no contract, no table.
LATER = {"FEAT-241": "the Developer, 2026-12-26 (issue 534); no board and no design yet"}
ONLINE_FEATS = {"FEAT-163"}  # Google Drive backup connect flow (IF-EXT-002, behind the flag DRIVE_BACKUP)
OFFLINE_TEXT = {
    "offline": "works offline",
    "partly": "online only for the outside call (fetch, Google or update server); the rest works offline",
    "online": "needs the network (a background job; while offline its outside call does not happen — retry rule per job in design/backend/async-jobs/async-catalog.json)",
}

# Risk class (Feature Inventory 3.9). All data is the owner's own financial data on the owner's own phone, so the
# class sorts features by what a defect could do:
#   High   = could leak data, lose data or misuse a credential: Google sign-in and Gmail, feedback sent out,
#            removal or move of a bond, the privacy and lock controls, backup, and the data-clearing jobs.
#   Normal = could write a wrong value: every other feature that changes stored data or starts a fetch.
#   Low    = could only show a wrong or missing value or a layout fault: read-only and presentation features.
HIGH_OPS = {"startGmailConnect", "oauthCallback", "disconnectGmail", "startDriveConnect", "disconnectDrive", "createBackup", "restoreBackup", "setExtraLock", "removeExtraLock", "checkExtraLock", "testEmailAlert", "sendFeedback", "retryFeedback",
            "deleteWatchBond", "removeInvalidBond", "moveBond", "autoFetchConsent"}
HIGH_FEATS = {"FEAT-034", "FEAT-151", "FEAT-156", "FEAT-157", "FEAT-158", "FEAT-163", "FEAT-197", "FEAT-231", "FEAT-239", "FEAT-241"}
# Normal: writes stored data (a C, U or D letter in the coverage tables) or starts an outside call (a gateway, or an
# operation that fetches: checkUpdates, lookupIsin and the write-named operations).
WRITE = re.compile(r"^(create|update|delete|set|apply|archive|dismiss|mark|clear|trigger|refresh|move|remove|autoFetch|retry|send|checkUpdates|lookupIsin)")

COLS = ["Feature ID", "Feature Name", "One-sentence description", "Page", "Depends On", "Priority", "Status",
        "Release slice", "Owner", "Roles allowed", "Platforms", "Offline", "Risk class", "Size", "Feature flag",
        "Success measure", "Requirement links", "Source", "Approved by", "Drafted by", "Checked"]
STATUS = {"Draft", "Approved", "Built", "Verified", "Deferred", "Retired"}
PRIORITY = {"Must", "Should", "Could", "—"}
REQUIRED = ["Feature ID", "Feature Name", "One-sentence description", "Page", "Status", "Release slice", "Owner",
            "Roles allowed", "Platforms", "Offline", "Risk class", "Feature flag", "Source", "Approved by", "Drafted by"]
RESERVED = {"FEAT-227", "FEAT-228", "FEAT-229", "FEAT-230"}  # proposals FI-1 in the HTML: held, never reused


def cells(tr):
    return [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]


def table(path):
    s = rt.text(P(path))
    t = s[s.index("<table"):s.index("</table>")]
    rows = [cells(tr) for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)]
    return rows[0], rows[1:]


def to_csv(header, rows):
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return b.getvalue()


def coverage():
    cov = {r["id"]: r for r in rt.rows(P("design/backend/inputs/coverage.json")) if r["kind"] == "feature"}
    vendor = {r["Feature ID"]: r["Vendor"] for r in rt.rows(P("docs/planning/feature-component-map.json"))}
    for r in rt.rows(P("docs/planning/feature-inventory.json")):
        c = cov.get(r["Feature ID"])
        if c and c["status"] == "inferred" and r["Requirement links"].startswith("interface: "):
            c["operations"] = r["Requirement links"].removeprefix("interface: ").replace(",", "")
            told = vendor.get(r["Feature ID"], "")
            c["gateways"] = "" if told == "none" else told or c["gateways"]
    for f in LATER:  # the coverage is made from this list, so a new feature is not in it at the first run
        cov.setdefault(f, {"id": f, "status": "no-backend", "operations": "", "needs_tables": "", "gateways": ""})
    return cov


def derive(r, cov):
    fid = r["Feature ID"]
    if fid in ENGINE:
        ops, mode = ENGINE[fid]
        writes = False
        links = "— (engine job, no contract operation)"
    else:
        c = cov[fid]
        ops = c["operations"].split()
        mode = "partly" if (c["gateways"].strip() or fid in ONLINE_FEATS) else "offline"
        writes = bool(re.search(r":[A-Z]*[CUD]", c["needs_tables"]))
        links = "interface: " + ", ".join(ops) if ops else "— (presentation only)"
    board, doc = SOURCE[r["Page"]]
    r["Source"] = ENGINE_SOURCE.get(fid) or (f"locked board {board} · {doc}" if board.startswith("design/frontend/stitch/confirmed/") else f"locked back-end design {board} · {doc}")
    r["Approved by"] = APPROVED_BY[board.startswith("design/frontend/stitch/confirmed/")]
    r["Drafted by"] = DRAFTED_BY
    r["Offline"] = OFFLINE_TEXT[mode]
    if fid in HIGH_FEATS or HIGH_OPS & set(ops):
        r["Risk class"] = "High"
    elif writes or mode != "offline" or any(WRITE.match(o) for o in ops) or fid in ENGINE:
        r["Risk class"] = "Normal"
    else:
        r["Risk class"] = "Low"
    r["Requirement links"] = links
    if fid in LATER:
        r["Source"] = LATER[fid]
        r["Approved by"] = "registered by order of the Developer; plan and design are not approved yet"
        r["Offline"] = OFFLINE_TEXT["partly"]
        r["Drafted by"] = "AI (Claude), not audited yet"
        r["Requirement links"] = "WL-C34; no contract operation yet"
    return r


def validate(rows):
    errs = []
    ids = [r["Feature ID"] for r in rows]
    if len(ids) != len(set(ids)):
        errs.append("duplicate Feature ID")
    for r in rows:
        fid = r["Feature ID"]
        if not re.fullmatch(r"FEAT-\d{3}", fid): errs.append(f"{fid}: bad ID")
        if fid in RESERVED: errs.append(f"{fid}: reserved ID used")
        if r["Status"] not in STATUS: errs.append(f"{fid}: status {r['Status']!r}")
        if r["Priority"] not in PRIORITY: errs.append(f"{fid}: priority {r['Priority']!r}")
        for k in REQUIRED:
            if not r[k].strip(): errs.append(f"{fid}: blank {k}")
        if r["Status"] == "Retired" and not re.search(r"\d{4}-\d{2}-\d{2}.*(reason|because)", r["Checked"]):
            errs.append(f"{fid}: Retired without a date and reason in Checked")
        for d in re.findall(r"FEAT-\d{3}", r["Depends On"]):
            if d not in ids: errs.append(f"{fid}: depends on unknown {d}")
    return errs


def feature_inventory():
    rows = list(rt.rows(P("docs/planning/feature-inventory.json")))
    assert list(rows[0].keys()) == COLS, list(rows[0].keys())
    cov = coverage()
    rows = [derive(dict(r), cov) for r in rows]
    return rows, to_csv(COLS, [[r[c] for c in COLS] for r in rows])


VIEW = ["Feature ID", "Feature Name", "One-sentence description", "Page", "Depends On", "Priority", "Status", "Release slice", "Risk class", "Offline"]
CLS = ["id", "name", "desc", "page", "dep", "pri", "st", "sl", "risk", "off"]


def feature_view(all_rows):
    # The view shows the screen features only: the locked back-end design reads this table as its list of page
    # features (tools/be-design/gen_coverage.py, gen_plans.py) and traces the engine jobs on its own
    # (design/backend/async-jobs/async-catalog.json). The engine features stay in the CSV.
    s = rt.text(P("docs/planning/feature-inventory.html"))
    rows = [r for r in all_rows if r["Page"] != "Engine (no screen)"]
    eng = [r["Feature ID"] for r in all_rows if r["Page"] == "Engine (no screen)"]
    n = len(rows)
    first, last = rows[0]["Feature ID"], rows[-1]["Feature ID"]
    meta = (f'<div class="meta">{n} screen features · {first} … {last} · plus {len(eng)} engine features without a screen '
            f'({eng[0]} … {eng[-1]}, in the CSV only) · FEAT-227 … FEAT-230 held for the proposals FI-1 · '
            f'generated from <code>feature-inventory.json</code> (the one living file; all columns there) by '
            f'<code>docs/reviews/requirements/gen_handoff_files.py</code> — do not edit this table by hand</div>')
    s = re.sub(r'<div class="meta">.*?</div>', meta, s, count=1, flags=re.S)
    s = re.sub(r"<title>.*?</title>", f"<title>Feature Inventory (FI) — living document · {n} screen features</title>", s, count=1, flags=re.S)
    head = "<thead><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in VIEW) + "</tr></thead>"
    body = "\n".join("<tr>" + "".join(f'<td class="{c}">{html.escape(r[h])}</td>' for h, c in zip(VIEW, CLS)) + "</tr>" for r in rows)
    s = re.sub(r"<thead>.*?</tbody>", head + "\n<tbody>\n" + body + "\n</tbody>", s, count=1, flags=re.S)
    return s


CCOLS = ["Component ID", "Component", "Size", "Shared or page-specific", "Variants", "States", "New or reused",
         "Status", "Replaced by", "Flutter widget", "Design link", "Used by features", "Owner", "Drafted by"]
CSTATUS = {"proposed", "stable", "deprecated"}
SIZES = {"atom", "molecule", "organism"}
PAGE_DIR = {"Watchlist": "watchlist", "Portfolio": "portfolio", "Goals": "goals", "Goals page": "goals", "Dashboard": "dashboard",
            "Alerts": "alerts", "Search": "search", "Settings": "settings", "About": "about", "App frame": "app_frame"}


def design_link(r):
    cid, where = r["Component ID"], r["Shared or page-specific"]
    if cid.startswith("KIT"):
        return "design/frontend/stitch/confirmed/essentials/app_components.html"
    if where == "shared" or cid.startswith("E"):
        return "design/frontend/stitch/confirmed/essentials/app_essentials.html"
    return f"design/frontend/stitch/confirmed/{PAGE_DIR[where.split(' · ')[-1]]}/"


def component_inventory():
    """docs/planning/component-inventory.json is THE Component Inventory; Design link, Used by features and Drafted by
    are derived on every run (from the ID and page, and from the Components Used column of the feature map)."""
    rows = list(rt.rows(P("docs/planning/component-inventory.json")))
    assert list(rows[0].keys()) == CCOLS, list(rows[0].keys())
    used = {}
    for m in rt.rows(P("docs/planning/feature-component-map.json")):
        for t in re.split(r"[,;]", m["Components Used"]):
            used.setdefault(t.strip(), []).append(m["Feature ID"])
    for r in rows:
        r["Design link"] = design_link(r)
        f = used.get(r["Component ID"], [])
        r["Used by features"] = ", ".join(f) if f else "— (used by no feature)"
        r["Drafted by"] = DRAFTED_LATER.get(r["Component ID"], DRAFTED_BY)
    return rows, to_csv(CCOLS, [[r[c] for c in CCOLS] for r in rows])


REGISTER, INVENTORY = "docs/stack/stack-register.json", "docs/planning/component-inventory.json"
LIBRARY = ("name", "version", "owner", "decision")


def libraries():
    """The parts of other people, as the register names them (Adding a Library, 9.7); a part without one of the four facts is an error."""
    parts = [{k: str(one.get(k) or "") for k in LIBRARY} for one in rt.load(P(REGISTER))["components"]]
    return parts, [f"{REGISTER}: {one['name'] or 'a part'} has no {k}" for one in parts for k in LIBRARY if not one[k].strip()]


def save_libraries(parts):
    """The pieces of the pages stay as they are; only the second list is written."""
    record = rt.load(P(INVENTORY))
    word = rt.raised(record, INVENTORY, "libraries-of-the-register")
    new = {k: v for k, v in rt.rv.with_version(record, word).items() if k not in ("libraries", "columns", "rows", "line_end", "end")}
    new |= {"updatedOn": rt.datetime.datetime.now(rt.datetime.UTC).date().isoformat(), "libraries": parts}
    new |= {k: record[k] for k in ("columns", "rows", "line_end", "end") if k in record}
    P(INVENTORY).write_text(rt.dump(new), encoding="utf-8")


def validate_components(rows):
    errs, ids, widgets = [], [r["Component ID"] for r in rows], [r["Flutter widget"] for r in rows]
    if len(ids) != len(set(ids)): errs.append("duplicate Component ID")
    if len(widgets) != len(set(widgets)): errs.append("duplicate Flutter widget name")
    for r in rows:
        cid = r["Component ID"]
        if r["Status"] not in CSTATUS: errs.append(f"{cid}: status {r['Status']!r}")
        if r["Size"] not in SIZES: errs.append(f"{cid}: size {r['Size']!r}")
        if r["Status"] == "deprecated" and r["Replaced by"] in ("", "—"): errs.append(f"{cid}: deprecated without Replaced by")
        if not re.fullmatch(r"Dk[A-Z][A-Za-z0-9]*", r["Flutter widget"]): errs.append(f"{cid}: widget name {r['Flutter widget']!r}")
        for k in CCOLS:
            if not r[k].strip(): errs.append(f"{cid}: blank {k}")
        if not (P(r["Design link"])).exists(): errs.append(f"{cid}: design link missing {r['Design link']}")
    return errs


def validate_assets():
    errs = []
    for a in rt.rows(P("docs/planning/asset-inventory.json")):
        for k in ("Asset", "Kind", "Used for", "Source", "Licence", "Status"):
            if not a[k].strip(): errs.append(f"asset {a['Asset'] or '?'}: blank {k}")
    return errs


CVIEW = ["Component", "Size", "Shared or page-specific", "Variants", "States", "New or reused", "Status", "Flutter widget"]
CCLS = ["name", "size", "shared", "var", "stt", "nr", "cst", "wid"]


def component_view(rows):
    # The first six columns keep their order: docs/reviews/fe-design/check_components.py reads cells 0, 2 and 3.
    s = rt.text(P("docs/planning/component-inventory.html"))
    n = len(rows)
    meta = (f'<div class="meta">{n} components · generated from <code>component-inventory.json</code> (the one living file; all columns '
            f'there) by <code>docs/reviews/requirements/gen_handoff_files.py</code> — do not edit this table by hand · design system: '
            f'essentials E1–E22 + 40-type kit</div>')
    s = re.sub(r'<div class="meta">.*?</div>', meta, s, count=1, flags=re.S)
    s = re.sub(r"<title>.*?</title>", f"<title>Component Inventory (CI) — living document · {n} components</title>", s, count=1, flags=re.S)
    head = "<thead><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in CVIEW) + "</tr></thead>"
    def cell(r, h):
        return f"{r['Component ID']} · {r['Component']}" if h == "Component" else r[h]
    body = "\n".join("<tr>" + "".join(f'<td class="{c}">{html.escape(cell(r, h))}</td>' for h, c in zip(CVIEW, CCLS)) + "</tr>" for r in rows)
    s = re.sub(r"<thead>.*?</tbody>", head + "\n<tbody>\n" + body + "\n</tbody>", s, count=1, flags=re.S)
    return s


MAP_BASE = ["Feature ID", "Feature Name", "Page", "Components Used", "API Endpoint", "DB Table(s)", "Depends On", "Why", "Build Order", "Status"]
MAP_EXTRA = ["Needed by", "Vendor", "Processors (personal data)", "Roles allowed", "Feature flag", "NFR / security IDs", "Analytics events"]


def feature_map(fi_rows):
    """The map keeps its ten checklist columns first (the database tools read it by column name). Derived on every run:
    API Endpoint and DB Table(s) from the locked back-end coverage; Status from the Feature Inventory; Needed by from Depends On; Vendor from its gateways; Processors from
    design/integration/integration-design.json ("only Google touches personal data"); Roles allowed and Feature flag
    from the Feature Inventory."""
    cov = coverage()
    fi = {r["Feature ID"]: r for r in fi_rows}
    src = list(rt.rows(P("docs/planning/feature-component-map.json")))
    needed = {}
    for r in src:
        for d in re.findall(r"FEAT-\d{3}", r["Depends On"]):
            needed.setdefault(d, []).append(r["Feature ID"])
    out = []
    for r in src:
        fid = r["Feature ID"]
        c = cov[fid]
        ops, tabs = c["operations"].split(), c["needs_tables"].split()
        r = dict(r)
        r["API Endpoint"] = "contract: " + ", ".join(ops) if ops else "none — presentation only (no contract call)"
        r["DB Table(s)"] = ", ".join(tabs) if tabs else "none (no stored data)"
        gw = re.findall(r"(Source|GitHub Releases|Google|Feedback desk) gateway", c["gateways"])
        if fid in ONLINE_FEATS:
            gw.append("Google")  # Drive backup (IF-EXT-002), behind the flag DRIVE_BACKUP
        gw = sorted(set(gw))
        r["Needed by"] = ", ".join(needed.get(fid, [])) or "— (no feature depends on it)"
        r["Vendor"] = "; ".join(f"{g} gateway" for g in gw) if gw else "none"
        r["Processors (personal data)"] = ("Google (the owner's own account)" if {"Google", "Feedback desk"} & set(gw) else "none")
        r["Status"] = fi[fid]["Status"]  # one status per feature: the Feature Inventory's (Draft → Approved → Built → Verified)
        r["Roles allowed"] = fi[fid]["Roles allowed"]
        r["Feature flag"] = fi[fid]["Feature flag"]
        if fid in LATER:
            r["API Endpoint"] = "none yet — planned with the feature"
            r["DB Table(s)"] = "none yet — planned with the feature"
            r["Vendor"] = r["Processors (personal data)"] = "to be discussed: the Feedback way (FEAT-210, FEAT-235) or another one"
        r["NFR / security IDs"] = "— (not linked per feature yet)"
        r["Analytics events"] = "none (the app sends no analytics; ADR-OBS-0001)"
        out.append([r[h] for h in MAP_BASE + MAP_EXTRA])
    assert len(out) == len(cov) == 237, (len(out), len(cov))
    return out, to_csv(MAP_BASE + MAP_EXTRA, out)


def schema_tables():
    t = set()
    for f in ("design/db/schema.sql",):
        t |= set(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?\"?([a-z_]+)", rt.text(P(f))))
    return t


def validate_map(out, fi_rows, crows):
    """Feature-Comp Map 3.6: 0 blank cells, 0 IDs missing from the inventories, 0 operations missing from the contract,
    0 tables missing from the schema."""
    import yaml
    errs = []
    fids = {r["Feature ID"] for r in fi_rows}
    cids = {r["Component ID"] for r in crows}
    spec = yaml.safe_load(rt.text(P("contracts/openapi.yaml")))
    ops = {o["operationId"] for v in spec["paths"].values() for o in v.values() if isinstance(o, dict) and "operationId" in o}
    tables = schema_tables()
    H = MAP_BASE + MAP_EXTRA
    for row in out:
        r = dict(zip(H, row))
        fid = r["Feature ID"]
        for k in H:
            if not r[k].strip(): errs.append(f"map {fid}: blank {k}")
        if fid not in fids: errs.append(f"map {fid}: not in the Feature Inventory")
        for t in re.split(r"[,;]", r["Components Used"]):
            t = t.strip()
            if t != "local state only" and fid not in LATER and t not in cids: errs.append(f"map {fid}: component {t!r} not in the Component Inventory")
        if r["API Endpoint"].startswith("contract: "):
            for o in r["API Endpoint"][10:].split(", "):
                if o not in ops: errs.append(f"map {fid}: operation {o} not in contracts/openapi.yaml")
        for t in re.findall(r"([a-z_]+):[CRUD]+", r["DB Table(s)"]):
            if t not in tables: errs.append(f"map {fid}: table {t} not in the schema")
        for d in re.findall(r"FEAT-\d{3}", r["Depends On"]):
            if d not in fids: errs.append(f"map {fid}: depends on unknown {d}")
    # Feature-Comp Map 4.6: no cycles, and Build Order is a topological order (a feature is built after what it needs).
    rows = {dict(zip(H, x))["Feature ID"]: dict(zip(H, x)) for x in out}
    dep = {k: re.findall(r"FEAT-\d{3}", v["Depends On"]) for k, v in rows.items()}
    for k, ds in dep.items():
        for d in ds:
            if d in rows and int(rows[d]["Build Order"]) >= int(rows[k]["Build Order"]):
                errs.append(f"map {k}: Build Order {rows[k]['Build Order']} is not after {d} ({rows[d]['Build Order']})")
    state = {}
    def visit(u, path):
        state[u] = 1
        for v in dep.get(u, []):
            if state.get(v) == 1: errs.append("map: dependency cycle " + " → ".join(path + [v]))
            elif v in dep and not state.get(v): visit(v, path + [v])
        state[u] = 2
    for k in dep:
        if not state.get(k): visit(k, [k])
    return errs


def main():
    check = "--check" in sys.argv
    rows, fi_csv = feature_inventory()
    crows, ci_csv = component_inventory()
    mrows, map_csv = feature_map(rows)
    parts, part_errs = libraries()
    errs = part_errs + validate(rows) + validate_components(crows) + validate_assets() + validate_map(mrows, rows, crows)
    targets = {
        "docs/planning/feature-inventory.json": fi_csv,
        "docs/planning/feature-inventory.html": feature_view(rows),
        "docs/planning/component-inventory.json": ci_csv,
        "docs/planning/component-inventory.html": component_view(crows),
        "docs/planning/feature-component-map.json": map_csv,
    }
    stale = []
    for path, new in targets.items():
        old = rt.text(P(path)) if P(path).exists() else None
        if new != old:
            stale.append(path)
            if not check:
                rt.save(P(path), new)
    if rt.load(P(INVENTORY)).get("libraries") != parts:
        stale.append(f"{INVENTORY} (libraries)")
        if not check:
            save_libraries(parts)
    for e in errs:
        print("ERROR", e)
    if check:
        print("handoff files:", ("stale: " + ", ".join(stale)) if stale else f"current ({len(targets)} files)", f"· feature inventory {len(rows)} rows · {len(errs)} error(s)")
        sys.exit(1 if stale or errs else 0)
    print("handoff files written:", ", ".join(stale) or "none changed", f"· {len(errs)} error(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
