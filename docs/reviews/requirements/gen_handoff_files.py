#!/usr/bin/env python3
"""Handoff files (requirements checklist 02 documentation, Handoff 2.3, 2.4, 2.10, 3.4).

One source per fact, nothing typed twice:
  * docs/planning/feature-inventory.html   (living document)  -> docs/planning/feature-inventory.csv
  * docs/planning/component-inventory.html (living document)  -> docs/planning/component-inventory.csv
  * design/backend/coverage/coverage.csv   (locked back-end coverage: contract operations and the
    tables each feature reads or writes, from the locked database CRUD matrix)
      -> the "API Endpoint" and "DB Table(s)" columns of docs/planning/feature-component-map.csv
    (every other column of the map is kept as it is).

The CSV files are generated: edit the HTML inventories or the back-end coverage, then run
    python3 -B docs/reviews/requirements/gen_handoff_files.py          # write
    python3 -B docs/reviews/requirements/gen_handoff_files.py --check  # fail when stale
"""
import csv, html, io, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
VERSION = "1.0.0+handoff-csv-and-map-operations"

# Elicitation source of each page (Handoff 2.3): the locked board and the area requirement document.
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
}
APPROVED_BY = "the Developer (locked board; frontend/confirmed/STITCH_LOCK_REGISTRY.json)"
DRAFTED_BY = "AI (Claude), checked by AGY; line check by the Developer pending"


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


def feature_inventory():
    head, rows = table("docs/planning/feature-inventory.html")
    assert head == ["Feature ID", "Feature Name", "One-sentence description", "Page", "Depends On", "Priority", "Status"], head
    out = []
    for r in rows:
        board, doc = SOURCE[r[3]]
        out.append(r + [f"locked board {board} · {doc}", APPROVED_BY, DRAFTED_BY])
    return to_csv(head + ["Source", "Approved by", "Drafted by"], out)


def component_inventory():
    head, rows = table("docs/planning/component-inventory.html")
    assert head == ["Component", "Size", "Shared or page-specific", "Variants", "States", "New or reused"], head
    return to_csv(head + ["Drafted by"], [r + [DRAFTED_BY] for r in rows])


def feature_map():
    cov = {r["id"]: r for r in csv.DictReader(P("design/backend/coverage/coverage.csv").open(encoding="utf-8")) if r["kind"] == "feature"}
    src = list(csv.DictReader(P("docs/planning/feature-component-map.csv").open(encoding="utf-8")))
    head = list(src[0].keys())
    out = []
    for r in src:
        c = cov[r["Feature ID"]]
        ops = c["operations"].split()
        tabs = c["needs_tables"].split()
        r = dict(r)
        r["API Endpoint"] = "contract: " + ", ".join(ops) if ops else "none — presentation only (no contract call)"
        r["DB Table(s)"] = ", ".join(tabs) if tabs else "none (no stored data)"
        out.append([r[h] for h in head])
    assert len(out) == len(cov) == 226, (len(out), len(cov))
    return to_csv(head, out)


TARGETS = {
    "docs/planning/feature-inventory.csv": feature_inventory,
    "docs/planning/component-inventory.csv": component_inventory,
    "docs/planning/feature-component-map.csv": feature_map,
}


def main():
    check = "--check" in sys.argv
    stale = []
    for path, make in TARGETS.items():
        new = make()
        old = P(path).read_text(encoding="utf-8") if P(path).exists() else None
        if new != old:
            stale.append(path)
            if not check:
                P(path).write_text(new, encoding="utf-8")
    if check:
        print("handoff files:", "stale: " + ", ".join(stale) if stale else "current (3 files)")
        sys.exit(1 if stale else 0)
    print("handoff files written:", ", ".join(stale) or "none changed")


if __name__ == "__main__":
    main()
