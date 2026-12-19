#!/usr/bin/env python3
"""Check the interface requirements (requirements checklist 04; docs/planning/interface-requirements.md).

  * every inventory id appears in the N² matrix (§5);
  * every arrow of the context diagram carries an IR-NNN id and every id is one inventory row (0 arrows without a row,
    0 rows without an arrow), ids unique, never IR-000;
  * every row has all inventory columns filled; direction, criticality and status use the allowed words;
  * every seam of design/integration/catalog.json (IF-EXT-nnn) appears in the Design ID column;
  * every data flow of the architecture context (design/architecture/architecture-design.json › context.pass2.data_flows)
    is mapped to an IR row in FLOW_MAP below — a new flow in the architecture fails this check until it is mapped;
  * every open handoff or item id cited (HO-*, TP3-P*, DB-HO-*, SEC-P*, OD-*) is in the whole-document lock's open_items;
  * the operation count stated for IR-002 equals the operations in contracts/openapi.yaml.

Usage: python3 -B docs/reviews/requirements/check_interface_requirements.py
"""
import json
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[3]
DOC = ROOT / "docs/planning/interface-requirements.md"
COLS = ["ID", "Name", "Type", "Direction", "Counterpart and contact", "Our owner", "Criticality (journey that stops)",
        "Highest data class (fields)", "Status", "Detail designed in", "Design ID"]
FLOW_MAP = {
    "owner → app": "IR-001", "app → owner": "IR-001",
    "app → public sources": "IR-003", "public sources → app": "IR-003",
    "app → Google (OAuth)": "IR-004", "Google → app": "IR-004", "app → Gmail API": "IR-004",
    "app → GitHub": "IR-007", "GitHub → owner": "IR-007",
    "app ↔ Android OS": "IR-008",
    "phone → Developer (USB)": "IR-010",
}


def main():
    errs = []
    t = DOC.read_text(encoding="utf-8")
    arrows = re.findall(r"--\s*(IR-\d{3})\b", t.split("```mermaid", 1)[1].split("```", 1)[0]) if "```mermaid" in t else []
    if not arrows:
        errs.append("context diagram: no mermaid block or no labelled arrows")
    sec = t.split("## 4. Interface inventory", 1)[1].split("\n## ", 1)[0]
    lines = [l for l in sec.splitlines() if l.startswith("| ")]
    head = [c.strip() for c in lines[0].strip("|").split("|")]
    if head != COLS:
        errs.append(f"inventory columns differ from {COLS}")
    rows = []
    for l in lines[1:]:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if len(cells) != len(COLS):
            errs.append(f"row with {len(cells)} cells: {cells[0]}")
            continue
        r = dict(zip(COLS, cells))
        rows.append(r)
        for c in COLS[:-1]:
            if not r[c] or r[c] == "—":
                errs.append(f"{r['ID']}: {c} is empty")
        if not re.fullmatch(r"IR-(?!000)\d{3}", r["ID"]):
            errs.append(f"{r['ID']}: id must be IR-NNN")
        if not re.match(r"(both|in|out)\b", r["Direction"]):
            errs.append(f"{r['ID']}: direction must start with in, out or both")
        if not re.match(r"(must-work|nice-to-have)\b", r["Criticality (journey that stops)"]):
            errs.append(f"{r['ID']}: criticality must start with must-work or nice-to-have")
        if not re.match(r"(planned|agreed|built|verified|retired)\b", r["Status"]):
            errs.append(f"{r['ID']}: status must start with planned, agreed, built, verified or retired")
        if not re.search(r"\b(public|internal|confidential|restricted)\b", r["Highest data class (fields)"]):
            errs.append(f"{r['ID']}: no data class named")
    ids = [r["ID"] for r in rows]
    if len(ids) != len(set(ids)):
        errs.append("duplicate inventory ids")
    for a in sorted(set(arrows) - set(ids)):
        errs.append(f"arrow {a} has no inventory row")
    for i in sorted(set(ids) - set(arrows)):
        errs.append(f"inventory row {i} has no arrow on the context diagram")
    n2 = t.split("## 5. N² matrix", 1)[1].split("\n## ", 1)[0] if "## 5. N² matrix" in t else ""
    for i in ids:
        if i not in n2:
            errs.append(f"{i} does not appear in the N² matrix (§5)")
    seams = {s["interface_id"] for s in json.loads((ROOT / "design/integration/catalog.json").read_text(encoding="utf-8"))["seams"]}
    design_ids = set(re.findall(r"IF-EXT-\d{3}", " ".join(r["Design ID"] for r in rows)))
    for s in sorted(seams - design_ids):
        errs.append(f"catalog seam {s} has no inventory row")
    flows = json.loads((ROOT / "design/architecture/architecture-design.json").read_text(encoding="utf-8"))["context"]["pass2"]["data_flows"]
    for f in flows:
        ir = FLOW_MAP.get(f["flow"])
        if not ir:
            errs.append(f"architecture data flow '{f['flow']}' is not mapped to an IR row (FLOW_MAP)")
        elif ir not in ids:
            errs.append(f"architecture data flow '{f['flow']}' maps to missing {ir}")
    o = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))
    n_ops = sum(1 for p in o["paths"].values() for m in p if m in ("get", "post", "put", "patch", "delete"))
    ir2 = next((r for r in rows if r["ID"] == "IR-002"), None)
    if ir2 and f"{n_ops} operations" not in ir2["Status"]:
        errs.append(f"IR-002 status must name the {n_ops} operations of contracts/openapi.yaml")
    lock = ROOT / "docs/planning/locks/interface-requirements-v0.2.0.json"
    if lock.exists():
        listed = " ".join(json.loads(lock.read_text(encoding="utf-8")).get("open_items", []))
        for oid in sorted(set(re.findall(r"\b(HO-[A-Z]+-\d+|TP3-P\d+|DB-HO-\d+|SEC-P\d+|OD-[A-Z]+-\d+)\b", t))):
            if oid not in listed:
                errs.append(f"{oid} is cited in the document but missing from the lock's open_items")
    for e in errs:
        print("ERROR", e)
    print(f"interface requirements: {len(rows)} interfaces · {len(set(arrows))} diagram arrows · {len(flows)} architecture flows mapped · {len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
