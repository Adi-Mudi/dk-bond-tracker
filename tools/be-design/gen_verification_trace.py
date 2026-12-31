#!/usr/bin/env python3
"""Write design/backend/output-gate/verification-trace.json (checklist S11 2.2, 2.9, 2.10).

Forward: every requirement of coverage/coverage.csv with the design items that serve it
(operations, services, gateways) and how it will be verified (test stages of api-detail S4-L5-7.10).
Reverse: every contract operation with the requirements and features that use it; an operation
no requirement uses is listed with its reason (intentional) or fails the check.

Usage: python3 -B tools/be-design/gen_verification_trace.py [--check]
"""
import csv
import io
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

ROOT = pathlib.Path(__file__).resolve().parents[2]
COVERAGE = ROOT / "design/backend/inputs/coverage.json"
OPENAPI = ROOT / "contracts/openapi.yaml"
OUT = ROOT / "design/backend/output-gate/verification-trace.json"

# Operations with no requirement behind them, and why they exist anyway.
INTENTIONAL = {
    "getHealth": "operations door: the app's start-up readiness poll (runtime-outline 1.5, HO-S8-01) — no PRD requirement, kept on purpose",
}

STAGES = "api-detail S4-L5-7.10 test stages"


def verification(row):
    status = row["status"]
    ops = row["operations"].split()
    services = row["services"].split()
    if status == "no-backend":
        return "front-end widget / screen test (frontend lane); nothing stored, no back-end test"
    if status == "superseded":
        return "not built: replaced by a newer rule (RTM status superseded); verified through the replacing rule"
    if status == "deferred":
        return "not verified in version 1: the contract does not serve it"
    parts = [f"contract test of {' '.join(ops)} (Schemathesis on merge to feat)"]
    if services:
        parts.append(f"unit + SQLite integration tests of {' '.join(services)}")
    parts.append("device functional run before release")
    return "; ".join(parts) + f" ({STAGES})"


def operations():
    return re.findall(r"^\s+operationId:\s*(\S+)", rt.text(OPENAPI), re.M)


def build():
    rows = list(rt.rows(COVERAGE))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["direction", "id", "status", "design_items", "verified_by"])
    used = {}
    for r in rows:
        for op in r["operations"].split():
            used.setdefault(op, []).append(r["id"])
        if r["kind"] != "requirement":
            continue
        items = " ".join(x for x in (r["operations"], r["services"], r["gateways"]) if x)
        w.writerow(["forward", r["id"], r["status"], items or "—", verification(r)])
    orphans = []
    for op in operations():
        users = used.get(op, [])
        if users:
            reqs = [u for u in users if not u.startswith("FEAT-")]
            feats = [u for u in users if u.startswith("FEAT-")]
            w.writerow(["reverse", op, "traced", f"{len(reqs)} requirement(s), {len(feats)} feature(s)", " ".join(users[:12]) + (" …" if len(users) > 12 else "")])
        elif op in INTENTIONAL:
            w.writerow(["reverse", op, "intentional", "no requirement", INTENTIONAL[op]])
        else:
            orphans.append(op)
            w.writerow(["reverse", op, "ORPHAN", "no requirement", "remove or justify"])
    return buf.getvalue(), orphans


def main():
    text, orphans = build()
    if "--check" in sys.argv:
        fresh = OUT.exists() and rt.text(OUT) == text
        print(f"verification trace: {'fresh' if fresh else 'STALE'} | orphan operations: {len(orphans)}")
        return 0 if fresh and not orphans else 1
    rt.save(OUT, text)
    n = text.count("\nforward,")
    print(f"verification trace written: {n} requirements forward, orphan operations: {len(orphans)} {orphans}")
    return 1 if orphans else 0


if __name__ == "__main__":
    sys.exit(main())
