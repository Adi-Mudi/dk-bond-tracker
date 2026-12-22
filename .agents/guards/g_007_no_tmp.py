"""G-007: no work files in /tmp: it is a small shared memory disk; a full /tmp lost command output (AM-001)."""

from pathlib import Path

GUARD = "G-007"
COVERS = ["AM-001"]
ALTERNATIVE = "write to $TMPDIR or $CLAUDE_JOB_DIR/tmp (W=$(mktemp -d \"$TMPDIR/t.XXXX\"))"


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] == "write":
        hits = [ev["path"]]
    elif ev["kind"] == "command":
        hits = ev["writes"]
    else:
        return []
    return [f"{h} is in /tmp" for h in hits if h == "/tmp" or h.startswith("/tmp/") or h.startswith("/var/tmp/")]
