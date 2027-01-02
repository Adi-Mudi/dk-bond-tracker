"""G-014: a small edit of a long JSON record does not rewrite the whole file: AM-004, a status record was written
back with json.dump and its diff grew to 4,779 lines, hiding the real change."""

import re
from pathlib import Path

GUARD = "G-014"
COVERS = ["AM-004"]
ALTERNATIVE = "edit the lines that change (sed or a text replace) and keep the file's own layout; a planned re-layout says 'Approved-change:' in the commit"
MIN_LINES, SHARE = 300, 0.8


def check(ev: dict, root: Path) -> list[str]:
    msg = ev.get("message", "")
    if ev["kind"] != "change" or not msg or re.search(r"^Approved-change: \S", msg, re.M):
        return []
    out = []
    for p in {p for p in ev["paths"] if p.endswith(".json")}:
        f = root / p
        if not f.exists():
            continue
        n = len(f.read_text(encoding="utf-8", errors="replace").splitlines())
        added = sum(1 for q, _ in ev["added"] if q == p)
        if n >= MIN_LINES and added >= SHARE * n and ev.get("new_files") is not None and p not in ev["new_files"]:
            out.append(f"{p}: {added} of its {n} lines rewritten")
    return out
