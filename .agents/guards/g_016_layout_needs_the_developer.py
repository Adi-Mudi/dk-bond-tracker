"""G-016: the approved layout of the screens changes only after the Developer's yes (the Developer, 2026-12-28).
A test (*_layout_lock_test.dart) compares every screen with its *_approved_layout.json; this guard keeps both files
and every approved picture (apps/frontend/test/goldens/*.png) from being changed or deleted without the line
"Layout-approved: Developer YYYY-MM-DD <their words>" in the commit message.
A new picture passes: somebody looks at it before its first commit.
Limit: the committer writes the line; the pull request shows it and the Developer merges."""

import re
from pathlib import Path

GUARD = "G-016"
COVERS = ["AM-005"]
ALTERNATIVE = ("put the layout back; or ask the Developer in one plain sentence \"This moves X from A to B\" and only after the yes add the line "
               "\"Layout-approved: Developer YYYY-MM-DD <their words>\"")
LOCKED = re.compile(r"^apps/frontend/test/.*(layout_lock_test\.dart|approved_layout\.json)$")
PICTURE = re.compile(r"^apps/frontend/test/goldens/.+\.png$")
YES = re.compile(r"^Layout-approved: Developer \d{4}-\d{2}-\d{2} \S", re.M)


def check(ev: dict, root: Path) -> list[str]:
    msg = ev.get("message", "")
    if ev["kind"] != "change" or not msg or YES.search(msg):
        return []
    out = [f"{p} holds the approved layout" for p in ev["paths"] + ev["deleted"] if LOCKED.match(p)]
    changed = [p for p in ev["paths"] if p not in ev["new_files"]] + ev["deleted"]
    return out + [f"{p} is an approved picture" for p in changed if PICTURE.match(p)]
