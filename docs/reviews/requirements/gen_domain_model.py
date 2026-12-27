#!/usr/bin/env python3
"""Domain model (requirements checklist 02 documentation, Domain Model).

Writes docs/planning/domain-model.md from the locked database design, so the model and the database cannot drift:
  design/db/erd/logical_erd.json        tables and their subject area (bounded context)
  design/db/schema.sql                  foreign keys and their delete behaviour
  design/db/dictionary.md               candidate keys (identifiers)
  design/db/conceptual/glossary.json    one-line definition of every entity
  design/db/conceptual/conceptual_design.md §12.3 / §12.6   relationship readings, cardinality, aggregates

    python3 -B docs/reviews/requirements/gen_domain_model.py          # write
    python3 -B docs/reviews/requirements/gen_domain_model.py --check  # fail when stale or the diagram is malformed
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
OUT = "docs/planning/domain-model.md"
VERSION = "0.3.3-dev.2+watchlist-page"

AREA_OF_COLOUR = {"#175e7a": "A · Bond reference", "#2f7d4f": "B · Investor positions", "#7a5a17": "C · Notifications",
                  "#5b5b7a": "D · System (app operation)"}
# Conceptual relationships (conceptual_design.md §12.3), keyed by (child table, parent table).
REL = {
    ("instrument_change", "bond_instrument"): ("R1", "Each Instrument Change changes exactly one Bond Instrument; a Bond Instrument may be changed by many.", "0..N : 1..1"),
    ("instrument_change", "data_source"): ("R2", "Each Instrument Change is reported by exactly one Data Source; a Data Source may report many.", "0..N : 1..1"),
    ("bond_position", "bond_instrument"): ("R3", "Each Bond Position tracks exactly one Bond Instrument; a Bond Instrument may be tracked as many positions.", "0..N : 1..1"),
    ("bond_position", "goal"): ("R4", "Each Bond Position may be assigned to one Goal (filled once); a Goal may group many positions.", "0..N : 0..1"),
    ("watchlist_entry", "bond_position"): ("R5", "Each Watchlist Entry is exactly one Bond Position; every position starts as one.", "1..1 : 1..1"),
    ("holding", "bond_position"): ("R6", "Each Holding is exactly one Bond Position; a position may become one Holding (at Move).", "0..1 : 1..1"),
    ("monthly_payment", "holding"): ("R7", "Each Monthly Payment is paid on exactly one Holding; a Holding may receive many.", "0..N : 1..1"),
    ("change_log", "bond_position"): ("R8", "Each Change Log row records a change of exactly one Bond Position; a position may have many.", "0..N : 1..1"),
    ("alert", "bond_instrument"): ("R9", "Each Alert may warn about one Bond Instrument; a Bond Instrument may be warned about by many.", "0..N : 0..1"),
    ("alert", "holding"): ("R10", "Each Alert may remind about one Holding; a Holding may trigger many.", "0..N : 0..1"),
    ("bond_instrument", "issuer_company"): ("R11", "Each Bond Instrument is issued by exactly one Issuer Company; a company may issue many.", "0..N : 1..1"),
    ("instrument_rating", "bond_instrument"): ("R12", "Each Instrument Rating rates exactly one Bond Instrument; a Bond Instrument may have many, one for each sentence of a website.", "0..N : 1..1"),
    ("instrument_rating", "data_source"): ("R13", "Each Instrument Rating may be said by one Data Source; a Data Source may say many.", "0..N : 0..1"),
    ("source_snapshot", "data_source"): ("M:N", "A Source Snapshot is what one Data Source reported for one Bond Instrument in one fetch (resolves the many-to-many).", "0..N : 1..1"),
    ("source_snapshot", "bond_instrument"): ("M:N", "(the other side of the same many-to-many)", "0..N : 1..1"),
    ("source_snapshot", "fetch_run"): ("—", "A Source Snapshot belongs to the Fetch Run that produced it; cleared with it.", "0..N : 1..1"),
    ("market_trade", "market_day"): ("R14", "Each Market Trade is read with exactly one Market Day; a day may have many, one for each bond traded; cleared with its day.", "0..N : 1..1"),
}
# Aggregates (conceptual_design.md §12.6): the root owns the lifecycle of its members.
AGGREGATE = {"watchlist_entry": "bond_position", "holding": "bond_position", "monthly_payment": "bond_position",
             "change_log": "bond_position", "instrument_change": "bond_instrument", "instrument_rating": "bond_instrument", "source_snapshot": "fetch_run",
             "market_trade": "market_day"}
FACTS_FROM_OUTSIDE = {"issuer_company", "bond_instrument", "instrument_change", "instrument_rating", "source_snapshot", "market_day", "market_trade"}
VENDORS = [v["vendor"] for v in json.loads(P("contracts/third_party_contract.json").read_text(encoding="utf-8"))["sections"]["1_level_1"]["1_2_vendor_table"]]
WEBSITES = [v for v in VENDORS if not v.startswith(("Google", "GitHub"))]
EXTERNAL = [
    ("Bond facts on the data websites", f"the {len(WEBSITES)} data websites in `data_source` ({', '.join(WEBSITES)})", "explicit fetch by the owner (triggerSync); scheduled auto-fetch is coming soon (DBC-H3)", "the app keeps its own merged copy as Bond Instrument; raw replies are kept 1 day as Source Snapshot"),
    ("App releases", "GitHub Releases", "API call by the daily update check (checkUpdates)", "the app keeps only the last check result (Update Check)"),
    ("Google account and Gmail", "Google, under the owner's own account", "OAuth sign-in and Gmail API calls (alert e-mail copy, feedback)", "the app keeps the e-mail address and grant state in App Settings; the mails live in Gmail"),
    ("Google Drive backup file", "Google Drive (appDataFolder)", "designed (design/security/backup-encryption.md)", "in version 1, switched off until its proofs pass"),
]


def tables():
    d = json.loads(P("design/db/erd/logical_erd.json").read_text(encoding="utf-8"))
    return [(t["name"], AREA_OF_COLOUR[t["color"]], (t.get("comment") or "").split(":")[0]) for t in d["tables"]]


def foreign_keys():
    s = P("design/db/schema.sql").read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\)[^;]*;", s, re.S):
        for fk in re.finditer(r"FOREIGN KEY \((\w+)\) REFERENCES (\w+) \((\w+)\) ON DELETE (\w+)", m.group(2)):
            out.append((m.group(1), fk.group(1), fk.group(2), fk.group(3), fk.group(4).lower()))
    return out


def keys():
    s = P("design/db/dictionary.md").read_text(encoding="utf-8")
    return {m.group(1): m.group(2) for m in re.finditer(r"^## (\w+)\n.*?\*\*Candidate keys:\*\* (.*?)$", s, re.S | re.M)}


def definitions():
    return json.loads(P("design/db/conceptual/glossary.json").read_text(encoding="utf-8"))["definitions"]


def dictionary_rows():
    s = P("design/db/dictionary.md").read_text(encoding="utf-8")
    cur, rows = None, []
    for line in s.splitlines():
        m = re.match(r"^## (\w+)", line)
        if m:
            cur = m.group(1); continue
        m = re.match(r"^\| `([a-z_]+)` \|(.*)$", line)
        if m and cur:
            rows.append((cur, m.group(1), [x.strip() for x in m.group(2).split("|")]))
    return rows


def entity_rows():
    import csv
    return {r["entity"]: r for r in csv.DictReader(P("design/db/coverage/entities.csv").open(encoding="utf-8"))}


def lifecycles():
    """Lifecycle states: conceptual §12.2 for the conceptual entities, state-models.md for the system tables."""
    out = {}
    c = P("design/db/conceptual/conceptual_design.md").read_text(encoding="utf-8")
    sec = c[c.index("### 12.2"):c.index("### 12.3")]
    for line in sec.splitlines():
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[0] not in ("Entity", "---") and not cells[0].startswith("("):
            out[cells[0].lower().replace(" ", "_")] = cells[4]
    sm = P("design/db/coverage/state-models.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^## \d+\. [^(]+\(`(\w+)\.(\w+)`[^:]*: ([^)]+)\)", sm, re.M):
        out.setdefault(m.group(1), m.group(3).strip() + f" (`{m.group(2)}`)")
    return out


def title(t):
    return " ".join(w.capitalize() for w in t.split("_"))


def build():
    T, FK, K, D = tables(), foreign_keys(), keys(), definitions()
    names = [t for t, _, _ in T]
    lines = [f"# Domain model — DK Bond Tracker", "",
             "| | |", "|---|---|",
             f"| Version | {VERSION} · 2026-12-26 |",
             "| State | pass 1 (§1–§6) locked 2026-12-18 (PROVISIONAL, `docs/planning/locks/domain-model-pass1-v0.2.0.json`); pass 2 (§7 onward) in progress |",
             "| Owner | the Developer (data owner); Claude keeps it generated and current |",
             "| Reviewers | the Developer as product owner, database designer and back-end lead (one person), with AGY (first) and Kimi (last); AGY and OpenCode until 2026-12-22 |",
             "| Generated | by `docs/reviews/requirements/gen_domain_model.py` from the locked database design — do not edit by hand |",
             "", "## 1. Sources and precedence", "",
             "The model is generated from the locked database design: the logical diagram `design/db/erd/logical_erd.json`, `design/db/schema.sql`, the data dictionary `design/db/dictionary.md`, the database glossary `design/db/conceptual/glossary.json` and the conceptual design `design/db/conceptual/conceptual_design.md`. "
             "The early architecture domain model (`design/architecture/dk_bond_tracker_domain_model_v1.json`, 2026-12-02) is kept only as the recorded input of the database design; where the two differ, this model and the database design win. "
             "The meaning of every domain term is in `docs/planning/glossary.csv` and in the database glossary.", "",
             "## 2. Bounded contexts and context map", "",
             "One app, one owner, one database on the phone: the four contexts are the subject areas of the locked database design. They share one database and talk only through the engine's services, never by reaching into another context's tables from the screens.", "",
             "| Context | Entities | Who writes |", "|---|---|---|"]
    who = {"A · Bond reference": "the fetch merge only (never the owner directly); Issuer Company may be created when the owner saves an ISIN (DBC-39)",
           "B · Investor positions": "the owner, through the app rules",
           "C · Notifications": "the engine (alert rules)",
           "D · System (app operation)": "the engine (settings by the owner)"}
    for area in AREA_OF_COLOUR.values():
        ents = ", ".join(title(t) for t, a, _ in T if a == area)
        lines.append(f"| {area} | {ents} | {who[area]} |")
    lines += ["", "```mermaid", "flowchart LR",
              "  A[A · Bond reference] -->|facts tracked by| B[B · Investor positions]",
              "  A -->|rating changes warn| C[C · Notifications]",
              "  B -->|payouts remind| C",
              "  D[D · System] -->|fetch runs fill| A",
              "  D -->|settings shape| C",
              "```", "",
              "## 3. Entities", "",
              "Identifier strategy: every entity has a generated identifier, a ULID stored as 26 characters (`id`), except the two subtypes Watchlist Entry and Holding, whose identifier is their Bond Position's (`bond_position_id`), and Source Snapshot, which is identified by its three parents. Natural keys that never change are kept as unique keys (for example the ISIN, the NSDL issuer code). The identifier is fixed at creation and never changes.", "",
              "| Entity | Table | Context | Kind | Definition (what it is) | Identifier · other unique keys |", "|---|---|---|---|---|---|"]
    for t, area, kind in T:
        lines.append(f"| {title(t)} | `{t}` | {area[0]} | {kind} | {D.get(title(t), '—')} | {K.get(t, '—')} |")
    lines += ["", "**Names across the layers** (from `conceptual_design.md` §10). The database and this model use the entity names above; the contract groups some of them into one resource. The mapping is fixed, but the names are not yet the same in every layer:", "",
              "| Entity | Contract schema | Screens |", "|---|---|---|",
              "| Bond Position + Watchlist Entry (+ Bond Instrument facts) | `bond` with watchState = watching | Watchlist |",
              "| Bond Position + Holding (+ Bond Instrument facts) | `bond` with watchState = holding | Portfolio, holding |",
              "| Bond Instrument (+ Source Snapshot) | `bond-master` | bond facts |",
              "| Monthly Payment | `payment` | payment, payout |",
              "| Goal | `goal` | Goals |",
              "| Alert | `alert` | Alerts |",
              "| App Settings | `prefs` | Settings |",
              "| Fetch Run, Job Run | `sync-result` | sync |",
              "| Update Check | `about` | About, update |",
              "",
              "## 4. Relationships", "",
              "Read each row child → parent. Ownership follows the aggregates of the conceptual design (§12.6): inside an aggregate the root owns its members and controls their lifecycle; every other link is a plain reference between two roots. Cardinality is child end : parent end.", "",
              "| # | Child → parent | Reading | Cardinality | Ownership | On delete |", "|---|---|---|---|---|---|"]
    seen = set()
    for child, col, parent, pcol, ondel in FK:
        rid, reading, card = REL[(child, parent)]
        rc, rp = AGGREGATE.get(child, child), AGGREGATE.get(parent, parent)
        member = lambda t, r: title(t) if t == r else f"{title(t)} (member of the {title(r)} aggregate)"
        if rc == rp:
            owner = f"{title(rc)} owns it: both are in the {title(rc)} aggregate; the member is created and changed with its root"
        else:
            owner = (f"none — a reference from {member(child, rc)} to {member(parent, rp)}: two aggregates, each keeps its own lifecycle; "
                     "the delete is blocked while the reference exists" if ondel == "restrict" else
                     f"none — a reference from {member(child, rc)} to {member(parent, rp)}; on delete {ondel}")
        lines.append(f"| {rid} | {title(child)} → {title(parent)} (`{child}.{col}`) | {reading} | {card} | {owner} | {ondel} |")
        seen.add((child, parent))
    missing = set(REL) - seen
    assert not missing, f"relationships without a foreign key: {missing}"
    lines += ["", "The many-to-many between Bond Instrument and Data Source is resolved by the join entity Source Snapshot. No relationship crosses to an outside system by a foreign key (§5).", "",
              "## 5. Ownership", "",
              "All 17 entities are **owned**: the app creates, reads, updates or deletes them on the phone and is their system of record. Four of them hold **facts from outside** (" + ", ".join(title(t) for t in sorted(FACTS_FROM_OUTSIDE)) + "): the app stores its own merged copy, and the outside source is named below. Nothing is shared with another app or server.", "",
              "| Outside thing | Owned by | How the app gets it | What the app keeps |", "|---|---|---|---|"]
    for e in EXTERNAL:
        lines.append("| " + " | ".join(e) + " |")
    lines += ["", "## 6. Class diagram", "",
              "Entities with their identifier and foreign keys; the attributes are in the data dictionary (`design/db/dictionary.md`). The full picture of the tables is the DrawDB diagram `design/db/erd/logical_erd.json`.", "",
              "```mermaid", "classDiagram"]
    fkcols = {}
    for child, col, parent, _, _ in FK:
        fkcols.setdefault(child, []).append(col)
    for t, _, _ in T:
        lines.append(f"  class {t} {{")
        pk = K.get(t, "{id}").split(" · ")[0].strip("{}")
        for c in [x.strip() for x in pk.split(",")]:
            lines.append(f"    +{c} PK")
        for c in fkcols.get(t, []):
            if c not in pk:
                lines.append(f"    +{c} FK")
        lines.append("  }")
    mult = {"0..N": '"*"', "1..1": '"1"', "0..1": '"0..1"'}
    for child, col, parent, _, _ in FK:
        c, p = REL[(child, parent)][2].split(" : ")
        lines.append(f"  {parent} {mult[p]} -- {mult[c]} {child} : {col}")
    lines += ["```", ""]
    lines += pass2(T, K)
    return "\n".join(lines), names, FK


def pass2(T, K):
    E, L, R = entity_rows(), lifecycles(), dictionary_rows()
    cols = {t: [c for tt, c, _ in R if tt == t] for t, _, _ in T}
    L.setdefault("app_settings", "— (one row, changed in place)")
    L.setdefault("source_snapshot", "— (written by a fetch, cleared after 1 day)")
    out = ["## 7. Entity details (pass 2)", "",
           "Lifecycle states and their allowed transitions are in `design/db/coverage/state-models.md`; no feature may put an entity into a state that is not listed there. Volumes, history and deletion come from `design/db/coverage/entities.csv`.", "",
           "| Entity | Lifecycle states | Rows at launch → after 12 months (growth driver) | History rule | Optimistic locking | Reference data owner |", "|---|---|---|---|---|---|"]
    for t, _, kind in T:
        e = E[t]
        lock = "`row_version` (raised by 1 on every change; ADR-0008)" if "row_version" in cols[t] else "none: append-only or written once, never edited"
        ref = "the Developer; seeded at install, changed only by a database change request" if e["category"] == "reference" else "—"
        out.append(f"| {title(t)} | {L.get(t, '—')} | {e['rows_at_launch']} → {e['rows_12_months']} ({e['growth_driver']}) | {e['history_level']}: {e['history_reason']} | {lock} | {ref} |")
    out += ["",
            "- **Every entity in a feature spec exists here first.** A feature spec that needs an entity not in this model stops until the model (and the database design) is changed by a change request and approved again.",
            "- **Identifiers are not guessable.** Every exposed id is a ULID: 26 characters with 80 random bits after the time part, not sequential (`design/db/conventions.md`, ADR-0002; `design/security/security-design.json`). With one owner on one phone there is no other user whose ids could be guessed.",
            "- **One editor.** There is one owner; the row version still stops a lost update between two screens or a screen and a background job.",
            "",
            "## 8. Attributes (pass 2)", "",
            f"All {len(R)} attributes of the {len(T)} entities are listed in the data dictionary `design/db/dictionary.md` (generated from the locked diagrams): name, meaning, domain, SQLite type, required or optional (with what NULL means), key role, foreign key with delete behaviour, default, validity rule (CHECK), privacy class and source element. This model does not copy them; it fixes the shared rules.", "",
            "**The one shared type list** (`design/db/conventions.md`):", "",
            "| Domain | Stored as | Meaning of time / rounding |", "|---|---|---|",
            "| identifier | TEXT, ULID (26 characters) | — |",
            "| code | TEXT, a value of the signed contract's enum | — |",
            "| text | TEXT, UTF-8 (NFC), with a maximum length | — |",
            "| amount (`_minor`) | INTEGER, whole paise, ≥ 0 | money in Indian rupees (INR) only; typed amounts stored exactly; calculated amounts rounded once, half-up to the paisa (DBC-17) |",
            "| percent (`_percent`) | INTEGER, percent × 10,000 (0 to 1,000,000) | four decimals kept exactly; no rounding on store |",
            "| count | INTEGER, whole number in a range | — |",
            "| date (`_on`) | TEXT `YYYY-MM-DD` | a local calendar date, never a UTC instant |",
            "| month | TEXT `YYYY-MM` | a local calendar month |",
            "| instant (`_at`) | INTEGER, epoch milliseconds, UTC | an instant; the contract sends RFC 3339 with 3 fraction digits and `Z` |",
            "| boolean | INTEGER 0 / 1 | — |",
            "| document | TEXT, JSON (one column only: `bond_instrument.field_sources`) | — |",
            ""]
    req = sum(1 for _, _, f in R if f[3] == "yes")
    txt = [(t, c, f) for t, c, f in R if f[1] == "text"]
    lim = [x for x in txt if "length(" in x[2][8] and "<=" in x[2][8]]
    out += [f"- **Required or optional:** {req} required, {len(R) - req} optional; every optional attribute says what NULL means.",
            f"- **Size limits:** {len(lim)} of the {len(txt)} text attributes carry a maximum length in their CHECK; the other one, `issuer_company.normalised_name`, is derived from the company name (which has its limit) by the engine. Lists are not stored as columns; each list in the contract has a maximum page size.",
            "- **Personal data:** every attribute has a privacy class (public, internal, confidential · personal); the classification and its basis are in `design/db/governance/classification.csv`. Personal data: only `app_settings.email_address` (needed by the e-mail alert copy, FEAT-160 / FEAT-233) and the feedback message in `feedback_outbox` (needed by feedback, FEAT-210 / FEAT-235); OAuth tokens and lock secrets live in the Android Keystore, never in the database.",
            "- **Enumerations:** every code attribute takes the values of the signed contract's enum; all values with their meaning are in `design/db/coverage/code-lists.csv`. A new value needs a contract change request and a database change request.",
            "- **Derived attributes:** values calculated from others (goal target, months, saved, health, pace; bond tenure; value per unit; totals) are never stored; they are computed at read time (DBC-31), and each has its formula in `design/db/coverage/data-requirements-inventory.csv` (category derived).",
            "- **Audit attributes:** every table that is changed carries `created_at` and `updated_at`; there is one owner, so who changed a row is always the owner and no created-by column is kept (ADR-0007). Change Log, Instrument Change and Source Snapshot are append-only or written once and carry their own time column.",
            "- **Multi-language:** not applicable: English only (HO-FE-04).",
            "- **Validity rules:** every attribute has its rule in the dictionary's CHECK column (format, range, allowed values).",
            ""]
    out += pass2_rules(T, E)
    return out


def rule_entities(obj, names):
    found = []
    objects = re.findall(r"CREATE (?:TRIGGER|UNIQUE INDEX|INDEX|VIEW) (?:IF NOT EXISTS )?(\w+)", P("design/db/schema.sql").read_text(encoding="utf-8"))
    toks = []
    for tok in re.split(r"[ ,]+", obj):
        if "*" in tok:  # a wildcard names several objects: expand it against the schema
            rx = re.compile("^" + re.escape(tok).replace(r"\*", r"\w*") + "$")
            toks += [o for o in objects if rx.match(o)]
        else:
            toks.append(tok)
    for tok in toks:
        m = re.match(r"(?:tr|ck|uq|pk|ix|v|fk)_(\w+)", tok)
        if not m:
            continue
        rest = m.group(1)
        best = max((n for n in names if rest == n or rest.startswith(n + "_")), key=len, default=None)
        if best and best not in found:
            found.append(best)
    return found


# Rules whose database object names no table: the entity their value or transaction belongs to (conceptual §12.6).
RULE_OWNER = {
    "R-MONEY": "every entity with an amount attribute (a domain rule, §8)", "R-PERCENT": "every entity with a percent attribute (a domain rule, §8)",
    "R-DATE": "every entity with a date, month or instant attribute (a domain rule, §8)", "R-ENUM": "every entity with a code attribute (a domain rule, §8)",
    "R-TEXT": "every entity with a text attribute (a domain rule, §8)", "R-IDEMP": "Feedback Outbox",
    "C-GROSS": "Monthly Payment", "C-SCHED": "Monthly Payment (with Holding and Bond Instrument facts)", "C-STATUS": "Holding",
    "C-GOAL": "Goal", "C-TOTALS": "none stored: read-time totals over Holding and Monthly Payment", "C-CREDITDAY": "Holding (with Bond Instrument facts)",
    "X-MERGE": "Bond Instrument aggregate (with Issuer Company)", "X-CLEAN": "Bond Instrument aggregate (with Issuer Company)", "R-KEPT": "Bond Instrument aggregate (with Issuer Company)", "X-COPY": "the database file (start of the engine)", "X-MIDNIGHT": "Job Run", "X-REMOVE": "Bond Position aggregate", "X-RISK": "Watchlist Entry", "X-MOVE": "Bond Position aggregate",
}


def pass2_rules(T, E):
    import csv
    names = [t for t, _, _ in T]
    rules = list(csv.DictReader(P("design/db/coverage/business-rules.csv").open(encoding="utf-8")))
    cat = json.loads(P("design/backend/async-jobs/async-catalog.json").read_text(encoding="utf-8"))
    out = ["## 9. Invariants (pass 2)", "",
           f"The {len(rules)} business rules of the locked database design (`design/db/coverage/business-rules.csv`) are the invariants. Each is a plain, testable statement with its own tests; it belongs to the entity whose database object enforces it (two or more entities = the relationship between them).", "",
           "| Rule | Invariant | Belongs to | Enforced in | Database object | Tests | Source |", "|---|---|---|---|---|---|---|"]
    for r in rules:
        ents = rule_entities(r["database_object"], names)
        owner = RULE_OWNER.get(r["rule_id"]) or (" + ".join(title(e) for e in ents) if ents else "")
        assert owner, f"rule {r['rule_id']} has no owner"
        out.append(f"| {r['rule_id']} | {r['statement']} | {owner} | {r['enforcement_point']} | `{r['database_object']}` | {r['test_ids'] or '—'} | {r['source_requirements']} |")
    both = sum(1 for r in rules if "both" in r["enforcement_point"] or "+" in r["enforcement_point"])
    import yaml
    spec = yaml.safe_load(P("contracts/openapi.yaml").read_text(encoding="utf-8"))
    opers = [o for v in spec["paths"].values() for o in v.values() if isinstance(o, dict) and "operationId" in o]
    cited = sum(1 for o in opers if re.search(r"\bB\d{1,2}\b|DBC-\d+", str(o)))
    out += ["",
            f"- **Layers:** {both} rules are enforced in both the engine's service layer and the database; the others in one place (the database for {sum(1 for r in rules if r['enforcement_point'].startswith('database'))}, the engine for {sum(1 for r in rules if r['enforcement_point'] == 'service (engine)')}). The contract cites the rule it upholds (a B rule or a DBC requirement) on {cited} of its {len(opers)} operations. Both are open points of this model, not yet closed.",
            "",
            "## 10. Domain events (pass 2)", "",
            "There is no message broker. An event is an in-process callback registered with `tx.on_commit`: it runs only after the write is committed and is dropped on a rollback (`design/backend/layers/layers-detail.json` S3-L2-4.12). The one durable outbound queue is `feedback_outbox`, written in the same transaction (S3-L2-4.13). The app sends no analytics.", "",
            "| Event (job) | Fires when | Payload (job input, JSON Schema) | Consumer | Version |", "|---|---|---|---|---|"]
    for j in cat["jobs"]:
        props = ", ".join(k for k in j["input"].get("properties", {}) if k != "schemaVersion")
        ver = j["input"]["properties"].get("schemaVersion", {}).get("const", "—")
        out.append(f"| {j['job']} | {j['producer']} | {props or '—'} | {j['consumer']} | schemaVersion {ver} |")
    out += ["",
            "Every payload is a closed JSON Schema (`additionalProperties: false`) with `schemaVersion` 1, so a payload with an unknown field is refused. The back-end design does not yet write the rule for adding a field (which version change it needs).",
            "",
            "## 11. Boundaries (pass 2)", "",
            "- **A new feature checks the model first.** Before a feature spec goes to the contract, it is checked for an entity not in this model or a changed context or ownership; if so, this model (and the database design) is changed by change request and approved again before the spec continues. A spec that names an entity without a context and ownership decision is returned.",
            "- **Tenancy:** not applicable: one owner on one phone; no entity is shared between tenants.",
            "",
            "## 12. Retention and delete style (pass 2)", "",
            "| Entity | Delete style | Retention | End of retention | Children on delete |", "|---|---|---|---|---|"]
    for t, _, _ in T:
        e = E[t]
        out.append(f"| {title(t)} | {e['deletion_type']} | {e['retention']} | {e['end_of_retention_action']} | {e['children_on_delete']} |")
    out += ["",
            "Personal data (`design/db/governance/retention-and-erasure.md`): the e-mail address is kept until the owner clears it or uninstalls the app; switching e-mail alerts off only stops the sending (consent withdrawn), it does not delete the address. A feedback message is deleted from the database after a successful send. The owner erases everything else by removing records or uninstalling the app (inputs §9).",
            "",
            "## 13. Change log", "",
            "| Version | Date | Change | Change request |", "|---|---|---|---|",
            "| 0.1.0 | 2026-12-18 | pass 1 created from the locked database design (§1–§6) | — (new document) |",
            "| 0.1.1 | 2026-12-18 | ownership per aggregate; SEBI in the data sources (audit round 1) | — (before the pass 1 lock) |",
            "| 0.2.0 | 2026-12-18 | pass 1 locked; pass 2 §7 entity details, §8 attributes | — (pass 2 addition; §1–§6 unchanged) |",
            "| 0.3.0 | 2026-12-18 | pass 2 §9 invariants, §10 events, §11 boundaries, §12 retention and delete style, §13 change log | — (pass 2 addition; §1–§6 unchanged) |",
            "| 0.3.1 | 2026-12-18 | §12: the e-mail address is kept until cleared or uninstall; alerts off only stops sending (audit round 1) | — (pass 2 wording) |",
            "| 0.3.3 | 2026-12-26 | §5 names all 17 data websites; §7 has their number and the limit of raw replies | CR-034 |",
            "",
            "A change to §1–§6 needs a change request and a new pass 1 lock record; a database change request that changes the generated sections is named here.",
            ""]
    return out


def check_diagram(text, names):
    errs = []
    for block in re.findall(r"```mermaid\n(.*?)```", text, re.S):
        if block.count("{") != block.count("}"): errs.append("unbalanced braces in a Mermaid block")
        if block.startswith("classDiagram"):
            declared = set(re.findall(r"class (\w+) \{", block))
            if declared != set(names): errs.append(f"class diagram entities differ from the tables: {sorted(set(names) ^ declared)}")
            for a, b in re.findall(r"^  (\w+) \"[^\"]+\" -- \"[^\"]+\" (\w+) : \w+$", block, re.M):
                if a not in declared or b not in declared: errs.append(f"relationship {a} -- {b} names an undeclared class")
    return errs


def main():
    text, names, FK = build()
    errs = check_diagram(text, names)
    old = P(OUT).read_text(encoding="utf-8") if P(OUT).exists() else None
    for e in errs:
        print("ERROR", e)
    if "--check" in sys.argv:
        print("domain model:", "stale" if text != old else "current", f"· {len(names)} entities · {len(FK)} relationships · {len(errs)} error(s)")
        sys.exit(1 if text != old or errs else 0)
    P(OUT).write_text(text, encoding="utf-8")
    print("domain model written", f"· {len(names)} entities · {len(FK)} relationships · {len(errs)} error(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
