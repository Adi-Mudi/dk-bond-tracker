#!/usr/bin/env python3
"""Check the design-constraint registry (requirements checklist 05; docs/planning/design-constraints.json).

  * the registry table has the checklist's columns; ids DC-NNN, unique, never DC-000;
  * category is one of the taxonomy; negotiable is "no"; review date is a date, or a named event with a date cap,
    never more than 12 months after the version date;
    status starts with active, open or lifted; source, impact, owner and verification are filled;
  * the source checklists (§4, §4b) visit every external-force (4.1–4.18) and internal-force (5.1–5.12) category, each with DC ids or
    "none — reason", and every DC id it names exists;
  * docs/planning/assumptions.json exists (assumptions are kept apart).

Usage: python3 -B docs/reviews/requirements/check_design_constraints.py
"""
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt

ROOT = pathlib.Path(__file__).resolve().parents[3]
DOC = ROOT / "docs/planning/design-constraints.json"
COLS = ["ID", "Constraint", "Category", "Source", "Impact", "Owner", "Verification", "Negotiable", "Review date", "Status",
        "Cost of compliance", "Linked decisions and requirements"]
CATS = {"legal", "platform", "contractual", "technical", "organisational", "convention", "budget", "schedule", "legacy"}
EVENTS = {"first build", "first release", "first release build", "before each release"}
CAP = "9999-12-31"


def table(text, heading):
    part = text.split(heading, 1)[1].split("\n## ", 1)[0]
    lines = [l for l in part.splitlines() if l.startswith("| ")]
    head = [c.strip() for c in lines[0].strip().strip("|").split("|")]
    return head, [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines[1:]]


def main():
    errs = []
    t = rt.text(DOC)
    vdate = re.search(r"\| Version \| \S+ · (\d{4})-(\d{2}-\d{2})", t)
    global CAP
    CAP = f"{int(vdate.group(1)) + 1}-{vdate.group(2)}" if vdate else "9999-12-31"
    head, rows = table(t, "## 3. Registry")
    if head != COLS:
        errs.append(f"registry columns differ from {COLS}")
    ids = []
    for c in rows:
        if len(c) != len(COLS):
            errs.append(f"row with {len(c)} cells: {c[0]}")
            continue
        r = dict(zip(COLS, c))
        ids.append(r["ID"])
        if not re.fullmatch(r"DC-(?!000)\d{3}", r["ID"]):
            errs.append(f"{r['ID']}: id must be DC-NNN")
        if r["Category"] not in CATS:
            errs.append(f"{r['ID']}: category {r['Category']!r} not in the taxonomy")
        if r["Negotiable"] != "no":
            errs.append(f"{r['ID']}: negotiable must be 'no' (a negotiable limit is a decision)")
        m = re.fullmatch(r"(?:(?P<ev>[a-z ]+) or )?(?P<d>\d{4}-\d{2}-\d{2})(?:, whichever is first)?", r["Review date"])
        if not m or (m.group("ev") and m.group("ev") not in EVENTS):
            errs.append(f"{r['ID']}: review date must be YYYY-MM-DD or '<event> or YYYY-MM-DD, whichever is first' (events: {sorted(EVENTS)})")
        elif m.group("d") > CAP:
            errs.append(f"{r['ID']}: review date {m.group('d')} is more than 12 months after the version date (cap {CAP})")
        if not re.match(r"(active|open|lifted)\b", r["Status"]):
            errs.append(f"{r['ID']}: status must start with active, open or lifted")
        for k in ("Constraint", "Source", "Impact", "Owner", "Verification", "Cost of compliance", "Linked decisions and requirements"):
            if not r[k]:
                errs.append(f"{r['ID']}: {k} is empty")
    if len(ids) != len(set(ids)):
        errs.append("duplicate DC ids")
    cl = rt.load(ROOT / "tools/workshop-kit/checklists/04_requirements/05_design-constraints.json")
    want = [c["id"] for L in cl["subtabs"][0]["levels"] for g in L["groups"] if g["group"] in (4, 5) for c in g["checkpoints"]]
    _, src = table(t, "## 4. Source checklist")
    _, src2 = table(t, "## 4b. Source checklist")
    seen = {c[0]: c[-1] for c in src + src2}
    for w in want:
        if w not in seen:
            errs.append(f"source checklist: category {w} not visited")
        elif not (re.search(r"DC-\d{3}", seen[w]) or seen[w].startswith("none — ")):
            errs.append(f"source checklist {w}: needs DC ids or 'none — reason'")
    for ref in set(re.findall(r"DC-\d{3}", " ".join(seen.values()))):
        if ref not in ids:
            errs.append(f"source checklist names {ref}, which is not in the registry")
    if not (ROOT / "docs/planning/assumptions.json").exists():
        errs.append("docs/planning/assumptions.json is missing")
    for e in errs:
        print("ERROR", e)
    print(f"design constraints: {len(ids)} constraints · {len(want)} external and internal categories visited · {len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
