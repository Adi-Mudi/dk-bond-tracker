#!/usr/bin/env python3
"""Check the user docs (requirements checklist 02 documentation, User Docs part; plan: docs/planning/user-docs-plan.json).

Every article in docs/user/{tutorials,how-to,reference,explanation}/*.json:
  * starts with the header table: Type (= its folder's type), App version (X.Y.Z), Owner, Last checked (YYYY-MM-DD);
    tutorials and how-to also carry "Steps tested on" (X.Y.Z);
  * a how-to title starts with "How to" (task pages, never feature pages);
  * every image has alt text, and a screenshot file name carries the app version (-vX.Y.Z.png);
  * uses no deprecated glossary term (docs/planning/glossary.json: code-style names such as BondMaster, and plain words such as
    Refresh and Feed in any case; Bond, Payment and Hold stay allowed as everyday words) and no share/export action wording.
The plan itself (docs/planning/user-docs-plan.json) must name the owner and the four folders. No article yet is valid: articles are
written per release, as features ship.

Usage: python3 -B docs/reviews/requirements/check_user_docs.py
"""
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt

ROOT = pathlib.Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs/user"
TYPES = {"tutorials": "tutorial", "how-to": "how-to", "reference": "reference", "explanation": "explanation"}
SHARE = re.compile(r"\b(share|export|send)\b[^.\n]{0,40}\b(data|bond|bonds|ledger|payment|payments|portfolio|file|CSV|PDF)\b", re.I)
NEGATION = re.compile(r"\b(never|no|not|nothing|cannot|without)\b", re.I)


EVERYDAY = {"Bond", "Payment", "Hold"}  # retired only as old data-model names or workflow verbs; as everyday words they stay (Save payment, hold to confirm)


def deprecated_terms():
    """Deprecated glossary terms an article must not use: code-style names, and plain words except EVERYDAY."""
    out = []
    for r in rt.rows(ROOT / "docs/planning/glossary.json"):
        if r["Status"] == "deprecated" and r["Term"] not in EVERYDAY and " " not in r["Term"]:
            out.append(r["Term"])
    return out


def header(text):
    rows = dict(re.findall(r"^\| ([A-Za-z ]+) \| (.+?) \|$", text[:1500], re.M))
    return {k.strip(): v.strip() for k, v in rows.items()}


def main():
    errs = []
    plan = ROOT / "docs/planning/user-docs-plan.json"
    if not plan.exists():
        errs.append("docs/planning/user-docs-plan.json (the docs plan) is missing")
    else:
        p = rt.text(plan)
        if "| Owner |" not in p:
            errs.append("docs plan: no named owner")
        for folder in TYPES:
            if f"`{folder}/`" not in p:
                errs.append(f"docs plan: folder {folder}/ not described")
    banned = deprecated_terms()
    n = 0
    for folder, kind in TYPES.items():
        for f in sorted((DOCS / folder).glob("*.json")):
            n += 1
            rel = f.relative_to(ROOT)
            t = rt.text(f)
            h = header(t)
            if h.get("Type") != kind:
                errs.append(f"{rel}: Type must be '{kind}' (its folder), found {h.get('Type')!r}")
            if not re.fullmatch(r"\d+\.\d+\.\d+", h.get("App version", "")):
                errs.append(f"{rel}: App version X.Y.Z missing")
            if kind in ("tutorial", "how-to") and not re.fullmatch(r"\d+\.\d+\.\d+", h.get("Steps tested on", "")):
                errs.append(f"{rel}: Steps tested on X.Y.Z missing (every procedure is run on the release build)")
            if not h.get("Owner"):
                errs.append(f"{rel}: Owner missing")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", h.get("Last checked", "")):
                errs.append(f"{rel}: Last checked YYYY-MM-DD missing")
            title = next((l[2:].strip() for l in t.splitlines() if l.startswith("# ")), "")
            if kind == "how-to" and not title.startswith("How to"):
                errs.append(f"{rel}: a how-to title starts with 'How to' (task, not feature): {title!r}")
            for alt, src in re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", t):
                if not alt.strip():
                    errs.append(f"{rel}: image {src} has no alt text")
                if src.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and not re.search(r"-v\d+\.\d+\.\d+\.\w+$", src):
                    errs.append(f"{rel}: screenshot {src} has no app version in its name (-vX.Y.Z)")
            for b in banned:
                flags = 0 if re.fullmatch(r"[A-Z][a-z]+(?:[A-Z][a-z]+)+", b) else re.I  # plain words in any case
                if re.search(r"(?<![\w-])" + re.escape(b) + r"(?![\w-])", t, flags):
                    errs.append(f"{rel}: deprecated term {b!r} (use the glossary replacement)")
            for line in t.splitlines():
                if SHARE.search(line) and not NEGATION.search(line):
                    errs.append(f"{rel}: describes a share/export/send action (nothing is ever shared, FE-S-06): {line.strip()[:80]}")
    for e in errs:
        print("ERROR", e)
    print(f"user docs: {n} article(s) · {len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
