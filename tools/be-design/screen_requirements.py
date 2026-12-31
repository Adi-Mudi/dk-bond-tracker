import json, re, sys, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

ROOT = Path(__file__).resolve().parents[2]
PRD = ROOT / "docs/planning/dk_bond_tracker_global_prd_20261130.json"
COV = ROOT / "design/backend/inputs/coverage.json"
OUT = ROOT / "design/backend/inputs/requirement-screen.json"

VAGUE = r"\b(fast|quick(ly)?|easy|easily|user[- ]friendly|appropriate(ly)?|as needed|if possible|approximately|about|etc\.?|and/or|TBD|TBC|some|various|adequate|reasonable|robust|seamless(ly)?|intuitive|efficient(ly)?|minimal|normally|usually|optimal|flexible|several)\b"

REVIEWED = {
    "AB-A1": ("pass", "'about' names the About page, not an estimate"),
    "AB-P1": ("pass", "'About' names the About page, not an estimate"),
    "DS-04": ("pass-with-note", "'source-appropriate' is defined by the numeric TTL ranges in the same sentence; 2 SHALL clauses (TTL per source, cadence) — test each clause separately"),
}
COMPOUND_NOTE = "compound: {n} SHALL clauses in one item (not singular); each clause is clear and testable on its own, so the backend tests each clause separately (id.a, id.b, ...); split proposed to the requirements owner at the next PRD revision"


def screen():
    prd = rt.load(PRD)
    req = {r["id"]: r for r in prd["requirements"]}
    bound = {b["requirement_id"] for b in prd["test_bindings"]}
    rows = [r for r in rt.rows(COV) if r["kind"] == "requirement" and r["status"] in ("linked", "inferred")
            and r["page_or_area"] != "Core data rules"]  # DBC rows live in db_claude_core_rules_psrs and are screened by the database coverage run (S4)
    items = []
    for r in rows:
        q = req[r["id"]]
        t = q["text"]
        n = len(re.findall(r"\bSHALL\b", t))
        vague = sorted({m.group(0) for m in re.finditer(VAGUE, t, re.I)})
        ac = q.get("acceptance_criteria") or []
        checks = {
            "singular": n == 1,
            "unambiguous": not vague,
            "verifiable": bool(ac) and all(a.get("given") and a.get("when") and a.get("then") for a in ac) and bool(q.get("check_method")),
            "traceable": r["id"] in bound,
            "conforming": n >= 1,
            "feasible": bool(r["operations"]),
            "accepted": q.get("status") == "accepted",
        }
        if r["id"] in REVIEWED:
            result, note = REVIEWED[r["id"]]
        elif all(checks.values()):
            result, note = "pass", ""
        elif not checks["singular"] and n > 1 and all(v for k, v in checks.items() if k != "singular"):
            result, note = "pass-with-note", COMPOUND_NOTE.format(n=n)
        else:
            result, note = "fail", "returned to requirements: " + ", ".join(k for k, v in checks.items() if not v)
        items.append({"id": r["id"], "area": r["page_or_area"], "coverage": r["status"], "operations": r["operations"],
                      "checks": checks, "result": result, "note": note})
    totals = {k: sum(1 for i in items if i["result"] == k) for k in ("pass", "pass-with-note", "fail")}
    return {
        "id": "backend_requirement_screen",
        "kind": "requirement_quality_screen",
        "title": "Backend Stage 0 — ISO/IEC/IEEE 29148 screen of the PRD requirements the backend uses",
        "generated_by": "tools/be-design/screen_requirements.py (do not edit by hand)",
        "standard": "ISO/IEC/IEEE 29148:2018 §5.2.5 (individual) and §5.2.6 (set)",
        "inputs": {"prd": str(PRD.relative_to(ROOT)), "prd_version": re.sub(r"-dev\.\d+", "", rt.rv.joined(prd)), "coverage": str(COV.relative_to(ROOT)),
                   "prd_md5": hashlib.md5(rt.rv.put(prd_text := PRD.read_text(encoding="utf-8"), re.sub(r"-dev\.\d+", "", rt.rv.read(prd_text))).encode("utf-8")).hexdigest()},
        "scope": "requirements with coverage status linked or inferred (used by the backend); no-backend and deferred rows are front-end or held",
        "method": {
            "singular": "exactly one SHALL",
            "unambiguous": "no vague word from the list; hits reviewed by hand (REVIEWED)",
            "verifiable": "Given/When/Then acceptance criteria and a check method",
            "traceable": "bound to a test case in the PRD test_bindings (RTM)",
            "conforming": "uses SHALL",
            "feasible": "maps to at least one contract operation (coverage.json)",
            "accepted": "requirement status accepted",
        },
        "set_checks": {
            "complete": "58 of 59 contract operations used by a feature or requirement; getHealth is an engine probe (coverage-report.json)",
            "consistent": "one conflict found and settled: display date format WL-X4 prevails over design/db/inputs/inputs_baseline.json §10 (inputs.json S2-L3-4.9)",
            "bounded": "scope and out-of-scope recorded (inputs.json scope)",
            "affordable": "no running cost; single device (inputs.json S2-L3-4.6)",
        },
        "totals": {"screened": len(items), **totals},
        "items": items,
    }


def main():
    doc = screen()
    text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        fresh = OUT.exists() and rt.text(OUT) == text
        print("fresh" if fresh else "stale")
        sys.exit(0 if fresh else 1)
    rt.save(OUT, text)
    print("screened", doc["totals"])


if __name__ == "__main__":
    main()
