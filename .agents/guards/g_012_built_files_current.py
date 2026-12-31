"""G-012: a change to the database design or the requirements leaves no built record stale: the generators'
own --check runs (AM-002: design/db/verification/config-audit.json was pushed stale)."""

import subprocess
import sys
from pathlib import Path

GUARD = "G-012"
COVERS = ["AM-002"]
ALTERNATIVE = "run the generator without --check, look at its diff and commit it with the change"
CHECKS = [
    (("design/db/", "db/"), ["tools/db-design/config_audit.py", "--check"]),
    (("design/db/", "db/"), ["tools/db-design/gen_docs.py", "--check"]),
    (("design/db/", "db/", "docs/planning/", "docs/reviews/requirements/"), ["tools/db-design/gen_coverage.py", "--check"]),
    (("docs/planning/", "docs/specs/", "docs/reviews/requirements/", "design/db/coverage/"), ["docs/reviews/requirements/gen_traceability.py", "--check"]),
]
_done: dict = {}


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] != "change":
        return []
    out = []
    for prefixes, cmd in CHECKS:
        if not any(p.startswith(prefixes) for p in ev["paths"] + ev["deleted"]) or not (root / cmd[0]).exists():
            continue
        key = (str(root), tuple(cmd))
        if key not in _done:
            r = subprocess.run([sys.executable, "-B", *cmd], cwd=root, capture_output=True, text=True, timeout=60, check=False)
            _done[key] = r.returncode == 0 and "STALE" not in r.stdout
        if not _done[key]:
            out.append(f"{cmd[0]} --check fails: a built record is stale")
    return out
