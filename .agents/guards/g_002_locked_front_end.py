"""G-002: the locked front-end design (design/frontend/stitch/confirmed/) is never changed by an agent.
Limit: the trailer 'Approved-change:' is written by the committer; the real stop is CODEOWNERS and the Developer's
yes on the pull request."""

import re
from pathlib import Path

GUARD = "G-002"
COVERS = ["front-end design locked (Developer 2026-12-17)"]
ALTERNATIVE = "leave the locked boards as they are; record a difference as a front-end point FE-D-NNN in docs/reviews/fe-design/developer-list.json and build the app to it"
PREFIX = "design/frontend/stitch/confirmed/"


def rel(p: str, root: Path) -> str | None:
    q = Path(p).expanduser()
    try:
        return q.resolve().relative_to(root.resolve()).as_posix() if q.is_absolute() else (None if p.startswith("../") else q.as_posix().removeprefix("./"))
    except ValueError:
        return None


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] == "write":
        hits = [ev["path"]]
    elif ev["kind"] == "command":
        hits = ev["writes"]
    elif ev["kind"] == "change":
        if re.search(r"^Approved-change: \S", ev.get("message", ""), re.M):
            return []
        hits = ev["paths"] + ev["deleted"]
    else:
        return []
    return [f"{h} is part of the locked front-end design" for h in hits if (r := rel(h, root)) and r.startswith(PREFIX)]
