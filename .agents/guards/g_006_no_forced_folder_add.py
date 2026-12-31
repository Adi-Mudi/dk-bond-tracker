"""G-006: git add -f takes exact files only, never a folder, a dot or a pattern (ignored files must stay out)."""

import os
from pathlib import Path

GUARD = "G-006"
COVERS = ["staging rule: exact files only (Developer)"]
ALTERNATIVE = "name each file: git add -f docs/specs/FEAT-NNN.json docs/build/x.json"


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] != "command":
        return []
    out = []
    for a in ev["argvs"]:
        if os.path.basename(a[0]) == "git" and a[1:2] == ["add"] and any(o in ("-f", "--force") or (o.startswith("-") and not o.startswith("--") and "f" in o) for o in a[2:]):
            for t in (x for x in a[2:] if not x.startswith("-")):
                if t in (".", "*", ":/") or t.endswith("/") or any(c in t for c in "*?[") or (root / t).is_dir():
                    out.append(f"git add -f {t} adds a whole folder or pattern")
    return out
