#!/usr/bin/env python3
"""Traceability matrix (requirements checklist 02 documentation, Traceability).

docs/planning/traceability-matrix.csv is ONE living file with a row for every feature and every requirement of
every kind. The tool rebuilds the descriptive columns from their sources on every run and keeps the hand-owned
evidence columns (GitHub Issue, Test file, Defect, Build/Commit, Test result date) of each row by its ID:

  feature      docs/planning/feature-inventory.csv  (+ components, operations, tables from feature-component-map.csv)
  requirement  docs/requirements/dk_bond_tracker_global_rtm_20261130.json  (attributes from the PRD and the core data rules)
  nfr          design/nfr/nfr-design.json  baseline NFR register
  security     design/security/security-design.json  security requirements SEC-nn
  interface    design/integration/catalog.json  outside interfaces IF-EXT-nnn

    python3 -B docs/reviews/requirements/gen_traceability.py          # write
    python3 -B docs/reviews/requirements/gen_traceability.py --check  # fail when stale or a gap rule breaks
"""
import csv, io, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
OUT = "docs/planning/traceability-matrix.csv"
VERSION = "1.0.0+all-requirement-kinds"

COLS = ["ID", "Kind", "Requirement version", "Description", "Source", "Design element", "Verification method",
        "Test case", "Test file", "GitHub Issue", "Status", "Defect", "Owner", "Build/Commit", "Test result date", "Note"]
HAND = ["Test file", "GitHub Issue", "Defect", "Build/Commit", "Test result date"]
STATUS = {"Draft", "Implemented", "Partial", "Verified", "Deferred", "Retired"}
RTM_STATUS = {"accepted": "Draft", "on_hold": "Deferred", "superseded": "Retired"}


def load(p):
    return json.loads(P(p).read_text(encoding="utf-8"))


def walk(x, pred):
    if isinstance(x, dict):
        if pred(x):
            yield x
        for v in x.values():
            yield from walk(v, pred)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v, pred)


def old_rows():
    if not P(OUT).exists():
        return {}
    rows = list(csv.DictReader(P(OUT).open(encoding="utf-8")))
    key = "ID" if rows and "ID" in rows[0] else "Feature ID"
    out = {}
    for r in rows:
        out[r[key]] = {h: r.get(h if h != "GitHub Issue" else "GitHub Issue", "—") or "—" for h in HAND}
    return out


def build():
    old = old_rows()
    rows = []
    # features
    fmap = {r["Feature ID"]: r for r in csv.DictReader(P("docs/planning/feature-component-map.csv").open(encoding="utf-8"))}
    for f in csv.DictReader(P("docs/planning/feature-inventory.csv").open(encoding="utf-8")):
        m = fmap.get(f["Feature ID"])
        design = (f"components {m['Components Used']}; {m['API Endpoint']}; tables {m['DB Table(s)']}" if m
                  else "engine job (design/backend/async/async-catalog.json); not yet in the feature map")
        rows.append({"ID": f["Feature ID"], "Kind": "feature", "Requirement version": "feature-inventory.csv (git history)",
                     "Description": f"{f['Feature Name']} — {f['One-sentence description']}", "Source": f["Source"],
                     "Design element": design,
                     "Verification method": "test (widget or integration test per the Test Plan levels L2 / L3)" + (" and review (AGY and OpenCode, high risk)" if f["Risk class"] == "High" else ""),
                     "Test case": "— (written with the feature spec)", "Status": f["Status"], "Owner": f["Owner"],
                     "Note": f"risk {f['Risk class']}; priority {f['Priority']}"})
    # requirements (RTM) with attributes from the PRD and the core data rules
    attrs = {}
    for p in ("docs/requirements/dk_bond_tracker_global_prd_20261130.json", "docs/requirements/db_claude_core_rules_psrs_20261209.json"):
        d = load(p)
        for r in d["requirements"]:
            attrs[r["id"]] = (r, p.split("/")[-1], d["version"])
    for r in load("docs/requirements/dk_bond_tracker_global_rtm_20261130.json")["rows"]:
        a, f, v = attrs[r["requirement_id"]]
        rows.append({"ID": r["requirement_id"], "Kind": "requirement", "Requirement version": f"{f} {v} · changed {a.get('changed', '—')}",
                     "Description": r["requirement_text"], "Source": a.get("source", "—"),
                     "Design element": ("contract: " + ", ".join(r["contract_items"])) if isinstance(r["contract_items"], list) else r["contract_items"],
                     "Verification method": a.get("verification_method", "—"), "Test case": r["test_case_id"],
                     "Status": RTM_STATUS[r["status"]], "Owner": a.get("owner", "Developer"),
                     "Note": f"area {r['area']}; phase {r['phase']}; priority {a.get('priority', '—')}; covers {r['covers']}"})
    # non-functional
    nfr = load("design/nfr/nfr-design.json")
    for n in walk(nfr, lambda x: re.fullmatch(r"NFR-[A-Z]+-\d{3}", str(x.get("id", ""))) and "statement" in x):
        rows.append({"ID": n["id"], "Kind": "nfr", "Requirement version": f"nfr-design.json {nfr.get('version', '—')}",
                     "Description": f"{n['statement']} (metric: {n.get('metric', '—')}; threshold: {n.get('threshold', '—')})",
                     "Source": "design/nfr/nfr-design.json baseline NFR register", "Design element": n.get("coverage", "—"),
                     "Verification method": n.get("verification", "—"), "Test case": "— (Test Plan §9)",
                     "Status": "Draft", "Owner": "Developer", "Note": f"priority {n.get('priority', '—')}"})
    # security
    sec = load("design/security/security-design.json")
    for s in walk(sec, lambda x: re.fullmatch(r"SEC-\d+", str(x.get("id", ""))) and "text" in x):
        rows.append({"ID": s["id"], "Kind": "security", "Requirement version": f"security-design.json {sec.get('version', '—')}",
                     "Description": s["text"], "Source": s.get("maps_to", "—"), "Design element": "design/security/security-design.json controls",
                     "Verification method": "test (security tests, Test Plan §9) and review (AGY as security reviewer)",
                     "Test case": "— (Test Plan §9)", "Status": "Draft", "Owner": "Developer", "Note": "high risk: two methods"})
    # interfaces
    cat = load("design/integration/catalog.json")
    seen = {}
    for s in cat["seams"]:
        seen.setdefault(s["interface_id"], []).append(s)
    for iid, ss in sorted(seen.items()):
        providers = ", ".join(sorted({x["provider"] for x in ss}))
        rows.append({"ID": iid, "Kind": "interface", "Requirement version": f"integration catalog.json {cat.get('version', '—')}",
                     "Description": f"{ss[0]['purpose']} ({providers})", "Source": "design/integration/catalog.json",
                     "Design element": "; ".join(sorted({x.get('wrapper', '—') for x in ss})),
                     "Verification method": "test (contract tests against recorded fixtures, design/integration/fixtures)",
                     "Test case": "— (Test Plan, interface level)", "Status": "Draft", "Owner": "Developer", "Note": f"{len(ss)} seam(s)"})
    for r in rows:
        r.update(old.get(r["ID"], {h: "—" for h in HAND}))
    return rows


def validate(rows):
    errs = []
    ids = [r["ID"] for r in rows]
    if len(ids) != len(set(ids)):
        errs.append("duplicate ID")
    feats = {r["Feature ID"] for r in csv.DictReader(P("docs/planning/feature-inventory.csv").open(encoding="utf-8"))}
    for r in rows:
        if r["Status"] not in STATUS: errs.append(f"{r['ID']}: status {r['Status']!r}")
        for k in COLS:
            if not str(r[k]).strip(): errs.append(f"{r['ID']}: blank {k}")
        if r["Status"] == "Verified" and (r["Test file"] in ("", "—") or r["Build/Commit"] in ("", "—")):
            errs.append(f"{r['ID']}: Verified without a test file and a build")  # Traceability 4.3, 6.2
        if r["Kind"] == "feature" and r["ID"] not in feats:
            errs.append(f"{r['ID']}: not in the Feature Inventory")
    return errs


def to_csv(rows):
    b = io.StringIO()
    w = csv.DictWriter(b, COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return b.getvalue()


def main():
    rows = build()
    errs = validate(rows)
    text = to_csv(rows)
    old = P(OUT).read_text(encoding="utf-8") if P(OUT).exists() else None
    for e in errs:
        print("ERROR", e)
    kinds = {}
    for r in rows:
        kinds[r["Kind"]] = kinds.get(r["Kind"], 0) + 1
    summary = " · ".join(f"{k} {v}" for k, v in kinds.items())
    if "--check" in sys.argv:
        print("traceability:", "stale" if text != old else "current", f"· {len(rows)} rows ({summary}) · {len(errs)} error(s)")
        sys.exit(1 if text != old or errs else 0)
    P(OUT).write_text(text, encoding="utf-8")
    print("traceability written", f"· {len(rows)} rows ({summary}) · {len(errs)} error(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
