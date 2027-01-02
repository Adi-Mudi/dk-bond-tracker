"""Data-access note per service (backend checklist S5-L5-9.1): for every service in
design/backend/service-layer-plan.json, its transaction rule per operation (from the contract method), isolation,
locks, pool numbers, cache list and the repository queries it uses (design/backend/data-access/query-index-map.json).
Writes design/backend/data-access/service-notes.json.
    python3 -B tools/be-design/gen_data_access_notes.py          # write
    python3 -B tools/be-design/gen_data_access_notes.py --check  # fresh | stale
"""
import json, os, re, sys
import yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt  # noqa: E402

W = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = lambda *a: os.path.join(W, *a)
OUT = P("design/backend/data-access/service-notes.json")
VER = "1.8.2+answers-that-never-come-are-out"

plan = json.load(open(P("design/backend/service-layer-plan.json"), encoding="utf-8"))
qim = json.load(open(P("design/backend/data-access/query-index-map.json"), encoding="utf-8"))
spec = yaml.safe_load(open(P("contracts/openapi.yaml"), encoding="utf-8"))
ops = {}
for path, item in spec["paths"].items():
    for m, o in item.items():
        if isinstance(o, dict) and "operationId" in o:
            ops[re.sub(r"(?<!^)(?=[A-Z])", "_", o["operationId"]).lower()] = (o["operationId"], m.upper(), path, sorted(o["responses"]))

COMMON = {
 "isolation": "SERIALIZABLE (SQLite: one writer at a time by the database write lock; a read transaction sees one WAL snapshot) — S5-L1-1.2",
 "locks": "no row locks; the database write lock is taken at BEGIN IMMEDIATE, waiting at most busy_timeout = min(deadline, 5 s) — S5-L1-1.5, S5-L3-6.2",
 "pool": "shared engine pool: 1 writer + 3 read connections (query_only), acquire timeout min(deadline, 2 s) — S5-L3-6.1, 6.2, 6.7",
 "cache": "none (S5-L1-1.7); write operations pass through the 24 h Idempotency-Key replay store in the database (saved_answer, CR-047) (Stage 1 3.14)",
 "lost_update": "UPDATE … WHERE <primary key> = :key AND row_version = :expected; a stale If-Match → 412 (S5-L1-1.4, S5-L2-4.1)",
}

def tx_rule(fn):
    if fn not in ops:
        return {"operation": None, "transaction": "job or internal function: each batch is its own `uow.write` (BEGIN IMMEDIATE … COMMIT), commit per batch of ≤ 500 rows (S5-L3-5.8)"}
    op, m, path, codes = ops[fn]
    if m == "GET":
        t = "read: single query in autocommit on a read connection, or `uow.read` (one snapshot) when it runs two or more queries (S5-L2-3.6)"
    else:
        t = "write: one `uow.write` (BEGIN IMMEDIATE … COMMIT; ROLLBACK on any error); outside calls before BEGIN or after COMMIT (S5-L2-3.1)"
    return {"operation": op, "method": m, "path": path, "transaction": t,
            "conflict_statuses": [c for c in codes if c in ("409", "412")]}

services = []
for s in plan["services"]:
    fns = s["functions"]
    camel = {ops[f][0] for f in fns if f in ops}
    names = camel | set(fns) | {s["service"]}
    queries = [q["id"] for q in qim["queries"] if any(re.search(r"\b" + re.escape(o) + r"\b", q["used_by"]) for o in names)]
    services.append({"service": s["service"], "file": s["file"], "owns_tables": s["owns_tables"],
                     "reads_by_projection": s["reads_by_projection"],
                     "operations": [dict(function=f, **tx_rule(f)) for f in fns],
                     "queries": queries or ["none mapped yet — add rows to query-index-map.json with the first repository code"],
                     **COMMON})
doc = {"id": "backend-data-access-service-notes", "kind": "data_access_notes", "title": "Data access: the tables, the reads and the queries of each service", "checkpoint": "S5-L5-9.1", "version": VER,
       "generated_by": "tools/be-design/gen_data_access_notes.py",
       "sources": ["design/backend/service-layer-plan.json", "design/backend/data-access/query-index-map.json", "contracts/openapi.yaml v" + re.match(r'\d+\.\d+\.\d+', str(spec['info']['version'])).group()],
       "services": services}
doc = rt.headed(OUT, doc)
text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
if "--check" in sys.argv:
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    print("fresh" if old == text else "stale")
    sys.exit(0 if old == text else 1)
open(OUT, "w", encoding="utf-8").write(text)
print(len(services), "services")
