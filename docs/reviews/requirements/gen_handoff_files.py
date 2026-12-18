#!/usr/bin/env python3
"""Handoff files (requirements checklist 02 documentation: Handoff 2.3, 2.4, 2.10, 3.4; Feature Inventory 2.1–2.7, 3.9, 3.10, 4.4).

Sources, nothing typed twice:
  * docs/planning/feature-inventory.csv  — THE Feature Inventory (one living file). Edit it by hand, except the
    derived columns below, which this tool refreshes on every run:
      Source, Approved by, Drafted by  — from the page (locked board + area requirement document)
      Offline                          — from the gateways of the locked back-end coverage
      Risk class                       — from the contract operations and the rule in RISK below
      Requirement links                — the contract operations of the feature (interface requirements)
  * docs/planning/feature-inventory.html — a view: its table and header line are generated from the CSV.
  * docs/planning/component-inventory.html (living document) -> docs/planning/component-inventory.csv
  * design/backend/coverage/coverage.csv (locked back-end coverage) -> the "API Endpoint" and "DB Table(s)"
    columns of docs/planning/feature-component-map.csv (every other column of the map is kept as it is).

    python3 -B docs/reviews/requirements/gen_handoff_files.py          # write
    python3 -B docs/reviews/requirements/gen_handoff_files.py --check  # fail when stale or invalid
"""
import csv, html, io, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
VERSION = "1.1.3+retirement-check"

SOURCE = {
    "Watchlist": ("frontend/confirmed/watchlist/", "docs/requirements/watchlist_psrs_20261126.json"),
    "Portfolio": ("frontend/confirmed/portfolio/", "docs/requirements/portfolio_psrs_20261129.json"),
    "Goals": ("frontend/confirmed/goals/", "docs/requirements/goals_psrs_20261129.json"),
    "Dashboard": ("frontend/confirmed/dashboard/", "docs/requirements/dashboard_psrs_20261130.json"),
    "Alerts": ("frontend/confirmed/alerts/", "docs/requirements/alerts_psrs_20261130.json"),
    "Search": ("frontend/confirmed/search/", "docs/requirements/search_psrs_20261130.json"),
    "Settings": ("frontend/confirmed/settings/", "docs/requirements/settings_psrs_20261130.json"),
    "About": ("frontend/confirmed/about/", "docs/requirements/about_psrs_20261130.json"),
    "Essentials": ("frontend/confirmed/essentials/", "docs/requirements/essentials_psrs_20261130.json"),
    "App shell (all pages)": ("frontend/confirmed/app_frame/", "docs/requirements/app_frame_psrs_20261130.json"),
    "App frame (contract)": ("frontend/confirmed/app_frame/", "docs/requirements/app_frame_psrs_20261130.json"),
    "Engine (no screen)": ("design/backend/async/async-catalog.json", "docs/requirements/db_claude_core_rules_psrs_20261209.json"),
}
APPROVED_BY = {
    True: "the Developer (locked board; frontend/confirmed/STITCH_LOCK_REGISTRY.json)",
    False: "the Developer (locked back-end design; design/backend/be-lock.json, PROVISIONAL)",
}
DRAFTED_BY = "AI (Claude), checked by AGY; line check by the Developer pending"

# Engine features: the job they come from, for Offline and Risk class (they have no contract operation of their own).
# Offline: "offline" works without the network; "partly" needs it only for the outside call; "online" is a job
# that needs the network; while offline its outside call does not happen (each job has its own retry rule).
ENGINE = {
    "FEAT-231": ([], "partly"), "FEAT-232": ([], "offline"), "FEAT-233": (["testEmailAlert"], "online"),
    "FEAT-234": (["checkUpdates"], "online"), "FEAT-235": (["sendFeedback"], "online"), "FEAT-236": ([], "offline"),
    "FEAT-237": (["triggerSync"], "partly"), "FEAT-238": (["autoFetchSync"], "online"), "FEAT-239": (["deleteWatchBond"], "offline"),
}
ENGINE_SOURCE = {  # the locked back-end design each engine feature comes from
    "FEAT-237": "locked back-end design design/backend/service-layer-plan.json (SyncService.trigger_sync) · design/db/coverage/crud-matrix.csv (SYS-FETCH-MERGE)",
}
# Screen features whose outside call is not a gateway in the back-end coverage (held features).
ONLINE_FEATS = {"FEAT-163"}  # Google Drive backup connect flow (IF-EXT-002, held until SEC-P7)
OFFLINE_TEXT = {
    "offline": "works offline",
    "partly": "online only for the outside call (fetch, Google or update server); the rest works offline",
    "online": "needs the network (a background job; while offline its outside call does not happen — retry rule per job in design/backend/async/async-catalog.json)",
}

# Risk class (Feature Inventory 3.9). All data is the owner's own financial data on the owner's own phone, so the
# class sorts features by what a defect could do:
#   High   = could leak data, lose data or misuse a credential: Google sign-in and Gmail, feedback sent out,
#            removal or move of a bond, the privacy and lock controls, backup, and the data-clearing jobs.
#   Normal = could write a wrong value: every other feature that changes stored data or starts a fetch.
#   Low    = could only show a wrong or missing value or a layout fault: read-only and presentation features.
HIGH_OPS = {"startGmailConnect", "oauthCallback", "disconnectGmail", "testEmailAlert", "sendFeedback", "retryFeedback",
            "deleteWatchBond", "removeInvalidBond", "moveBond", "autoFetchConsent"}
HIGH_FEATS = {"FEAT-034", "FEAT-151", "FEAT-156", "FEAT-157", "FEAT-158", "FEAT-163", "FEAT-197", "FEAT-231", "FEAT-239"}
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
    s = P(path).read_text(encoding="utf-8")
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
    return {r["id"]: r for r in csv.DictReader(P("design/backend/coverage/coverage.csv").open(encoding="utf-8")) if r["kind"] == "feature"}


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
    r["Source"] = ENGINE_SOURCE.get(fid) or (f"locked board {board} · {doc}" if board.startswith("frontend/") else f"locked back-end design {board} · {doc}")
    r["Approved by"] = APPROVED_BY[board.startswith("frontend/")]
    r["Drafted by"] = DRAFTED_BY
    r["Offline"] = OFFLINE_TEXT[mode]
    if fid in HIGH_FEATS or HIGH_OPS & set(ops):
        r["Risk class"] = "High"
    elif writes or mode != "offline" or any(WRITE.match(o) for o in ops) or fid in ENGINE:
        r["Risk class"] = "Normal"
    else:
        r["Risk class"] = "Low"
    r["Requirement links"] = links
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
    rows = list(csv.DictReader(P("docs/planning/feature-inventory.csv").open(encoding="utf-8")))
    assert list(rows[0].keys()) == COLS, list(rows[0].keys())
    cov = coverage()
    rows = [derive(dict(r), cov) for r in rows]
    return rows, to_csv(COLS, [[r[c] for c in COLS] for r in rows])


VIEW = ["Feature ID", "Feature Name", "One-sentence description", "Page", "Depends On", "Priority", "Status", "Release slice", "Risk class", "Offline"]
CLS = ["id", "name", "desc", "page", "dep", "pri", "st", "sl", "risk", "off"]


def feature_view(all_rows):
    # The view shows the screen features only: the locked back-end design reads this table as its list of page
    # features (design/backend/tools/gen_coverage.py, gen_plans.py) and traces the engine jobs on its own
    # (design/backend/async/async-catalog.json). The engine features stay in the CSV.
    s = P("docs/planning/feature-inventory.html").read_text(encoding="utf-8")
    rows = [r for r in all_rows if r["Page"] != "Engine (no screen)"]
    eng = [r["Feature ID"] for r in all_rows if r["Page"] == "Engine (no screen)"]
    n = len(rows)
    first, last = rows[0]["Feature ID"], rows[-1]["Feature ID"]
    meta = (f'<div class="meta">{n} screen features · {first} … {last} · plus {len(eng)} engine features without a screen '
            f'({eng[0]} … {eng[-1]}, in the CSV only) · FEAT-227 … FEAT-230 held for the proposals FI-1 · '
            f'generated from <code>feature-inventory.csv</code> (the one living file; all columns there) by '
            f'<code>docs/reviews/requirements/gen_handoff_files.py</code> — do not edit this table by hand</div>')
    s = re.sub(r'<div class="meta">.*?</div>', meta, s, count=1, flags=re.S)
    s = re.sub(r"<title>.*?</title>", f"<title>Feature Inventory (FI) — living document · {n} screen features</title>", s, count=1, flags=re.S)
    head = "<thead><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in VIEW) + "</tr></thead>"
    body = "\n".join("<tr>" + "".join(f'<td class="{c}">{html.escape(r[h])}</td>' for h, c in zip(VIEW, CLS)) + "</tr>" for r in rows)
    s = re.sub(r"<thead>.*?</tbody>", head + "\n<tbody>\n" + body + "\n</tbody>", s, count=1, flags=re.S)
    return s


def component_inventory():
    head, rows = table("docs/planning/component-inventory.html")
    assert head == ["Component", "Size", "Shared or page-specific", "Variants", "States", "New or reused"], head
    return to_csv(head + ["Drafted by"], [r + [DRAFTED_BY] for r in rows])


def feature_map():
    cov = coverage()
    src = list(csv.DictReader(P("docs/planning/feature-component-map.csv").open(encoding="utf-8")))
    head = list(src[0].keys())
    out = []
    for r in src:
        c = cov[r["Feature ID"]]
        ops, tabs = c["operations"].split(), c["needs_tables"].split()
        r = dict(r)
        r["API Endpoint"] = "contract: " + ", ".join(ops) if ops else "none — presentation only (no contract call)"
        r["DB Table(s)"] = ", ".join(tabs) if tabs else "none (no stored data)"
        out.append([r[h] for h in head])
    assert len(out) == len(cov) == 226, (len(out), len(cov))
    return to_csv(head, out)


def main():
    check = "--check" in sys.argv
    rows, fi_csv = feature_inventory()
    errs = validate(rows)
    targets = {
        "docs/planning/feature-inventory.csv": fi_csv,
        "docs/planning/feature-inventory.html": feature_view(rows),
        "docs/planning/component-inventory.csv": component_inventory(),
        "docs/planning/feature-component-map.csv": feature_map(),
    }
    stale = []
    for path, new in targets.items():
        old = P(path).read_text(encoding="utf-8") if P(path).exists() else None
        if new != old:
            stale.append(path)
            if not check:
                P(path).write_text(new, encoding="utf-8")
    for e in errs:
        print("ERROR", e)
    if check:
        print("handoff files:", ("stale: " + ", ".join(stale)) if stale else f"current ({len(targets)} files)", f"· feature inventory {len(rows)} rows · {len(errs)} error(s)")
        sys.exit(1 if stale or errs else 0)
    print("handoff files written:", ", ".join(stale) or "none changed", f"· {len(errs)} error(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
