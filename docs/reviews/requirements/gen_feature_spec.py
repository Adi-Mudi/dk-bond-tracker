#!/usr/bin/env python3
"""Feature spec scaffold (requirements checklist 08, template docs/specs/README.md).

Writes a new docs/specs/FEAT-NNN.json with the metadata header and §11 filled from the locked sources; the author
writes the user story and §1, gets the outline approved (§13), then writes pass 2. The same derivation is used by
check_feature_specs.py to catch drift between a spec and its sources.

    python3 -B docs/reviews/requirements/gen_feature_spec.py FEAT-NNN   # write a new scaffold (never overwrites)
    python3 -B docs/reviews/requirements/gen_feature_spec.py --check    # every feature in the registry derives cleanly
"""
import datetime
import hashlib, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
VERSION = "1.0.2+retired-features-derive"
TEMPLATE = "1.0.0"

HEADER = ["Feature", "Spec version", "Status", "Template", "User story", "Page and design", "Contract", "Tables",
          "Glossary terms", "NFR", "Security", "Interface", "Constraints", "Priority · Size · Risk class · Release slice",
          "Feature flag", "Owner", "Drafted by", "Outline approval", "Reviewer", "Content hash"]
DERIVED = ["Page and design", "Contract", "Tables", "Priority · Size · Risk class · Release slice", "Feature flag"]
RULED = ["NFR", "Security", "Interface", "Constraints"]
SECTIONS = ["1. Goal and non-goals", "2. Acceptance criteria", "3. Edge cases", "4. Business rules and dependencies",
            "5. Paths", "6. Flow edges", "7. Roles and data", "8. Test cases",
            "9. Open questions, assumptions and decisions", "10. Review record", "11. Four-layer outline",
            "12. Impact and launch", "13. Approval and version history"]
PASS2 = {2, 3, 4, 5, 6, 7, 8, 9, 10, 12}
PASS2_TEXT = "*Pass 2 — written in the feature loop after the outline approval in §13.*"
TODO = "✎"
STATUSES = ["Draft-outline", "Draft", "In review", "Approved", "Verified", "Deprecated", "Superseded", "Retired"]
MONEY_PAGES = {"Dashboard", "Portfolio", "Watchlist", "Goals"}
SCREENLESS = {"Engine (no screen)", "App frame (contract)"}
MIGRATES = {"FEAT-157", "FEAT-237", "FEAT-240", "FEAT-242"}


def rows(path):
    return list(rt.rows(P(path)))


def load():
    import yaml
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_handoff_files
    src = {"inv": {r["Feature ID"]: r for r in rows("docs/planning/feature-inventory.json")},
           "map": {r["Feature ID"]: r for r in rows("docs/planning/feature-component-map.json")},
           "cov": gen_handoff_files.coverage(),  # the same operations as the feature list, never the guess of the coverage
           "comp": {r["Component ID"]: r for r in rows("docs/planning/component-inventory.json")},
           "ent": {r["entity"]: r["glossary_term"] for r in rows("design/db/coverage/entities.json")},
           "pii": {(r["table"], r["column"]) for r in rows("design/db/governance/classification.json") if r["personal_data"].startswith("yes")},
           "terms": {r["Term"] for r in rows("docs/planning/glossary.json")}}
    ops = {}
    spec = yaml.safe_load(open(P("contracts/openapi.yaml"), encoding="utf-8"))
    for path, methods in spec["paths"].items():
        for m, op in methods.items():
            if isinstance(op, dict) and op.get("operationId"):
                ops[op["operationId"]] = (m.upper(), path, sorted(k for k in op.get("responses", {}) if k != "default"),
                                          op.get("x-feature-ids", []), request_shape(spec, methods.get("parameters", []) + op.get("parameters", []), op.get("requestBody")))
    src["ops"] = ops
    src["cov"].update(engine_coverage(src["inv"], src["cov"]))
    src["schema"] = set(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)", rt.text(P("design/db/schema.sql"))))
    return src


def NO_OP(c):  # noqa: N802 — the text of the header field and the §11 line when a feature calls no operation
    if c and c.get("engine_job"):
        return "none — an engine job; no operation of the contract calls it"
    return "none — the feature calls no operation (presentation only)"


def engine_coverage(inv, cov):
    """Engine features have no row in the back-end coverage list: their tables come from the database CRUD rows
    named in the traceability generator (ENGINE_JOB) and their service from the job's consumer in the async catalog."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_traceability as T
    jobs = {j["job"]: j for j in rt.load(P("design/backend/async-jobs/async-catalog.json")).get("jobs", [])}
    out = {}
    for fid, (job, crud) in T.ENGINE_JOB.items():
        if fid in cov or fid not in inv or not crud or not crud.startswith("SYS-"):
            continue
        tabs = T.crud_tables(crud) or ""
        consumer = jobs.get(job, {}).get("consumer", "")
        out[fid] = {"needs_tables": " ".join(t.replace(" ", "") for t in tabs.split(", ")) if tabs else "", "operations": "",
                    "services": consumer.split(" ")[0] if consumer else "", "gateways": "", "engine_job": job, "crud": crud}
    return out


def comps_of(m):
    """The names only: a remark in brackets behind a name, as at FEAT-241, is no name."""
    return [x.strip() for x in re.sub(r"\([^()]*\)", "", m.get("Components Used", "")).split(",") if x.strip() and x.strip() not in ("—", "local state only")]


def request_shape(spec, params, body):
    """Parameter names with their place and the body fields (* = required), read from the contract."""
    out = []
    for prm in params:
        if "$ref" in prm:
            prm = spec["components"]["parameters"][prm["$ref"].split("/")[-1]]
        out.append(f"{prm['name']} ({prm['in']}{', required' if prm.get('required') else ''})")
    if body:
        sch = body.get("content", {}).get("application/json", {}).get("schema", {})
        if "$ref" in sch:
            out.append(f"body {sch['$ref'].split('/')[-1]}")
        else:
            req = set(sch.get("required", []))
            out.append("body {" + ", ".join(f + ("*" if f in req else "") for f in sch.get("properties", {})) + "}")
    return "; ".join(out) or "no parameters, no body"


def tables(cov):
    return [t.split(":") for t in cov["needs_tables"].split()] if cov and cov["needs_tables"] else []


def writes(cov):
    return any(set(c) & set("CUD") for _, c in tables(cov))


def gw(cov):
    return (cov or {}).get("gateways", "")


# Rules for the ruled header fields: (ID, test on the feature) — the author checks each derived ID in pass 1.
SEC_RULES = [
    ("SEC-01", lambda f, c: True),
    ("SEC-03", lambda f, c: f["Page"] in MONEY_PAGES),
    ("SEC-04", lambda f, c: re.search(r"export|share|backup", f["Feature Name"] + f["One-sentence description"], re.I)),
    ("SEC-05", lambda f, c: "Source" in gw(c)),
    ("SEC-09", lambda f, c: bool(c and c["operations"])),
    ("SEC-11", lambda f, c: "Google" in gw(c)),
    ("SEC-12", lambda f, c: f["Page"] in MONEY_PAGES),
    ("SEC-14", lambda f, c: bool(gw(c))),
    ("SEC-15", lambda f, c: bool(c and c["operations"])),
    ("SEC-16", lambda f, c: any(t in ("bond_instrument", "bond_position", "goal") and set(x) & set("UD") for t, x in tables(c)) or "delete" in (c or {}).get("operations", "").lower()),
    ("SEC-18", lambda f, c: writes(c)),
    ("SEC-20", lambda f, c: bool(gw(c))),
]
NFR_RULES = [
    ("NFR-CAP-002", lambda f, c: writes(c)),
    ("NFR-OBS-003", lambda f, c: bool(c and c["operations"])),
    ("NFR-PERF-002", lambda f, c: f["Page"] not in SCREENLESS),
    ("NFR-PERF-003", lambda f, c: bool(gw(c))),
    ("NFR-REL-001", lambda f, c: writes(c)),
    ("NFR-UX-001", lambda f, c: f["Page"] not in SCREENLESS),
    ("NFR-UX-002", lambda f, c: f["Page"] not in SCREENLESS),
    ("NFR-UX-003", lambda f, c: f["Page"] not in SCREENLESS),
]
IR_RULES = [
    ("IR-001", lambda f, c: f["Page"] not in SCREENLESS),
    ("IR-002", lambda f, c: bool(c and c["operations"])),
    ("IR-003", lambda f, c: "Source" in gw(c)),
    ("IR-004", lambda f, c: "Google" in gw(c)),
    ("IR-007", lambda f, c: "GitHub" in gw(c)),
]
DC_RULES = [
    ("DC-001", lambda f, c: True),
    ("DC-005", lambda f, c: writes(c)),
    ("DC-008", lambda f, c: "Google" in gw(c)),
    ("DC-009", lambda f, c: "GitHub" in gw(c)),
    ("DC-010", lambda f, c: "Source" in gw(c)),
    ("DC-011", lambda f, c: True),
    ("DC-013", lambda f, c: any("D" in x for _, x in tables(c))),
    ("DC-014", lambda f, c: f["Page"] not in SCREENLESS),
    ("DC-019", lambda f, c: "ISIN" in f["Feature Name"] + f["One-sentence description"]),
    ("DC-023", lambda f, c: True),
]


def ruled(fid, src):
    f, c = src["inv"][fid], src["cov"].get(fid)
    return {name: [i for i, test in rules if test(f, c)] for name, rules in
            (("NFR", NFR_RULES), ("Security", SEC_RULES), ("Interface", IR_RULES), ("Constraints", DC_RULES))}


def derived(fid, src):
    f, m, c = src["inv"][fid], src["map"].get(fid, {}), src["cov"].get(fid)
    comps = comps_of(m)
    board = f["Source"].split(" · ")[0].replace("locked board ", "")
    page = f"{f['Page']} · `{board}`" + (" · " + ", ".join(f"{x} {src['comp'][x]['Component']}" for x in comps) if comps else "")
    ops = c["operations"].split() if c and c["operations"] else []
    contract = ", ".join(f"`{o}` {src['ops'][o][0]} {src['ops'][o][1]}" for o in ops) + " — `contracts/openapi.yaml`" if ops else NO_OP(c)
    tb = ", ".join(f"`{t}` {x}" for t, x in tables(c)) + " — `design/db/schema.sql`" if tables(c) else "none — the feature reads and writes no table"
    plan = " · ".join(f[k] for k in ("Priority", "Size", "Risk class", "Release slice"))
    return {"Page and design": page, "Contract": contract, "Tables": tb, "Priority · Size · Risk class · Release slice": plan,
            "Feature flag": f["Feature flag"]}


def outline(fid, src):
    """The §11 lines, derived from the sources."""
    f, m, c = src["inv"][fid], src["map"].get(fid, {}), src["cov"].get(fid)
    comps = comps_of(m)
    ops = c["operations"].split() if c and c["operations"] else []
    tbs = tables(c)
    r = ruled(fid, src)
    L = []
    if f["Page"] in SCREENLESS:
        L.append(f"- **Front end:** none — {f['Page']}; the feature has no screen of its own.")
    else:
        states = "; ".join(f"{x}: {src['comp'][x]['States']}" for x in comps) or "the page states of the locked board"
        names = ", ".join(x + " " + src["comp"][x]["Component"] for x in comps) or "none"
        board = f["Source"].split(" · ")[0].replace("locked board ", "")
        L.append(f"- **Front end:** page {f['Page']}, locked board `{board}`; components {names}; states — {states}.")
    if ops:
        L.append("- **Contract:** " + "; ".join(f"`{o}` {src['ops'][o][0]} {src['ops'][o][1]}, request: {src['ops'][o][4]} → {', '.join(src['ops'][o][2])}" for o in ops) + " (* = required) — linked, never copied: `contracts/openapi.yaml`.")
    else:
        L.append(f"- **Contract:** {NO_OP(c)}.")
    if tbs:
        L.append("- **Database:** " + ", ".join(f"`{t}` {x}" for t, x in tbs) + "; all existing tables of the locked schema (`design/db/schema.sql`); migration: " + ("yes, §12." if fid in MIGRATES else "no."))
    else:
        L.append("- **Database:** none — the feature reads and writes no table.")
    if c and c.get("engine_job"):
        L.append(f"- **Back end:** engine job `{c['engine_job']}` (`design/backend/async-jobs/async-catalog.json`) → service `{c['services']}` → repositories; no controller and no HTTP route; each write is one transaction (NFR-CAP-002); database CRUD rows {c['crud']}.")
    elif c and c["services"]:
        L.append(f"- **Back end:** controller → service `{c['services']}` → repository" + ("; each write is one transaction (NFR-CAP-002)" if writes(c) else "; reads only") + "; authorization: the nonce guard (SEC-15) before routing, then the service rules." + (f" Outside call: {c['gateways']}." if c["gateways"] else ""))
    else:
        L.append("- **Back end:** none — the feature has no engine work of its own.")
    pii = sorted(f"`{t}.{col}`" for t, _ in tbs for (tt, col) in src["pii"] if tt == t)
    L.append(f"- **Privacy:** {', '.join(pii)} (retention per `design/db/governance/retention-and-erasure.json`)." if pii else "- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.json`).")
    L.append(f"- **Security:** {', '.join(r['Security'])}.")
    L.append(f"- **Non-functional:** {', '.join(r['NFR']) or 'none'}; no stricter per-feature target.")
    L.append(f"- **Constraints:** {', '.join(r['Constraints'])}.")
    ents = [src["ent"].get(t, t) for t, _ in tbs]
    L.append(f"- **Domain entities:** {', '.join(ents)}." if ents else "- **Domain entities:** none.")
    obs = ["`request_summary` per operation"] if ops else []
    if c and c.get("engine_job"):
        obs.append("the job and start-up events of the engine log (`design/backend/errors-logs/errors-detail.json` event catalog)")
    if c and c["gateways"]:
        obs.append("the outbound-call events of the gateway (`design/backend/errors-logs/errors-detail.json` event catalog)")
    L.append(f"- **Observability:** {'; '.join(obs)}; no metrics leave the phone (ADR-OBS-0001)." if obs else "- **Observability:** none — no engine work; no metrics leave the phone (ADR-OBS-0001).")
    L.append(f"- **Feature flag:** {f['Feature flag']}" + ("." if f["Feature flag"] == "no" else " (name and default in the feature inventory)."))
    return L


def dependencies(fid, src):
    """The §4 dependency lines: operation → features, table → other operations, and the feature grid (map links, two levels)."""
    c = src["cov"].get(fid)
    ops = c["operations"].split() if c and c["operations"] else []
    tbs = tables(c)
    by_op, op_tables = {}, {}
    for r in src["cov"].values():
        for o in r["operations"].split():
            if src["inv"].get(r["id"], {}).get("Status") != "Retired":
                by_op.setdefault(o, set()).add(r["id"])
            for t, _ in tables(r):
                op_tables.setdefault(t, set()).add(o)
    L = ["| Operation | Features that use it |", "|---|---|"]
    L += [f"| `{o}` | {', '.join(sorted(by_op.get(o, ())))} |" for o in ops] or ["| none | — |"]
    L += ["", "| Table (this feature's CRUD) | Other operations that read or write it |", "|---|---|"]
    L += [f"| `{t}` {x} | {', '.join(f'`{o}`' for o in sorted(op_tables.get(t, set()) - set(ops))) or 'none'} |" for t, x in tbs] or ["| none | — |"]
    links = {}
    for f_, m in src["map"].items():
        dep = [d.strip() for d in m.get("Depends On", "").split(",") if d.strip().startswith("FEAT-")]
        links[f_] = set(dep)
    chain, frontier = {fid}, {fid}
    for _ in range(2):
        nxt = {f_ for f_, deps in links.items() if deps & frontier} | {d for f_ in frontier for d in links.get(f_, set())}
        frontier = nxt - chain
        chain |= nxt
    order = sorted(chain)
    L += ["", "| depends on → | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
    for r_ in order:
        marks = ["●" if c_ in links.get(r_, set()) else ("—" if c_ == r_ else "") for c_ in order]
        L.append(f"| {r_} |" + "".join(f" {mark} |" if mark else " |" for mark in marks))   # an empty cell has one blank, as record_text writes it
    return L


def body_hash(text):
    body = text.split("\n## 1. ", 1)
    return hashlib.sha256(("## 1. " + body[1]).encode("utf-8")).hexdigest() if len(body) == 2 else ""


def render(fid, src, authored=None):
    a = authored or {}
    f = src["inv"][fid]
    d, r = derived(fid, src), ruled(fid, src)
    retired = f["Status"] == "Retired"
    head = {"Feature": f"{fid} {f['Feature Name']}", "Spec version": "0.1.0", "Status": "Retired" if retired else "Draft-outline", "Template": TEMPLATE,
            "User story": a.get("story", TODO), **d, "Glossary terms": a.get("terms", "" if retired else TODO),
            "NFR": ", ".join(r["NFR"]) or "none", "Security": ", ".join(r["Security"]), "Interface": ", ".join(r["Interface"]) or "none",
            "Constraints": ", ".join(r["Constraints"]), "Owner": f["Owner"], "Drafted by": a.get("drafted", "AI (Claude) scaffold; the author checks every section"),
            "Outline approval": "pending", "Reviewer": a.get("reviewer", "pending"), "Content hash": ""}
    B = []
    for i, s in enumerate(SECTIONS, 1):
        B.append(f"## {s}\n")
        if i == 1:
            B.append(a.get("s1", f"- **Problem:** {TODO}\n- **Goal:** {TODO}\n- **Non-goals:** {TODO}") + "\n")
        elif i == 11:
            B.append("\n".join(outline(fid, src)) + "\n")
        elif i == 13:
            B.append(a.get("s13", "- **Outline approval:** pending.\n- **Version history:** 0.1.0 · scaffold from the locked sources.") + "\n")
        else:
            B.append(a.get(f"s{i}", PASS2_TEXT) + "\n")
    body = "\n".join(B)
    if retired:   # nobody writes the open places of a retired feature
        body = body.replace(TODO, "— (retired)")
        head = {k: v.replace(TODO, "— (retired)") for k, v in head.items()}
    head["Content hash"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    lines = [f"# {fid} {f['Feature Name']}", "", "| | |", "|---|---|"] + [f"| {k} | {head[k]} |" for k in HEADER]
    return "\n".join(lines) + "\n\n" + body


def check_all(src):
    errs = []
    for fid, f in src["inv"].items():
        c = src["cov"].get(fid)
        if fid not in src["map"] and f["Page"] not in SCREENLESS:
            errs.append(f"{fid}: no row in the feature-component map")
        for x in comps_of(src["map"].get(fid, {})):
            if x not in src["comp"]:
                errs.append(f"{fid}: component {x} not in the component inventory")
        for o in (c["operations"].split() if c and c["operations"] else []):
            if o not in src["ops"]:
                errs.append(f"{fid}: operation {o} not in the contract")
        for t, _ in tables(c):
            if t not in src["schema"]:
                errs.append(f"{fid}: table {t} not in the locked schema")
            if t not in src["ent"]:
                errs.append(f"{fid}: table {t} has no domain entity")
        try:
            import check_feature_specs as lint_mod
            errs += [f"scaffold {e}" for e in lint_mod.lint_text(fid, render(fid, src), src)]
        except Exception as e:  # noqa: BLE001
            errs.append(f"{fid}: scaffold cannot be derived ({e})")
    return errs


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    src = load()
    if "--check" in sys.argv:
        errs = check_all(src)
        for e in errs:
            print("ERROR", e)
        print(f"feature-spec scaffold: {len(src['inv'])} features derive · {len(errs)} error(s)")
        sys.exit(1 if errs else 0)
    fid = sys.argv[1] if len(sys.argv) > 1 else ""
    if fid not in src["inv"]:
        sys.exit(f"unknown feature code {fid!r}: take it from docs/planning/feature-inventory.json")
    out = P(f"docs/specs/{fid}.json")
    if out.exists():
        sys.exit(f"{out} exists; a spec is never overwritten — edit it and raise its version")
    day = datetime.datetime.now(datetime.UTC).date().isoformat()
    out.write_text(rt.dump(rt.new(f"docs/specs/{fid}.md", render(fid, src), "new-feature-spec", day)), encoding="utf-8")
    print(f"written {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
