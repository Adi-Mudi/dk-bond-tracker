"""Standards register of the implementation checklists (build plan §12; checklist 01_overview, Roles & standards 5.1-5.9).

Reads every `citation` of tools/workshop-kit/checklists/06_implementation/*.json and writes docs/build/standards-register.json:
one entry per cited standard family, its citation strings, the edition named in them, whether it is a draft,
and the checklist files that cite it. --check exits 1 when the file is stale (so the register always covers
every tab, and every entry is cited by at least one checkpoint)."""
import glob, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "docs", "build", "standards-register.json")
VERSION = "0.1.6+header-fields-raise-the-version"
DRAFT = re.compile(r"draft|SSDF|ENISA", re.I)          # SSDF v1.2 is a public draft (NIST SP 800-218 Rev. 1)
EDITION = re.compile(r"(:\d{4}|\b\d{4}\b|\bv?\d+\.\d+(\.\d+)?\b|Rev\.? ?\d+)")


CLAUSE = re.compile(r"^(§.*|[A-Z]{1,3}\.\d.*|A\.\d.*|\d+\.\d+\.\d+.*|SC|Sec\.?|clause|Annex)$")
VER = re.compile(r"^(v?\d+\.\d+[a-z]?|v\d+|\d{4})$")


def family(c, prev=None):
    """Name of the standard a citation belongs to; a bare clause ("1.4.10", "§3.1") belongs to the one before it."""
    c = re.sub(r"\s*\(.*?\)", "", c).strip()
    if prev and re.match(r"^(\d+\.\d|§|A\.\d|Art\.|Annex|API\d+:|Sec\.|SC )", c):
        return prev
    if re.match(r"^CWE-\d+", c):
        return "MITRE CWE"
    name, edition_seen = [], False
    for tok in c.split():
        if name and CLAUSE.match(tok):
            break
        if name and VER.match(tok):
            if edition_seen:
                break
            edition_seen = True
        name.append(tok)
    return " ".join(name) or c


def build():
    reg = {}
    KEYS = {}                                          # case-insensitive key -> first spelling seen
    for f in sorted(glob.glob(os.path.join(ROOT, "tools", "workshop-kit", "checklists", "06_implementation", "*.json"))):
        if f.endswith("schema.json"):
            continue
        rel = os.path.relpath(f, ROOT)

        def walk(x):
            if isinstance(x, dict):
                if isinstance(x.get("citation"), str):
                    prev = None
                    for part in re.split(r"\s+·\s+", x["citation"]):
                        part = part.strip()
                        if not part:
                            continue
                        prev = family(part, prev)
                        key = KEYS.setdefault(re.sub(r"\s+(open\s+)?format$", "", prev.lower()), prev)
                        e = reg.setdefault(key, {"citations": set(), "cited_by": set()})
                        e["citations"].add(part); e["cited_by"].add(rel)
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(json.load(open(f, encoding="utf-8")))
    entries = []
    for name in sorted(reg):
        e = reg[name]; cits = sorted(e["citations"])
        eds = sorted({m.group(0).lstrip(":") for c in cits for m in EDITION.finditer(c)})
        entries.append({"standard": name, "edition": ", ".join(eds) if eds else "as cited (no edition in the citation)",
                        "draft": bool(any(DRAFT.search(c) for c in cits)), "citations": cits, "cited_by": sorted(e["cited_by"])})
    return {"id": "standards-register", "title": "Every standard that the kit and our documents cite", "version": VERSION, "generated_by": "tools/standards-register/gen_register.py",
            "owner": "Claude (PM, tech lead); reviewed at each release for new editions; drafts re-checked when final",
            "conflict_rule": "a law or the Developer's money rules first, then the locked design, then the checklist",
            "tailoring": "clauses not applied are recorded per checkpoint as n/a with the reason in the step status files (docs/build/step*-checklist-status.json)",
            "entries": entries, "counts": {"standards": len(entries), "drafts": sum(e["draft"] for e in entries)}}


if __name__ == "__main__":
    text = json.dumps(rt.headed(OUT, build()), indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        print("standards register: " + ("current" if cur == text else "STALE — run without --check")); sys.exit(0 if cur == text else 1)
    open(OUT, "w", encoding="utf-8").write(text); d = json.loads(text); print(f"standards register written: {d['counts']}")
