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
VERSION = "0.1.1+ownership-wording"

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
    ("source_snapshot", "data_source"): ("M:N", "A Source Snapshot is what one Data Source reported for one Bond Instrument in one fetch (resolves the many-to-many).", "0..N : 1..1"),
    ("source_snapshot", "bond_instrument"): ("M:N", "(the other side of the same many-to-many)", "0..N : 1..1"),
    ("source_snapshot", "fetch_run"): ("—", "A Source Snapshot belongs to the Fetch Run that produced it; cleared with it.", "0..N : 1..1"),
}
# Aggregates (conceptual_design.md §12.6): the root owns the lifecycle of its members.
AGGREGATE = {"watchlist_entry": "bond_position", "holding": "bond_position", "monthly_payment": "bond_position",
             "change_log": "bond_position", "instrument_change": "bond_instrument", "source_snapshot": "fetch_run"}
FACTS_FROM_OUTSIDE = {"issuer_company", "bond_instrument", "instrument_change", "source_snapshot"}
EXTERNAL = [
    ("Bond facts on the data websites", "the 11 data websites in `data_source` (the depositories NSDL and CDSL, the regulators RBI and SEBI, the exchanges NSE and BSE, and the rating agencies)", "explicit fetch by the owner (triggerSync); scheduled auto-fetch is coming soon (DBC-H3)", "the app keeps its own merged copy as Bond Instrument; raw replies are kept 1 day as Source Snapshot"),
    ("App releases", "GitHub Releases", "API call by the daily update check (checkUpdates)", "the app keeps only the last check result (Update Check)"),
    ("Google account and Gmail", "Google, under the owner's own account", "OAuth sign-in and Gmail API calls (alert e-mail copy, feedback)", "the app keeps the e-mail address and grant state in App Settings; the mails live in Gmail"),
    ("Google Drive backup file", "Google Drive (appDataFolder)", "held until the backup encryption design (SEC-P7)", "out of scope for version 1"),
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


def title(t):
    return " ".join(w.capitalize() for w in t.split("_"))


def build():
    T, FK, K, D = tables(), foreign_keys(), keys(), definitions()
    names = [t for t, _, _ in T]
    lines = [f"# Domain model — DK Bond Tracker", "",
             "| | |", "|---|---|",
             f"| Version | {VERSION} · 2026-12-18 |",
             "| State | pass 1 (outline) — entities, identifiers, relationships, ownership; pass 2 (attributes, rules, events) follows after the pass 1 lock |",
             "| Owner | the Developer (data owner); Claude keeps it generated and current |",
             "| Reviewers | the Developer as product owner, database designer and back-end lead (one person), with AGY and OpenCode |",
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
    return "\n".join(lines), names, FK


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
