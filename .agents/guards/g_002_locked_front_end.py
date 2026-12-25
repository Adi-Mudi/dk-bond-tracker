"""G-002: a locked front-end design file (design/frontend/stitch/confirmed/) is never changed, deleted or renamed by an agent.
A file is locked from the commit that brings it, so a new design may be added beside the old ones; check_locks.py
asks for it in the lock record. The two lists of designs may only grow at the end: every old entry
stays as it is, and the version never goes down.
Limit: the trailer 'Approved-change:' is written by the committer; the real stop is CODEOWNERS and the Developer's
yes on the pull request."""

import json
import os
import re
import subprocess
from pathlib import Path

GUARD = "G-002"
COVERS = ["front-end design locked (Developer 2026-12-17)"]
ALTERNATIVE = "leave the locked files as they are; add the new design as a new file beside them, list it in a new lock record and record it as a front-end point FE-D-NNN in docs/reviews/fe-design/developer-list.json"
FOLDER = "design/frontend/stitch/confirmed"
LISTS = {f"{FOLDER}/INDEX.json", f"{FOLDER}/STITCH_LOCK_REGISTRY.json"}
MAY_CHANGE = {"version", "updated"}


def rel(p: str, root: Path) -> str | None:
    q = Path(p).expanduser()
    try:
        return q.resolve().relative_to(root.resolve()).as_posix() if q.is_absolute() else os.path.normpath(p)
    except ValueError:
        return None


def locked(path: str, root: Path) -> bool:
    """In the last commit; a pattern, a variable or an unreadable repository counts as locked."""
    if re.search(r"[*?\[{$`]", path):
        return True
    r = subprocess.run(["git", "-C", str(root), "ls-tree", "HEAD", "--", path], capture_output=True, text=True, check=False)
    return r.returncode != 0 or bool(r.stdout.strip())


def later(old: str, new: str) -> bool:
    """A date or a version only goes up; a release comes after its -dev.N, and the words after "+" do not count."""

    def place(text: str) -> tuple[int, ...] | None:
        m = re.match(r"(\d+)[.-](\d+)[.-](\d+)(?:-dev\.(\d+))?(?:\+|$)", text)
        return m and (int(m[1]), int(m[2]), int(m[3]), m[4] is None, int(m[4] or 0))

    before, after = place(str(old)), place(new)
    return bool(before and after and after >= before)


def grown(before: dict, after: dict) -> bool:
    for key, old in before.items():
        new = after.get(key)
        if isinstance(old, list) and isinstance(new, list):
            if new[: len(old)] != old:
                return False
        elif new != old and not (key in MAY_CHANGE and isinstance(new, str) and later(old, new)):
            return False
    return True


def only_grown(texts: dict | None) -> bool:
    try:
        return grown(json.loads(texts["before"]), json.loads(texts["after"]))
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def check(ev: dict, root: Path) -> list[str]:
    inside = lambda p: (r := rel(p, root)) and (r == FOLDER or r.startswith(FOLDER + "/")) and r  # noqa: E731
    if ev["kind"] == "write":
        hits = [r for p in [ev["path"]] if (r := inside(p)) and r not in LISTS and locked(r, root)]
    elif ev["kind"] == "command":
        hits = [r for p in ev["writes"] if (r := inside(p)) and locked(r, root)]
    elif ev["kind"] == "change":
        if re.search(r"^Approved-change: \S", ev.get("message", ""), re.M):
            return []
        changed = [p for p in ev["paths"] if p not in ev.get("new_files", [])]
        hits = [r for p in changed if (r := inside(p)) and not (r in LISTS and only_grown(ev.get("lists", {}).get(p)))]
        hits += [r for p in ev["deleted"] if (r := inside(p))]
    else:
        return []
    return [f"{h} is part of the locked front-end design" for h in hits]
