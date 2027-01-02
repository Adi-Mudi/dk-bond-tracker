"""Generate the database reference documents from the DrawDB diagrams and the contract (standard library only).

    python3 -B tools/db-design/gen_docs.py            (from the worktree root; rewrites the outputs)
    python3 -B tools/db-design/gen_docs.py --check    (exit 1 if any output is out of date)

Outputs (never hand-edit; change the source, then rerun):
  design/db/erd/{conceptual,logical,physical}_erd.svg   one picture per level, drawn from the DrawDB JSON (positions,
                                                         tables, links, subject areas). DrawDB MCP has no SVG export.
  design/db/dictionary.json                               every table and column of the physical ERD (205 columns)
  design/db/coverage/field_register.json                 every contract field → column / derived / constant (S3-11.14/15)
  design/db/coverage/coverage_tracker.json               every input → tables → C/L/P status (S3-11.10)
  design/db/coverage/README.md                          coverage % (S3-11.13)
  design/db/physical/index-list.json                      every index of schema.sql with the query or rule it serves (S8-9.9)
"""
import csv, glob, html, io, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)
DATE = "2026-12-10"
OWNER = "Developer (data owner)"

def load(p):
    with rt.opened(P(p)) as f:
        return json.load(f)

# ---------------------------------------------------------------- SVG
W, HEAD, ROW = 250, 40, 24

# Crow's-foot (Information Engineering) end markers; the line meets the box at x = 14 of the marker.
_M = '<marker id="{id}" viewBox="0 0 16 12" refX="14" refY="6" markerWidth="16" markerHeight="12" orient="auto-start-reverse" markerUnits="userSpaceOnUse">{body}</marker>'
_CROW = '<path d="M2 6 L14 0 M2 6 L14 6 M2 6 L14 12" stroke="#334155" fill="none" stroke-width="1.3"/>'
_BAR = '<path d="M10 0 L10 12" stroke="#334155" stroke-width="1.3"/>'
_OPT = '<circle cx="3.5" cy="6" r="2.6" fill="#ffffff" stroke="#334155" stroke-width="1.2"/>'
MARKERS = "<defs>" + "".join(_M.format(id=i, body=b) for i, b in (("many", _CROW), ("one", _BAR), ("many-opt", _CROW + _OPT), ("one-opt", _BAR + _OPT))) + "</defs>"

def anchors(a, b):
    """Connect the facing sides of two boxes (left/right when they sit side by side, else top/bottom)."""
    (ax, ay, aw, ah), (bx, by, bw, bh) = a, b
    if bx >= ax + aw or ax >= bx + bw:
        y1, y2 = ay + ah / 2, by + bh / 2
        return ((ax + aw, y1), (bx, y2)) if bx >= ax + aw else ((ax, y1), (bx + bw, y2))
    x1, x2 = ax + aw / 2, bx + bw / 2
    return ((x1, ay + ah), (x2, by)) if by >= ay + ah else ((x1, ay), (x2, by + bh))

STUB, PAD = 18, 4

def hits(p, q, r, pad=PAD):
    """True when segment p-q touches box r (x, y, w, h) grown by pad (Liang-Barsky clip)."""
    x, y, w, h = r; x0, y0, x1, y1 = x - pad, y - pad, x + w + pad, y + h + pad
    t0, t1 = 0.0, 1.0; dx, dy = q[0] - p[0], q[1] - p[1]
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq < 0: return False
        else:
            t = qq / pp
            if pp < 0: t0 = max(t0, t)
            else: t1 = min(t1, t)
            if t0 > t1: return False
    return True

def _side(r, s):
    x, y, w, h = r
    return {"L": ((x, y + h / 2), (-1, 0)), "R": ((x + w, y + h / 2), (1, 0)),
            "T": ((x + w / 2, y), (0, -1)), "B": ((x + w / 2, y + h), (0, 1))}[s]

def route(a, b, boxes, labels=()):
    """Path from box a to box b that crosses no table (checklist S5-3.8 layout rule, conventions §6).
    Tries the straight facing-sides line first, then orthogonal paths: a short stub out of each side, then an
    L, a Z, or a detour along a free corridor beside the boxes. Shortest clear path wins (each bend costs 40)."""
    others = [r for r in boxes if r not in (a, b)] + list(labels)
    def clear(pts, own_ends=True):
        for k, (p, q) in enumerate(zip(pts, pts[1:])):
            near = others if (own_ends and k in (0, len(pts) - 2)) else others + [a, b]
            if any(hits(p, q, r) for r in near): return False
        return True
    straight = list(anchors(a, b))
    if clear(straight): return straight
    ys = sorted({v for r in boxes for v in (r[1] - 2 * STUB / 3, r[1] + r[3] + 2 * STUB / 3)})
    xs = sorted({v for r in boxes for v in (r[0] - 2 * STUB / 3, r[0] + r[2] + 2 * STUB / 3)})
    best = None
    for sa in "LRTB":
        for sb in "LRTB":
            (pa, na), (pb, nb) = _side(a, sa), _side(b, sb)
            u = (pa[0] + na[0] * STUB, pa[1] + na[1] * STUB); v = (pb[0] + nb[0] * STUB, pb[1] + nb[1] * STUB)
            mids = [[(v[0], u[1])], [(u[0], v[1])]] + [[(u[0], c), (v[0], c)] for c in ys] + [[(c, u[1]), (c, v[1])] for c in xs]
            for m in mids:
                pts = [pa, u] + m + [v, pb]
                pts = [pt for k, pt in enumerate(pts) if k == 0 or pt != pts[k - 1]]
                if not clear(pts): continue
                cost = sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(pts, pts[1:])) + 40 * (len(pts) - 2)
                if best is None or cost < best[0]: best = (cost, pts)
    return best[1] if best else straight

def routes(level):
    """{relationship id: points} for one level; also used by the layout test."""
    d = load(f"design/db/erd/{level}_erd.json")
    tables = {t["id"]: t for t in d["tables"]}
    box = lambda t: (t["x"], t["y"], W, HEAD + ROW * max(1, len(t["fields"])))
    boxes = [box(t) for t in d["tables"]]
    labels = [(ar["x"] + 4, ar["y"] + 4, 8 + 7 * len(ar["name"]), 20) for ar in d.get("areas", [])]   # area names stay readable
    return {r["id"]: route(box(tables[r["startTableId"]]), box(tables[r["endTableId"]]), boxes, labels) for r in d["relationships"]}, boxes

def svg(level):
    d = load(f"design/db/erd/{level}_erd.json")
    tables = {t["id"]: t for t in d["tables"]}
    def box(t):
        return t["x"], t["y"], W, HEAD + ROW * max(1, len(t["fields"]))
    xs = [a["x"] + a["width"] for a in d.get("areas", [])] + [t["x"] + W for t in d["tables"]]
    ys = [a["y"] + a["height"] for a in d.get("areas", [])] + [box(t)[1] + box(t)[3] for t in d["tables"]]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{max(xs) + 40}" height="{max(ys) + 60}" font-family="Inter, Arial, sans-serif" font-size="12">',
           f'<title>{html.escape(d.get("title", level))}</title>', MARKERS, '<rect width="100%" height="100%" fill="#ffffff"/>']
    for a in d.get("areas", []):
        out.append(f'<rect x="{a["x"]}" y="{a["y"]}" width="{a["width"]}" height="{a["height"]}" rx="8" fill="{a.get("color", "#eef2f6")}" fill-opacity="0.12" stroke="#94a3b8"/>'
                   f'<text x="{a["x"] + 10}" y="{a["y"] + 18}" font-weight="600" fill="#334155">{html.escape(a["name"])}</text>')
    paths, _ = routes(level)
    for r in d["relationships"]:   # drawn BEFORE the boxes and routed around them: no line crosses a table (S5-3.8, conventions §6)
        pts = paths[r["id"]]
        card = r.get("cardinality", "many_to_one")
        start = ("many" if card in ("many_to_one", "many_to_many") else "one") + ("-opt" if r.get("startParticipation") == "optional" else "")
        end = ("many" if card in ("one_to_many", "many_to_many") else "one") + ("-opt" if r.get("endParticipation") == "optional" else "")
        dash = ' stroke-dasharray="6 4"' if r.get("deleteConstraint") == "Cascade" else ""
        coords = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
        out.append(f'<polyline points="{coords}" fill="none" stroke="#64748b" stroke-width="1.4"{dash} '
                   f'marker-start="url(#{start})" marker-end="url(#{end})">'
                   f'<title>{html.escape(r["name"])} · {card} · on delete {r.get("deleteConstraint", "")}</title></polyline>')
    for t in d["tables"]:
        x, y, w, h = box(t)
        out.append(f'<g><title>{html.escape(t.get("comment") or t["name"])}</title>'
                   f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{t.get("color", "#175e7a")}" stroke-width="1.5"/>'
                   f'<rect x="{x}" y="{y}" width="{w}" height="{HEAD - 8}" rx="6" fill="{t.get("color", "#175e7a")}"/>'
                   f'<text x="{x + 10}" y="{y + 21}" fill="#ffffff" font-weight="700">{html.escape(t["name"])}</text>')
        for i, f in enumerate(t["fields"]):
            fy = y + HEAD + ROW * i + 4
            key = "PK " if f.get("primary") else ("UQ " if f.get("unique") else "")
            null = "" if f.get("notNull") or f.get("primary") else "?"
            out.append(f'<text x="{x + 10}" y="{fy}" fill="#0f172a"><tspan font-weight="{700 if key else 400}">{key}{html.escape(f["name"])}{null}</tspan>'
                       f'<tspan x="{x + w - 10}" text-anchor="end" fill="#64748b">{html.escape(str(f.get("type", "")))}</tspan></text>')
        out.append("</g>")
    out.append(f'<text x="20" y="{max(ys) + 40}" fill="#64748b">{html.escape(d.get("title", level))} · generated from {level}_erd.json by tools/db-design/gen_docs.py · '
               'PK primary key · UQ unique · ? optional column · lines: crow\'s foot = many, bar = one, circle = optional · dashed = cascade delete · area colours: see legend</text></svg>')
    return "\n".join(out) + "\n"

# ---------------------------------------------------------------- dictionary
SERVES = {   # index → the query (Q1–Q12, inputs §7 / P3) or the rule it serves (checklist S8-5.2, S8-9.9)
 "ix_alert_bond_instrument_id": "FK alert → bond_instrument (Restrict check on delete; rating alerts of one bond)",
 "ix_alert_holding_id": "FK alert → holding (payout reminders of one holding)",
 "ix_alert_raised_at": "Q6 alert feed (newest first after Clear all) · Q7 retention purge",
 "uq_alert_1": "B14: at most one reminder per holding + month + type",
 "uq_app_settings_install_key": "one settings row per install (install identity)",
 "ix_bond_instrument_issuer_company_id": "FK bond_instrument → issuer_company · B1: the active ISINs of one company (v_bond_position)",
 "uq_bond_instrument_isin": "Q9 ISIN lookup / duplicate check · one row per ISIN",
 "ix_bond_position_goal_id": "Q11 goal detail: linked positions · FK bond_position → goal",
 "uq_bond_position_1": "business key (instrument + broker + saved time) · FK bond_position → bond_instrument (leading column) · Q1 duplicate check",
 "uq_change_log_1": "history key · Q8 history of one position (leading bond_position_id) · FK change_log → bond_position",
 "uq_data_source_source_code": "one row per website code (seed, merge priority)",
 "uq_feedback_outbox_idempotency_key": "idempotent sendFeedback / retryFeedback (Idempotency-Key)",
 "uq_fetch_run_started_at": "Q10 last sync (latest fetch run) · one run per start instant",
 "uq_goal_1": "goal business key (name + date window)",
 "ix_instrument_change_data_source_id": "FK instrument_change → data_source",
 "uq_instrument_change_1": "history key · FK instrument_change → bond_instrument (leading) · Q8 fact history of one bond",
 "uq_instrument_rating_1": "one row per sentence of one website and moment it began · FK instrument_rating → bond_instrument (leading)",
 "ix_instrument_rating_data_source_id": "FK instrument_rating → data_source",
 "ix_issuer_company_normalised_name": "Q1 B1 mechanism 2: same company by normalised name",
 "uq_issuer_company_issuer_code": "Q1 B1 mechanism 1: same company by issuer code · one row per issuer",
 "uq_job_run_1": "B12: one midnight job per type per date",
 "ix_monthly_payment_open": "no query of the app: planned payouts are worked out and never stored (D-01), so it holds no row. It goes with the next database version that changes this table; proof: P3_indexes.json, part 8",
 "uq_monthly_payment_1": "B9: one payment per holding per month · Q5 payments of one holding · FK monthly_payment → holding (leading)",
 "ix_source_snapshot_bond_instrument_id": "FK source_snapshot → bond_instrument (fetch merge reads one bond's answers)",
 "ix_source_snapshot_data_source_id": "FK source_snapshot → data_source",
 "uq_update_check_install_key": "one update-check row per install (install identity)",
}

def index_parts(sql):
    """The key parts of a CREATE INDEX statement: columns, or expressions (PRAGMA index_info names only columns)."""
    text = sql[sql.index("(") + 1:]
    parts, part, depth = [], "", 0
    for letter in text:
        if letter in ",)" and depth == 0:
            parts.append(" ".join(part.split())); part = ""
            if letter == ")": return parts
            continue
        depth += {"(": 1, ")": -1}.get(letter, 0)
        part += letter
    raise SystemExit(f"index without an end: {sql}")

def index_rows():
    """Every index of schema.sql, read from SQLite itself: named indexes + the automatic primary-key index of each table."""
    import sqlite3
    c = sqlite3.connect(":memory:"); c.executescript(rt.text(P("design/db/schema.sql")))
    rows = []
    for name, tbl, sql in c.execute("SELECT name, tbl_name, sql FROM sqlite_master WHERE type = 'index' ORDER BY tbl_name, name"):
        info = next(r for r in c.execute(f"PRAGMA index_list({tbl})") if r[1] == name)
        cols = index_parts(sql) if sql else [r[2] for r in c.execute(f"PRAGMA index_info({name})")]
        where = re.search(r"WHERE (.*)$", sql or "", re.S)
        auto = name.startswith("sqlite_autoindex")
        rows.append({"name": f"pk_{tbl} (automatic)" if auto else name, "table": tbl, "columns": ", ".join(cols), "unique": "yes" if info[2] else "no",
                     "partial": where.group(1).strip() if where else "—",
                     "serves": "primary key: row by id; joins and FK checks from child tables" + (" · the key is also the FK to bond_position (subtype, B3)" if tbl in ("holding", "watchlist_entry") else "") + (" · one answer per fetch + bond + source; FK → fetch_run (leading)" if tbl == "source_snapshot" else "") if auto else SERVES[name]})
    c.close()
    return rows

def index_list():
    rows = index_rows()
    out = ["# Index list — DK Bond Tracker physical model (GENERATED by `tools/db-design/gen_docs.py` from `design/db/schema.sql`)", "",
           f"{len(rows)} indexes: {sum(1 for r in rows if not r['name'].startswith('pk_'))} named (`uq_*` unique keys, `ix_*` FK and query indexes) + "
           f"{sum(1 for r in rows if r['name'].startswith('pk_'))} automatic primary-key indexes. Read from SQLite itself (`sqlite_master`, `PRAGMA index_list / index_info`), so the list cannot miss one. "
           "Why each `ix_*` query index exists, with before/after timings: `P3_indexes.json`. Measured plans and sizes: `P8_measured_baseline.json`.", "",
           "| Name | Table | Columns | Query or rule it serves | Unique | Partial condition |", "|---|---|---|---|---|---|"]
    out += [f"| `{r['name']}` | {r['table']} | {r['columns']} | {r['serves']} | {r['unique']} | {r['partial']} |" for r in rows]
    return "\n".join(out) + "\n"

ORDER = ["data_source", "app_settings", "update_check", "issuer_company", "bond_instrument", "instrument_rating", "goal", "bond_position", "watchlist_entry",
         "holding", "monthly_payment", "alert", "fetch_run", "feedback_outbox", "source_snapshot", "job_run", "change_log", "instrument_change", "market_day", "market_trade", "saved_answer", "failed_job"]
NORMAL_FORM = {t: "BCNF + 4NF" for t in ORDER}   # L3 §3 (BCNF) and §7 (4NF); kept derivations are listed in the L3 denormalisation register
FK_REASON = {   # why each link's delete / update rule (checklist S7-12.6; L4 §4)
 "issuer_company": "Restrict: a company goes only after its last bond (DBC-32); ids never change",
 "data_source": "Restrict: data sources are never deleted (reference list); ids never change",
 "bond_instrument": "Restrict: a bond goes only when nobody holds or watches it, after its rows (DBC-32); ids never change",
 "goal": "Restrict: goals are archived, never deleted (GL-17); ids never change",
 "bond_position": "Restrict: Remove deletes the children first in one transaction (B6); ids never change",
 "holding": "Restrict: a holding is never deleted (B5); ids never change",
 "market_day": "Cascade: the trades of a day go with their day (FEAT-248); a day never changes",
 ("source_snapshot", "fetch_run"): "Cascade: a raw snapshot belongs to its fetch run and goes with it (DBC-14); ids never change",
}
EXTRA_FD = {"issuer_company": ["company_name → normalised_name (generated column; register D1 in L3 §8)"]}

def dictionary():
    global ENT
    ENT = {r["entity"]: r for r in rt.rows(P("design/db/coverage/entities.json"))}
    """Dictionary of the model: one row per column (checklist S7-12.10 row format), tables in dependency order (S7-2.14)."""
    sys.path.insert(0, P("design/db/coverage"))
    import definitions as DEFS
    d = load("design/db/erd/physical_erd.json"); lg = load("design/db/erd/logical_erd.json")
    ltab = {t["name"]: {f["name"]: f for f in t["fields"]} for t in lg["tables"]}
    names = {t["id"]: t["name"] for t in d["tables"]}
    fid = {f["id"]: f["name"] for t in d["tables"] for f in t["fields"]}
    fk = {}
    for r in d["relationships"]:
        fk[(names[r["startTableId"]], fid[r["startFieldId"]])] = (names[r["endTableId"]], fid[r["endFieldId"]], r.get("deleteConstraint", ""), r.get("updateConstraint", ""))
    cls = {}
    with rt.opened(P("design/db/governance/classification.json")) as f:
        for r in csv.DictReader(f):
            cls[(r["table"], r["column"])] = r["classification"] + (" · personal" if r["personal_data"].startswith("yes") else "")
    cell = lambda x: (str(x).replace("|", "\\|").replace("\n", " ") if x not in (None, "") else "—")
    def meaning(t, c):
        if (t, c) in DEFS.D: return DEFS.D[(t, c)]
        if c == "id": return f"The identifier of one {t} row (ULID)."
        if c == "created_at": return "When the row was first written (audit column)."
        if c == "updated_at": return "When the row was last changed (audit column)."
        if c == "row_version": return "Version number of the row, raised by 1 on every change; the engine updates only when it matches the value it read (ADR-0008)."
        if (t, c) in fk: return f"Link to the {fk[(t, c)][0]} row."
        return f"Property of {t}."
    out = [f"# Data dictionary — DK Bond Tracker, logical {lg['title'].split(' · ')[2]} / physical {d['title'].split(' · ')[2]}",
           "", "GENERATED by `tools/db-design/gen_docs.py` from `design/db/erd/logical_erd.json` (domain, rules) and `design/db/erd/physical_erd.json` (SQLite type). Do not hand-edit: change the diagram in DrawDB MCP, export, rerun.",
           f"Owner of every element: {OWNER}. Modeller: db-claude lane. Conventions: `design/db/conventions.json`. Business terms: `design/db/conceptual/glossary.json`.",
           "Tables are in dependency order (reference → foundation → master → transaction → link → history; parents before children). `—` = none.",
           "", f"{len(d['tables'])} tables · {sum(len(t['fields']) for t in d['tables'])} columns · every column has a meaning, a domain and a source element.", ""]
    for name in ORDER:
        t = next(x for x in d["tables"] if x["name"] == name)
        keys = [[f["name"] for f in t["fields"] if f.get("primary")]] + [[f["name"]] for f in t["fields"] if f.get("unique") and not f.get("primary")] + \
               [i["fields"] for i in t.get("indices", []) if i.get("unique")]
        lt = next(x for x in lg["tables"] if x["name"] == name)
        keys += [u["fields"] for u in (lt.get("uniqueConstraints") or []) if u["fields"] not in keys]
        cols = [f["name"] for f in t["fields"]]
        fds = [f"{{{', '.join(k)}}} → every other column" for k in keys if k] + EXTRA_FD.get(name, [])
        out += [f"## {name}", "", t.get("comment") or "", "",
                f"- **Normal form:** {NORMAL_FORM[name]} (`design/db/logical/L3_normalisation.json`).",
                f"- **Candidate keys:** " + " · ".join("{" + ", ".join(k) + "}" for k in keys if k),
                f"- **Functional dependencies** (from the keys and business rules in L3/L4; no other column determines another): " + "; ".join(fds),
                f"- **Retention:** {ENT[name]['retention']} · end of retention: {ENT[name]['end_of_retention_action']} · deletion: {ENT[name]['deletion_type']}",
                f"- **Lineage:** created by {ENT[name]['creators'] or '—'}; history level: {ENT[name]['history_level']} (`coverage/entities.json`, `crud-matrix.json`)",
                "- **Indexes:** " + " · ".join(f"`{r['name']}` ({r['columns']}{', unique' if r['unique'] == 'yes' else ''}{', where ' + r['partial'] if r['partial'] != '—' else ''})" for r in index_rows() if r["table"] == name), "",
                "| Column | Meaning | Domain (logical) | Type (physical) | Required | NULL means | Key role | FK → parent (on delete / on update) | Default | Rule (CHECK) | Privacy | Normal form | Source element |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in t["fields"]:
            c = f["name"]; lf = ltab[name].get(c, {})
            role = "PK" if f.get("primary") else ("UQ" if f.get("unique") or any(c in k for k in keys[1:]) else ("FK" if (name, c) in fk else "attribute"))
            if (name, c) in fk and role != "FK": role += " + FK"
            fkc = (f"{fk[(name, c)][0]}.{fk[(name, c)][1]} ({fk[(name, c)][2]} / {fk[(name, c)][3] or 'No action'}) — "
                   + FK_REASON.get((name, fk[(name, c)][0]), FK_REASON.get(fk[(name, c)][0], ""))) if (name, c) in fk else "—"
            req = "yes" if f.get("notNull") or f.get("primary") else "no"
            nul = "—" if req == "yes" else DEFS.NULL_MEANING.get((name, c), DEFS.NULL_TABLE.get(name, "not applicable"))
            dom = (lf.get("comment") or f.get("comment") or "").split(" — ")[0].replace("domain: ", "")
            priv = cls.get((name, c), cls.get((name, "*"), "internal"))
            out.append(f"| `{c}` | {cell(meaning(name, c))} | {cell(dom)} | {cell(f.get('type'))} | {req} | {cell(nul)} | {role} | {cell(fkc)} | {cell(f.get('default'))} | "
                       f"{cell(lf.get('check') or f.get('check'))} | {cell(priv)} | {NORMAL_FORM[name]} | `E-{name}.{c}` |")
        out.append("")
    return "\n".join(out)

# ---------------------------------------------------------------- field register
BI, POS, HOLD, PAY, ST, UC, AL, CO = "bond_instrument", "bond_position", "holding", "monthly_payment", "app_settings", "update_check", "alert", "issuer_company"
# value: (status, home, note)  status ∈ stored | derived | constant | not-stored
FIELDS = {
 "about": {"version": ("constant", "app build", "app version string, not data"), "tagline": ("constant", "app text", ""),
   "verifiedStable": ("stored", f"{UC}.is_verified_stable", ""), "updateAvailable": ("derived", f"engine: {UC}.latest_version > app version", "DBC-31"),
   "checkStatus": ("stored", f"{UC}.check_status", ""), "lastCheckedAt": ("stored", f"{UC}.last_checked_at", ""), "latestVersion": ("stored", f"{UC}.latest_version", ""),
   "releaseNotesLabel": ("stored", f"{UC}.release_notes_label", ""), "releaseNotesUrl": ("stored", f"{UC}.release_notes_url", ""), "releaseNotesBody": ("stored", f"{UC}.release_notes_body", ""),
   "sourceUrl": ("constant", "app text", "AB-P2"), "feedbackDeskSla": ("constant", "app text", "AB-P2"), "license": ("constant", "app text", ""),
   "updateDismissed": ("stored", f"{UC}.is_update_dismissed", ""), "remindTomorrowAt": ("stored", f"{UC}.remind_after_at", ""),
   "storageInformation": ("derived", "engine: file size + PRAGMA user_version", "P5/P6"), "downloadUrl": ("stored", f"{UC}.download_url", "")},
 "alert": {"id": ("stored", f"{AL}.id", ""), "createdAt": ("stored", f"{AL}.raised_at", ""), "severity": ("stored", f"{AL}.severity", "DBC-30"), "title": ("stored", f"{AL}.title", ""),
   "body": ("stored", f"{AL}.body", ""), "message": ("stored", f"{AL}.message", ""), "bondId": ("derived", f"{AL}.holding_id or the position of {AL}.bond_instrument_id", "AL-D3"),
   "action": ("derived", f"engine: from {AL}.alert_type / severity", "AL-L5"), "read": ("stored", f"{AL}.is_read", ""), "direction": ("stored", f"{AL}.direction", ""),
   "ratingChange": ("stored", f"{AL}.new_grade", "with rating_agency, agency_name, old_grade and changed_on; ended_at hides a lowering that is over (CR-043)")},
 "bond-master": {"isin": ("stored", f"{BI}.isin", ""), "company": ("stored", f"{CO}.company_name", ""), "couponPercent": ("stored", f"{BI}.coupon_percent", "DBC-18"),
   "payoutCycle": ("stored", f"{BI}.payout_cycle", ""), "faceValue": ("stored", f"{BI}.face_value_minor", ""), "rating": ("stored", f"{BI}.credit_rating", ""),
   "ratingAgency": ("stored", f"{BI}.rating_agency", ""), "issuerType": ("stored", f"{BI}.issuer_type", ""), "secured": ("stored", f"{BI}.is_secured", ""),
   "listingStatus": ("stored", f"{BI}.listing_status", ""), "maturityDate": ("stored", f"{BI}.maturity_on", ""), "source": ("stored", f"{BI}.field_sources", "winning data_source per field (BR11)"),
   "fetchedAt": ("stored", f"{BI}.last_fetched_at", "")},
 "bond": {"id": ("stored", f"{POS}.id", ""), "isin": ("stored", f"{BI}.isin", ""), "series": ("stored", f"{BI}.series", ""), "exchange": ("stored", f"{BI}.exchange", ""),
   "payoutBlock": ("derived", f"engine: next/missed/last payout from {PAY}", "DBC-31"), "company": ("stored", f"{CO}.company_name", ""), "name": ("stored", f"{BI}.bond_name", ""),
   "amount": ("stored", f"{HOLD}.invested_minor (holding) / {POS}.planned_amount_minor (watching)", "DBC-35; empty target → null"),
   "watchState": ("derived", "v_bond_position.watch_state", "P4"), "status": ("derived", "engine: holding status at read time", "DBC-29"), "dangerReason": ("derived", "engine: why the holding is in Danger", "DBC-29"),
   "creditDay": ("derived", f"{HOLD}.credit_day else {BI}.credit_day else day of {BI}.maturity_on", "DBC-34; L6 flag"), "listingStatus": ("stored", f"{BI}.listing_status", ""),
   "createdAt": ("stored", f"{POS}.saved_at", ""), "startDate": ("stored", f"{BI}.start_on", ""), "endDate": ("stored", f"{BI}.maturity_on", "end = maturity"),
   "tenureMonths": ("derived", f"engine: {BI}.start_on..maturity_on", "DBC-31"), "maturity": ("derived", f"engine: face value × quantity at maturity", "DBC-31"),
   "maturityDate": ("stored", f"{BI}.maturity_on", ""), "faceValue": ("stored", f"{BI}.face_value_minor", ""), "rating": ("stored", f"{BI}.credit_rating", ""),
   "agency": ("stored", f"{BI}.rating_agency", ""), "couponPercent": ("stored", f"{BI}.coupon_percent", ""), "expectedYieldPercent": ("stored", f"{POS}.offered_yield_percent", ""),
   "payoutCycle": ("stored", f"{BI}.payout_cycle", ""), "issuerType": ("stored", f"{BI}.issuer_type", ""), "secured": ("stored", f"{BI}.is_secured", ""),
   "broker": ("stored", f"{POS}.broker_name", ""), "purchaseDate": ("stored", f"{HOLD}.purchase_on", ""), "goalId": ("stored", f"{POS}.goal_id", ""),
   "sourceNote": ("stored", f"{POS}.source_note", ""), "qty": ("stored", f"{HOLD}.quantity / {POS}.planned_quantity", "DBC-33/35"), "brokerRef": ("stored", f"{HOLD}.broker_ref", ""),
   "interestPayout": ("derived", "engine: official facts × quantity", "DBC-27"), "updatedAt": ("stored", f"{POS}.updated_at (latest of position, holding)", ""),
   "fieldSources": ("stored", f"{BI}.field_sources", ""), "companyKey": ("stored", f"{CO}.id", ""), "agencyName": ("not-stored", "the name of the agency of the rating that counts; stored as instrument_rating.agency_name", "FEAT-240"),
   "unrated": ("derived", f"{POS}.own_values, else {BI}.is_unrated", "FEAT-242"), "noEndDate": ("derived", "v_bond_fact.has_no_end_date", "FEAT-242"),
   "daysToMaturity": ("derived", "engine: today in India to v_bond_fact.maturity_on", "DBC-31"), "ownValues": ("stored", f"{POS}.own_values", "FEAT-242"),
   "payoutPlan": ("derived", "engine: the fields of payout-plan", "FEAT-247"), "liquidityGrade": ("derived", "engine: the grade of liquidity", "FEAT-248"),
   "missing": ("derived", "engine: the needed boxes that no website and no own value fills", "FEAT-246"), "hasNewDetails": ("derived", "engine: instrument_change after bond_instrument.changes_seen_at", "FEAT-047 (CR-046)"),
   "goalName": ("derived", "goal.goal_name of bond_position.goal_id", "FEAT-033"), "payoutsDue": ("derived", f"engine: planned payouts before today without a {PAY} row", "FEAT-033, D-01"),
   "ratingLowered": ("derived", f"engine: instrument_rating rows since {HOLD}.purchase_on", "FEAT-033")},
 "payout-plan": {k: ("derived", "engine: today in India, maturity_on, payout_cycle, credit_day and coupon_percent, the own values first", "FEAT-247") for k in
   ("maturityDate", "noEndDate", "ended", "monthsLeft", "daysLeft", "endsSoon", "paymentsLeft", "nextInterestDate", "nextInterestEstimated")},
 "liquidity": {**{k: ("derived", "engine: market_trade of the latest 30 rows of market_day that were read", "FEAT-248") for k in
   ("grade", "daysKnown", "daysTraded", "lastTradedOn", "bondsTraded", "valueTraded", "trades", "bondsPerTradedDay", "latestDays", "asOf")},
   "reading": ("derived", "engine: whether the reading of the trading days runs", "FEAT-248"), "lastPrice": ("stored", "market_trade.last_price_minor", "FEAT-248")},
 "watch-detail": {"before": ("derived", "engine: the old values of instrument_change", "FEAT-047 (CR-046)"), "brokers": ("derived", f"{POS}.broker_name and offered_yield_percent of every watched entry of the ISIN", "FEAT-245"), "bond": ("derived", "engine: the fields of bond", "FEAT-026"), "facts": ("derived", "engine: the fields of lookup from the stored facts, without a Fetch", "FEAT-026")},
 "own-values": {k: ("stored", f"{POS}.own_values", "one key for each own value (FEAT-242)") for k in
   ("company", "rating", "agency", "unrated", "couponPercent", "faceValue", "payoutCycle", "issuerType", "listingStatus", "maturityDate", "noEndDate", "creditDay", "secured")},
 "dashboard-summary": {k: ("derived", "engine: aggregates of holding, monthly_payment, bond_instrument, alert", "DBC-31; L5 getDashboard") for k in
   ("alertsBadge", "watchCount", "holdingCount", "kpis", "statusCounts", "ongoingSummary", "holdings", "returnsLedger", "cashflow", "topHolding", "recentAlerts")},
 "goal-detail": {"goal": ("stored", "goal.*", "same as goal schema"), "months": ("derived", "engine: goal months × linked payments", "DBC-31"),
   "totals": ("derived", "engine", "DBC-31"), "linkedBonds": ("derived", f"{POS} where goal_id = goal.id", ""), "missedMonthsCount": ("derived", "engine", "DBC-31"),
   **{k: ("derived", "engine: linked payments outside the months of the goal", "FEAT-033") for k in ("before", "after")}},
 "goal": {"id": ("stored", "goal.id", ""), "name": ("stored", "goal.goal_name", ""), "monthlyAmount": ("stored", "goal.monthly_amount_minor", ""), "startDate": ("stored", "goal.start_on", ""),
   "endDate": ("stored", "goal.end_on", ""), "totalMonths": ("derived", "engine: start..end", "DBC-31"), "targetAmount": ("derived", "engine: monthly × months", "DBC-31"),
   "savedAmount": ("derived", "engine: from linked holdings", "DBC-31"), "note": ("stored", "goal.note", "legacy field; locked form never sets it"), "status": ("stored", "goal.goal_status", ""),
   "health": ("derived", "engine", "DBC-31"), "completedMonths": ("derived", "engine", "DBC-31"), "missedMonthsCount": ("derived", "engine", "DBC-31"),
   "paceText": ("derived", "engine", "DBC-31"), "updatedAt": ("stored", "goal.updated_at", "")},
 "lookup": {"isin": ("stored", f"{BI}.isin", ""), "ownValues": ("stored", f"{POS}.own_values", "the set of the entries already watched (FEAT-242)"), "state": ("derived", "engine: fetch state of this lookup", "WL-C3"), "company": ("stored", f"{CO}.company_name", ""),
   "rating": ("stored", f"{BI}.credit_rating", ""), "agency": ("stored", f"{BI}.rating_agency", ""), "agencyName": ("not-stored", "the name of the agency of the shown rating; stored as instrument_rating.agency_name", "FEAT-240"), "issuerType": ("stored", f"{BI}.issuer_type", ""), "couponPercent": ("stored", f"{BI}.coupon_percent", ""),
   "faceValue": ("stored", f"{BI}.face_value_minor", ""), "payoutCycle": ("stored", f"{BI}.payout_cycle", ""), "secured": ("stored", f"{BI}.is_secured", ""),
   "assetCover": ("stored", f"{BI}.cover_percent", "with cover_kind and cover_description (CR-042)"),
   "maturityDate": ("stored", f"{BI}.maturity_on", ""), "noEndDate": ("stored", f"{BI}.has_no_end_date", ""), "creditDay": ("stored", f"{BI}.credit_day", "DBC-34 official"), "listingStatus": ("stored", f"{BI}.listing_status", ""),
   "duplicateInWatchlist": ("derived", "v_bond_position (B1 / DBC-01)", "C4: true for the same ISIN at the same broker (DBC-01)"), "existingBroker": ("stored", f"{POS}.broker_name of the active position", ""),
   "isinLocked": ("not-stored", "UI form state", "FEAT-012"), "identitySource": ("stored", f"{BI}.field_sources", "auto vs user chips"),
   "staleData": ("derived", "bond_instrument and instrument_rating compared with this one answer", "FEAT-237"),
   "olderFacts": ("not-stored", "the names of the facts that make staleData of this one answer true", "FEAT-237"),
   "unrated": ("not-stored", "what a website says of the rating in this one answer; stored as bond_instrument.is_unrated", "FEAT-009"),
   "agencyRatings": ("not-stored", "the latest rating of every agency, worked out from the rows of instrument_rating", "FEAT-240"),
   "agenciesDiffer": ("not-stored", "whether two ratings of the last two years differ, worked out at each read from the rows of instrument_rating", "FEAT-240"),
   "ratingSignals": ("not-stored", "the last change of each agency, worked out at each read from the rows of instrument_rating", "FEAT-240"),
   "ratingHistory": ("not-stored", "every known change of each agency, worked out at each read from the rows of instrument_rating", "FEAT-240"),
   "negativeWatches": ("not-stored", "the agencies that watch their rating with a negative direction, worked out at each read from the rows of instrument_rating", "FEAT-240"),
   "nextInterestDate": ("not-stored", "worked out for this one answer; the saved schedule comes from payout_cycle, credit_day and maturity_on", "FEAT-009"),
   "nextInterestEstimated": ("not-stored", "tells how sure nextInterestDate of this one answer is", "FEAT-009"),
   "payoutPlan": ("derived", "engine: the fields of payout-plan", "FEAT-247"), "liquidity": ("derived", "engine: the fields of liquidity", "FEAT-248"),
   "earlyEnd": ("stored", f"{BI}.has_early_end", "with the first day to come of call_days (CR-044)"), "paidLast": ("stored", f"{BI}.payment_rank", "only subordinated and perpetual (CR-044)"), "deepDiscount": ("stored", f"{BI}.is_deep_discount", "only when a website itself says so (CR-045)"),
   "factDays": ("stored", f"{BI}.field_days", "FEAT-250"),
   "factSources": ("not-stored", "the website that gave each fact of this one answer; saving the bond writes field_sources", "FEAT-009"),
   "fetchedAt": ("not-stored", "the time of this one answer; saving the bond writes last_fetched_at", "FEAT-009")},
 "payment": {"id": ("stored", f"{PAY}.id", ""), "bondId": ("stored", f"{PAY}.holding_id", "= bond_position.id"), "month": ("stored", f"{PAY}.payout_month", ""),
   "amount": ("stored", f"{PAY}.received_minor", "unpaid → 0 by engine (P7 #12)"), "paid": ("derived", "v_payment.is_paid", "DBC-31"), "tdsApplied": ("derived", "v_payment.is_tds_applied", "DBC-26"),
   "paymentType": ("stored", f"{PAY}.payment_type", ""), "cycleNumber": ("stored", f"{PAY}.cycle_number", ""), "scheduledGross": ("derived", "engine: official facts", "DBC-27"),
   "expectedNet": ("derived", "engine: gross − 10% TDS", "DBC-27"), "interest": ("derived", "v_payment.interest_minor", "DBC-25/31"), "principal": ("stored", f"{PAY}.principal_minor", ""),
   "tds": ("stored", f"{PAY}.tds_minor", ""), "creditDate": ("stored", f"{PAY}.credit_on", ""), "remarksChip": ("stored", f"{PAY}.remarks_chip", ""), "note": ("stored", f"{PAY}.note", ""),
   "exitDate": ("stored", f"{PAY}.exit_on", ""), "liquidationProceeds": ("stored", f"{PAY}.liquidation_proceeds_minor", ""), "exitReasonChip": ("stored", f"{PAY}.exit_reason_chip", ""),
   "exitRemark": ("stored", f"{PAY}.exit_remark", ""), "updatedAt": ("stored", f"{PAY}.updated_at", ""),
   "notForMe": ("stored", f"{PAY}.is_not_for_me", "FEAT-033, CR-080")},
 "planned-payouts": {"payouts": ("derived", "engine: official facts and the values of the move form", "FEAT-033, D-01"),
   "maximumAmount": ("derived", f"{ST}.company_limit_minor + company_limit_buffer_minor", "DBC-04, DBC-05")},
 "portfolio-matrix": {k: ("derived", "engine: cashflow matrix from monthly_payment", "DBC-31; P3 Q2") for k in ("cy", "years", "months", "rows", "totalInflow")},
 "prefs": {"hideAmounts": ("stored", f"{ST}.is_amounts_hidden", ""), "startupHideAmounts": ("stored", f"{ST}.is_startup_amounts_hidden", ""), "emailAddress": ("stored", f"{ST}.email_address", ""),
   "autoFetchLastSyncedAt": ("derived", "latest successful fetch_run.finished_at", "L6"), "lastBackupAt": ("stored", f"{ST}.last_backup_at", ""), "snapshotStatus": ("stored", f"{ST}.snapshot_status", ""),
   "notificationRetentionDays": ("stored", f"{ST}.notification_retention_days", ""), "systemInformation": ("derived", "engine: app version, platform, schema version (PRAGMA user_version)", "P5 flag"),
   "biometricLock": ("stored", f"{ST}.is_biometric_lock_on", ""), "lockTimeout": ("stored", f"{ST}.lock_timeout", ""), "lockPausedUntil": ("derived", f"engine: {ST}.lock_pause_ends_at while the pause runs by both clocks of the phone ({ST}.lock_pause_boot_at) and its number of starts ({ST}.lock_pause_boot_number)", "FEAT-157 (ADR-0022)"), "alertPayout": ("stored", f"{ST}.is_payout_alert_on", ""),
   "alertRating": ("stored", f"{ST}.is_rating_alert_on", ""), "alertSync": ("stored", f"{ST}.is_sync_alert_on", ""), "emailAlert": ("stored", f"{ST}.is_email_alert_on", ""),
   "autoFetch": ("stored", f"{ST}.is_auto_fetch_on", "coming soon (DBC-H3)"), "autoFetchComingSoon": ("constant", "feature flag in the app", "ST-D2"),
   "gmailConnected": ("derived", "Google grant in the SecretStore (Android Keystore)", "no column: read-only, never in the DB (OD-3, CR-API-05)"),
   "driveConnected": ("stored", f"{ST}.is_drive_connected", "tokens in Android Keystore, never in the DB"), "extraLockOn": ("derived", "backup key in the SecretStore (Android Keystore)", "no column: read-only, never in the DB (CR-API-13)"), "driveEmailAddress": ("derived", "Drive grant record in the SecretStore (Android Keystore)", "no column (CR-API-13)"), "lastEmailSentAt": ("derived", "Gmail connection record in the SecretStore (Android Keystore)", "no column (CR-API-13)"), "watchlistAutoDeleteDays": ("stored", f"{ST}.watchlist_auto_delete_days", "unused in MVP (DBC-11, contract flag)")},
 "bond-detail": {"bond": ("stored", "bond.*", "same as bond schema"), "facts": ("stored", "bond-master.*", "same as bond-master schema"),
   "returnsOverview": ("derived", f"engine: {HOLD}.invested_minor and {PAY} rows", "DBC-31"), "ratingAudit": ("derived", f"engine: the shown ratings of two agencies compared, worked out from the rows of instrument_rating", "DBC-41"),
   "nextPayout": ("derived", f"engine: official schedule and {PAY}", "DBC-27/31"), "recentReceipts": ("derived", f"engine: latest received {PAY} rows", "DBC-31"),
   "paymentsMiniLedger": ("derived", f"engine: {PAY} rows with their computed status", "DBC-31"),
   **{k: ("derived", f"engine: planned payouts and {PAY} rows", "FEAT-033, D-01") for k in ("payouts", "payoutCounts", "eachPayout", "next12Months")},
   "goal": ("derived", "engine: the goal of bond_position.goal_id with its saved amount and state", "FEAT-033"),
   **{k: ("derived", "engine: the rows of instrument_rating", "FEAT-033") for k in ("ratingSincePurchase", "otherAgencies")}},
 "bond-history-page": {"items": ("derived", "engine: change_log rows of the position, newest first", "WL-F2"), "nextCursor": ("not-stored", "paging value of this answer", "")},
 "backup": {k: ("not-stored", "header of the backup file in the owner's Google Drive", "CR-API-13") for k in ("backupId", "createdAt", "appVersion", "hasExtraLock", "isRestorable")},
 "backup-list": {"backups": ("not-stored", "list of the files in the hidden app folder of Google Drive", "CR-API-13")},
 "backup-result": {"made": ("not-stored", "result of this one backup", "CR-API-13"), "backup": ("not-stored", "header of the newest backup file", "CR-API-13")},
 "restore-result": {"createdAt": ("not-stored", "header of the restored backup file", "CR-API-13"), "bonds": ("derived", "engine: count of bond_position rows after the restore", "CR-API-13"), "goals": ("derived", "engine: count of goal rows after the restore", "CR-API-13")},
 "extra-lock-check": {"isCorrect": ("not-stored", "result of this one check", "CR-API-13")},
 "email-test-result": {"sent": ("not-stored", "result of this one send (Gmail API)", ""), "error": ("not-stored", "problem of this one send (RFC 9457)", "")},
 "payout-schedule-page": {"items": ("derived", f"engine: {PAY} rows and the official schedule", "DBC-27/31"), "nextCursor": ("not-stored", "paging value of this answer", "")},
 "search-page": {"items": ("derived", "engine: search over bond_position, bond_instrument, goal", "same as search-result schema"), "nextCursor": ("not-stored", "paging value of this answer", ""),
   "query": ("not-stored", "echo of the request; searches are not stored", "SE-E1"), "scope": ("not-stored", "echo of the request", "SE-F2"),
   "exactIsinDetected": ("derived", "engine: 12-character ISIN check of the query", "SE-N1"), "directFetchReady": ("derived", "engine: same condition as exactIsinDetected", "SE-N1"),
   "total": ("derived", "engine: count of the matches", "SE-R1"), "exactIsinPreview": ("derived", f"engine: {BI} and {CO} row of the typed ISIN", "SE-N2"), "counts": ("derived", "engine: matches per group", "SE-R2")},
 "search-result": {k: ("derived", "engine: search over bond_position, bond_instrument, goal", "L5 searchEntities") for k in
   ("entityType", "id", "title", "subtitle", "isin", "ratingChip", "status", "dangerReason", "watchState", "yieldPercent", "broker", "amount", "payoutDate", "endDate", "linkedBondCount", "progressPercent", "mappedYield")},
 "sync-result": {"state": ("derived", "latest fetch_run.run_outcome", ""), "success": ("derived", "fetch_run.run_outcome", ""), "lastFetched": ("derived", "latest successful fetch_run.finished_at", "DBC-14 keeps fetch_run"),
   "stale": ("derived", "failed latest fetch_run + earlier success", ""), "error": ("derived", "source_snapshot.error_message of the failed run (same day) / engine problem", ""),
   **{k: ("derived", "engine: the running or last Sync", "") for k in ("done", "total", "failed", "failure", "waitSeconds")},
   "nseReading": ("derived", "engine: the reading of the trading days runs", "FEAT-047 AC-9"), "nseSilent": ("derived", "engine: failed_job of readMarketDays beside market_day", "FEAT-047 AC-10"), "latestTradingDay": ("derived", "market_day.trade_on, the newest that was read", "FEAT-047 AC-9")},
}

def field_register():
    rows = []
    for p in sorted(glob.glob(P("contracts", "schemas", "*.json"))):
        name = os.path.basename(p)[:-5]
        props = list(json.load(open(p, encoding="utf-8")).get("properties", {}))
        for i, f in enumerate(props, 1):
            status, home, note = FIELDS.get(name, {}).get(f, ("pending", "", "NOT MAPPED"))
            rows.append({"field_id": f"FR-{name}-{i:02d}", "parent_input_id": f"IN-CON-{name}", "contract_field": f"{name}.{f}",
                         "status": status, "home": home, "note": note, "tracker_status": "done" if status != "pending" else "pending",
                         "owner": OWNER, "date": DATE})
    return rows

# ---------------------------------------------------------------- coverage tracker
DBC_TABLES = {
 1: "issuer_company, bond_position, watchlist_entry, holding, v_bond_position", 2: "bond_position, monthly_payment, v_bond_position", 3: "issuer_company (issuer_code, normalised_name)",
 4: "app_settings.company_limit_minor", 5: "app_settings.company_limit_buffer_minor", 6: "holding (B2 trigger), app_settings", 7: "bond_position.limit_override_*",
 8: "bond_position", 9: "— (nothing stored by design)", 10: "holding (PK = bond_position_id)", 11: "watchlist_entry", 12: "fetch_run.trigger_code", 13: "source_snapshot",
 14: "source_snapshot, fetch_run, job_run", 15: "bond_instrument, issuer_company, data_source", 16: "monthly_payment", 17: "all *_minor columns", 18: "all *_percent columns",
 19: "all *_on / *_at columns", 20: "all code columns (CHECK IN)", 21: "all tables (naming)", 22: "bond_position, watchlist_entry, change_log", 23: "holding",
 24: "bond_position, holding, change_log", 25: "monthly_payment", 26: "monthly_payment / v_payment", 27: "bond_instrument (engine calc)", 28: "bond_instrument",
 29: "holding, monthly_payment (engine calc)", 30: "alert.severity", 31: "v_payment, v_bond_position (nothing stored)", 32: "bond_instrument, issuer_company, instrument_rating, instrument_change, source_snapshot, alert", 33: "holding.quantity, bond_position.planned_quantity",
 34: "bond_instrument.credit_day, holding.credit_day", 35: "bond_position.planned_amount_minor, planned_quantity", 36: "app_settings.alerts_cleared_at, alert",
 37: "monthly_payment, v_bond_position", 38: "monthly_payment (B16)", 39: "issuer_company, bond_instrument", 40: "monthly_payment (B8)",
 41: "instrument_rating, alert UNIQUE", 42: "file bonds.db (P5)", 43: "PRAGMA secure_delete / WAL checkpoint (P5)", 44: "backup / restore (P5 §6)", 49: "— (a file beside the database)",
 50: "bond_instrument, instrument_rating, bond_position (checked by the engine before the save)", 51: "bond_instrument, instrument_rating, bond_position (checked by the engine before the save)",
 52: "market_day, market_trade", 53: "saved_answer", 54: "— (the app keeps the key of the open form)", 55: "failed_job"}
CONVENTION = {17, 18, 19, 20, 21, 42, 43, 44, 49}
OTHER_INPUTS = [  # (id, title, tables, C, L, P)
 ("IN-NFR-CAP-001", "volume bounds 500 bonds / 10k ledger / 1k alerts / 5k cache", "all (P3 measured at 30k payments)", "n/a", "done", "done"),
 ("IN-NFR-CAP-002", "single writer + WAL", "PRAGMA journal_mode (P5)", "n/a", "n/a", "done"),
 ("IN-NFR-REL-001", "no loss on kill mid-write", "transactions (L4) + WAL (P5)", "n/a", "done", "done"),
 ("IN-NFR-REL-002", "restore all-or-nothing", "backup / restore (P5 §6, DBC-44)", "n/a", "n/a", "done"),
 ("IN-NFR-REL-004", "RPO = last Drive backup, age shown", "app_settings.last_backup_at", "n/a", "done", "done"),
 ("IN-NFR-REL-006", "clean start after kill", "WAL + quick_check (P5, migrate.py)", "n/a", "n/a", "done"),
 ("IN-NFR-PERF-002", "offline use after first load", "all data local (DBC-42)", "done", "done", "done"),
 ("IN-SEC-classification", "classification per table", "governance/classification.json", "n/a", "done", "done"),
 ("IN-SEC-erasure_map", "erasure per store", "governance/retention-and-erasure.json", "n/a", "n/a", "done"),
 ("IN-CON-problem", "contract schema problem.json (RFC 9457 error envelope: type, title, status, detail) — no data element", "none — errors are not stored", "n/a", "n/a", "n/a"),
]

def coverage_tracker(field_rows):
    rows = []
    req = load("docs/planning/db_claude_core_rules_psrs_20261209.json")["requirements"]
    for r in req:
        n = r["id"].split("-")[1]
        if n.startswith("H"):
            rows.append([r["id"], r["text"][:90], "— (coming soon / v1.1)", "pending", "pending", "pending", "pending",
                         f"{OWNER}; arrives with its release (phase {r['phase']})", DATE])
            continue
        n = int(n)
        c = "n/a" if n in CONVENTION else "done"
        rows.append([r["id"], r["text"][:90], DBC_TABLES[n], c, "done", "done", "done", OWNER, DATE])
    for i, t, tab, c, l, p in OTHER_INPUTS:
        rows.append([i, t, tab, c, l, p, "done", OWNER, DATE])
    schemas = sorted({r["parent_input_id"] for r in field_rows})
    for s in schemas:
        fr = [r for r in field_rows if r["parent_input_id"] == s]
        done = all(r["tracker_status"] == "done" for r in fr)
        rows.append([s, f"contract schema {s[7:]}.json ({len(fr)} fields, see field_register.json)", "see field_register.json", "n/a", "done", "done",
                     "done" if done else "pending", OWNER, DATE])
    return rows

def csv_text(header, rows):
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n"); w.writerow(header)
    for r in rows: w.writerow([r[h] for h in header] if isinstance(r, dict) else r)
    return buf.getvalue()

def coverage_readme(tracker, fields):
    st = [r[6] for r in tracker]; done = st.count("done"); pend = st.count("pending")
    fs = [r["tracker_status"] for r in fields]
    kinds = {k: sum(1 for r in fields if r["status"] == k) for k in ("stored", "derived", "constant", "not-stored", "pending")}
    GLOSSARY_VERSION = rt.rv.joined(load("design/db/conceptual/glossary.json"))   # read, never hardcoded (S4-1.4)
    return f"""# Coverage — DK Bond Tracker database (GENERATED by tools/db-design/gen_docs.py)

| Register | Rows | Done | Pending | N/A | Coverage (done ÷ (total − N/A)) |
|---|---|---|---|---|---|
| `coverage_tracker.json` (inputs → tables → C/L/P) | {len(tracker)} | {done} | {pend} | 0 | **{100 * done / len(tracker):.1f} %** |
| `field_register.json` (contract fields → home) | {len(fields)} | {fs.count('done')} | {fs.count('pending')} | 0 | **{100 * fs.count('done') / len(fields):.1f} %** |

- Pending tracker rows are the four on-hold requirements DBC-H1..H4. Each arrives with its own release, and the owner is the developer. They are not part of MVP. Review: at the v1.1 release plan, latest 2027-06-30 (waiver, `design/db/schema-lock.json` §3).
- Field homes: {kinds['stored']} stored in a column · {kinds['derived']} derived (view or engine, DBC-31) · {kinds['constant']} constant app text · {kinds['not-stored']} UI state only · {kinds['pending']} unmapped.
- Columns of `coverage_tracker.json`: input_id · input · tables / columns · conceptual · logical · physical · status · owner · date.
- This coverage % is reported at every stage gate from now on (S3-11.13); the gate records cite this file.

## Requirements Coverage run (checklist S4) — files in this folder
Generated by `tools/db-design/gen_coverage.py` (re-computes every number; `--check` fails on a stale file or a missed target), except the hand-kept source `requirement_map.py` and the records marked *hand*.

| Order (S4-2.3) | File | Content |
|---|---|---|
| 1 inventory | `requirement-extraction.json` | every requirement and every acceptance criterion → entities (nouns) + C/R/U/D (verbs), or the no-data reason |
| 1 inventory | `data-requirements-inventory.json` | every data element: id, definition, type, format, allowed values, required, default, unique, owner, privacy, retention, derived formula, time/money/language rule, example, glossary term |
| 1 inventory | `entities.json`, `code-lists.json` | per entity: volumes, CRUD reasons, history level, deletion, retention action, children on delete · every code list with every value and its meaning |
| 2 CRUD | `crud-matrix.json`, `role-access.json` | feature (FEAT-001..226 + system paths) × entity · role × entity |
| 3 state models | `state-models.json` (*hand*) | states, transitions, illegal transitions and where they are refused |
| 4 field mapping | `field-mapping.json`, `backward-trace.json` | page + contract field → table.column, transformation, element; types / required-ness / enums compared across layers · every column traced back |
| 5 business rules | `business-rules.json` | rule, source, enforcement point, database object, test ids |
| 6 history and audit | `history-and-audit.json` (*hand*) | history level per entity; audit-column decision (ADR-0007) |
| 7 walk-throughs | `walkthroughs.json` (*hand*), `hoberman-scorecard.json` (*hand*) | lists/reports traced; spec examples + edge rows (`physical/tests/test_p8_examples.py`) |
| 8 gap log | `gap-log.json` | every gap: type, source, owner, decision, fix, status |
| 9 coverage report | `coverage-report.json` | the numbers per model version (script output) |

- **Roles (S4-2.4):** data modeller = db-claude lane (fills the files) · product owner = Developer (confirms the content) · tech lead = Developer (signs the gate).
- **Entity work order (S4-2.5):** reference → foundation → master → transaction → link → history (`entities.json` order, column `category`).
- **Re-run triggers (S4-2.6):** every new feature, every approved change request that touches data, every requirements or contract version change → update `requirement_map.py` / the model, then rerun the generators.
- **Change impact (S4-15.2):** before a change is accepted, rerun `gen_coverage.py` on the change branch and record the diff of `requirement-extraction.json`, `field-mapping.json` and `backward-trace.json` (affected entities, columns, changesets) in the gap log entry.
- **Gap fixes (S4-13.4):** one commit changes the DrawDB model, these files and the changelog together (pre-release: v001 regenerated; after release: a new `vNNN/` folder, expand-only).
- **Feature order (S4-13.3):** `docs/build/feature-order.json` (2026-12-10) records it: the feature order is the `Build Order` column of `docs/planning/feature-component-map.json`. All gaps so far are on build-order-1 MVP features and were closed before the next stage (single-track rule, AGENTS.md Q11).
- **Hand-over list (S4-12.7):** `handover.json` — items decided here that later subtabs or lanes build or prove (H1–H10).
- **Glossary and domain model received (S4-1.4):** business glossary `design/db/conceptual/glossary.json` **{GLOSSARY_VERSION}** (terms + `system_terms` for the app-owned tables) mirrored in `docs/planning/glossary.json`; Domain Model **v1.1.0** (`design/architecture/dk_bond_tracker_domain_model_v1.json`, inputs IN-09). Every `glossary_term` in the inventory is one of these terms.
- **Element names and the glossary (S4-8.10):** entity names are glossary terms (checked by `check_levels.py --glossary` at the conceptual level). Element names are the entity term plus an ISO/IEC 11179-5 attribute name (conventions.json §2). Column `glossary_term` in the inventory names the entity term of every element.
- **Page fields (S4-3.3):** page inputs and displays are carried by contract fields (`field-mapping.json`, `page` column). Page-only filters, sorts, paging and guards are the `FM-page-*` rows. Page limits equal the contract limits (S4-9.4).
- **Sources present (S4-1.3):** requirements (`docs/planning/`), page specs: **not yet written** in `design/frontend/pages/` (a stub; owner = frontend lane; deferred to the frontend lane schedule — no date set by that lane yet), so the locked screens `design/frontend/stitch/confirmed/` are the page source used here, contract (`contracts/openapi.yaml`, 58 operations, 14 schemas), notifications (alert rules, DBC-30/36/41), imports/exports: none (no-export ruling).
- **NFR data needs (S4-3.7):**

| NFR need | Elements affected |
|---|---|
| volume / growth (NFR-CAP-001) | `monthly_payment`, `alert`, `change_log` (largest); indexes P3 |
| retention (DBC-14, DBC-36, NFR-OBS-001) | `source_snapshot`, `alert`, `feedback_outbox` (entities.json) |
| privacy / classification (IN-08) | `app_settings.email_address`, `feedback_outbox.message_body` (confidential) |
| residency | the whole file (device) + backup (owner's Drive) |
| language | text elements: English UI, UTF-8 stored |
| currency | every `_minor` element: INR only |
| time zone | every `_at` (UTC) and `_on` (IST calendar date) element |
| tenancy | none (ADR-0004) |
"""

# ---------------------------------------------------------------- main
def outputs():
    fields = field_register()
    tracker = coverage_tracker(fields)
    out = {f"design/db/erd/{lv}_erd.svg": svg(lv) for lv in ("conceptual", "logical", "physical")}
    out["design/db/dictionary.json"] = dictionary()
    out["design/db/physical/index-list.json"] = index_list()
    out["design/db/coverage/field_register.json"] = csv_text(["field_id", "parent_input_id", "contract_field", "status", "home", "note", "tracker_status", "owner", "date"], fields)
    out["design/db/coverage/coverage_tracker.json"] = csv_text(["input_id", "input", "tables", "conceptual", "logical", "physical", "status", "owner", "date"], tracker)
    out["design/db/coverage/README.md"] = coverage_readme(tracker, fields)
    return out

if __name__ == "__main__":
    out = outputs()
    if "--check" in sys.argv:
        stale = [p for p, body in out.items() if not os.path.exists(P(p)) or rt.text(P(p)) != body]
        print("stale:", stale or "none"); sys.exit(1 if stale else 0)
    for p, body in out.items():
        os.makedirs(os.path.dirname(P(p)), exist_ok=True)
        rt.save(P(p), body)
    print({p: len(b) for p, b in out.items()})
