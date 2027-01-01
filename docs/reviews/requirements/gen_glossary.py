#!/usr/bin/env python3
"""Glossary (requirements checklist 02 documentation, Glossary).

docs/planning/glossary.json is the source (edited by hand, one row per term). On every run this tool:
  * derives two columns: Abbreviation (from "ABBR (full form)" in the term, the database glossary's
    abbreviations or the ABBR table below) and Code name (the table or column of design/db/dictionary.json
    whose snake_case name equals the term);
  * sorts the rows alphabetically and checks them (one row per term, status draft / approved / deprecated,
    a deprecated term names its replacement, no definition uses its own term, no blank cell);
  * writes docs/planning/glossary.html, the one alphabetical table people read.

    python3 -B docs/reviews/requirements/gen_glossary.py          # write
    python3 -B docs/reviews/requirements/gen_glossary.py --check  # fail when stale or invalid
"""
import csv, io, re, sys
from pathlib import Path
from html.parser import HTMLParser
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
SRC, OUT = "docs/planning/glossary.json", "docs/planning/glossary.html"
VERSION = "1.5.0+own-values-and-end-dates"
DAY = "2026-12-20"
COLS = ["Term", "Definition", "Aliases", "Abbreviation", "Example", "Source", "Status", "Audience", "Code name", "Replaced by"]
STATUS = {"draft", "approved", "deprecated"}
AUDIENCE = {"user-facing", "internal"}
# Full forms of abbreviation terms whose title does not carry them.
ABBR = {"DB": "database", "DKBT": "DK Bond Tracker", "FAB": "floating action button", "NCD": "non-convertible debenture",
        "PKCE": "Proof Key for Code Exchange", "PSRS": "product / software requirements suite",
        "SLI": "service level indicator", "SLO": "service level objective", "XIRR": "extended internal rate of return"}


class _Text(HTMLParser):
    """The visible text of a page: script and style content left out, in any letter case."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style")
        self.parts.append(" ")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style") and self.skip > 0
        self.parts.append(" ")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def visible_text(page):
    p = _Text()
    p.feed(page)
    p.close()
    return "".join(p.parts)


def board_text():
    out = []
    for f in sorted(P("design/frontend/stitch/confirmed").rglob("*.html")):
        s = f.read_text(encoding="utf-8", errors="ignore")
        out.append(visible_text(s))
    return re.sub(r"\s+", " ", " ".join(out)).lower()


def dictionary_names():
    s = rt.text(P("design/db/dictionary.json"))
    tables, cols, cur = set(), {}, None
    for line in s.splitlines():
        m = re.match(r"^## (\w+)", line)
        if m:
            cur = m.group(1); tables.add(cur); continue
        m = re.match(r"^\| `([a-z_]+)` \|", line)
        if m and cur:
            cols.setdefault(m.group(1), []).append(cur)
    return tables, cols


def snake(term):
    return re.sub(r"[^a-z0-9]+", "_", re.sub(r"\(.*?\)", "", term).lower()).strip("_")


def derive(rows):
    tables, cols = dictionary_names()
    abbr = rt.load(P("design/db/conceptual/glossary.json")).get("abbreviations", {})
    for r in rows:
        t = r["Term"]
        m = re.match(r"^([A-Z][A-Za-z0-9]{1,9}) \((.+)\)$", t)
        a = (f"{m.group(1)} = {m.group(2)}" if m and m.group(1).isupper() else
             f"{t} = {abbr[t]}" if t in abbr and t.isupper() else f"{t} = {ABBR[t]}" if t in ABBR else "—")
        r["Abbreviation"] = a
        sn = snake(t)
        if sn in tables:
            r["Code name"] = f"table {sn}"
        elif sn in cols:
            r["Code name"] = "column " + ", ".join(f"{tb}.{sn}" for tb in sorted(set(cols[sn])))
        else:
            r["Code name"] = "—"
    return rows


def validate(rows):
    errs, terms = [], [r["Term"] for r in rows]
    low = [t.lower() for t in terms]
    if len(low) != len(set(low)):
        errs.append("a term is listed twice: " + ", ".join(sorted({t for t in low if low.count(t) > 1})))
    known = set(terms)
    for r in rows:
        t = r["Term"]
        if r["Status"] not in STATUS: errs.append(f"{t}: status {r['Status']!r}")
        if r["Audience"] not in AUDIENCE: errs.append(f"{t}: audience {r['Audience']!r}")
        if re.fullmatch(r"[A-Z]{2,6}", t) and r["Abbreviation"] == "—" and t not in ("REAL", "MINOR"):
            errs.append(f"{t}: abbreviation without its full form")
        if r["Status"] == "deprecated" and r["Replaced by"] not in known: errs.append(f"{t}: deprecated without a known replacement")
        for k in COLS:
            if not r[k].strip(): errs.append(f"{t}: blank {k}")
        core = re.sub(r"\(.*?\)", "", t).strip()
        # a match inside a code token (".staging", "problem+json", "schema_version") is not a self-reference
        if len(core) > 3 and re.search(r"(?<![\w.+/-])" + re.escape(core) + r"(?![\w+/-])", r["Definition"], re.I) and r["Status"] != "deprecated":
            errs.append(f"{t}: the definition uses the term itself (circular)")
    # 4.8 banned synonyms: a deprecated code-style name (two or more capitals, for example BondMaster) must not
    # appear in a living planning document; plain words such as Bond or Payment are too common to lint.
    banned = [r["Term"] for r in rows if r["Status"] == "deprecated" and re.fullmatch(r"[A-Z][a-z]+(?:[A-Z][a-z]+)+", r["Term"])]
    for f in sorted(P("docs/planning").glob("*")):
        # the traceability matrix only copies requirement texts from their sources; those are fixed at the source
        if not (f.suffix == ".html" or f.suffix == ".json" and (f.name == "app-navigation.json" or rt.is_record(rt.load(f)))) or f.name.startswith("glossary") or f.name == "traceability-matrix.json":
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for b in banned:
            if re.search(r"\b" + b + r"\b", txt):
                errs.append(f"docs/planning/{f.name}: uses the deprecated term {b}")
    return errs


def markdown(rows):
    out = ["# Glossary — DK Bond Tracker", "",
           "| | |", "|---|---|",
           f"| Version | {VERSION} · {DAY} |",
           "| Owner | the Developer (domain expert and approver); Claude keeps it current |",
           "| Source | `docs/planning/glossary.json` — edit the rows, then run `python3 -B docs/reviews/requirements/gen_glossary.py`; this file is generated |",
           f"| Terms | {len(rows)} · approved {sum(r['Status'] == 'approved' for r in rows)} · draft {sum(r['Status'] == 'draft' for r in rows)} · deprecated {sum(r['Status'] == 'deprecated' for r in rows)} |",
           "",
           "Rules: a term is added when it first appears; a pull request that renames a term in code, specs or contracts changes this glossary in the same change (the old name stays as deprecated with Replaced by); every 90 days the owner sweeps code names, issues and documents for missing or unused terms; the check refuses a deprecated code-style name (for example BondMaster) in the living planning documents.", "",
           "Status: **approved** = approved by the Developer (PROVISIONAL until the final signature, step 6.2); **draft** = not yet reviewed, do not build from it alone; **deprecated** = replaced, use the term in Replaced by. Audience (kept by hand): user-facing = a word the owner reads on the app's screens; internal = used only in documents and code.", "",
           "| Term | Definition | Aliases | Abbreviation | Example | Status | Audience | Code name | Replaced by | Source |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    esc = lambda s: s.replace("|", "\\|")
    for r in rows:
        out.append("| " + " | ".join(esc(r[k]) for k in ["Term", "Definition", "Aliases", "Abbreviation", "Example", "Status", "Audience", "Code name", "Replaced by", "Source"]) + " |")
    return "\n".join(out) + "\n"


def to_csv(rows):
    b = io.StringIO()
    w = csv.DictWriter(b, COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return b.getvalue()


def main():
    rows = list(rt.rows(P(SRC)))
    assert list(rows[0].keys()) == COLS, list(rows[0].keys())
    rows = sorted(derive(rows), key=lambda r: r["Term"].lower())
    errs = validate(rows)
    targets = {SRC: to_csv(rows), OUT: rt.page({"title": "Glossary", "updatedOn": DAY, "owner": "the Developer", **rt.body_of(markdown(rows), "document")})}
    stale = [p for p, t in targets.items() if (rt.text(P(p)) if P(p).exists() else None) != t]
    for e in errs:
        print("ERROR", e)
    if "--check" in sys.argv:
        print("glossary:", ("stale: " + ", ".join(stale)) if stale else "current", f"· {len(rows)} terms · {len(errs)} error(s)")
        sys.exit(1 if stale or errs else 0)
    for p in stale:
        rt.save(P(p), targets[p])
    print("glossary written:", ", ".join(stale) or "none changed", f"· {len(rows)} terms · {len(errs)} error(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
