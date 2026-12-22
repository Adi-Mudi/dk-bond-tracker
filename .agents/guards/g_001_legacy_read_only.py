"""G-001: legacy/ is read only — the old app is reference, never edited, staged or deleted (AGENTS.md rule 9)."""

from pathlib import Path

GUARD = "G-001"
COVERS = ["AGENTS.md rule 9"]
ALTERNATIVE = "read legacy/ only; put new code in apps/ and new records in docs/ or design/"
PREFIX = "legacy/"


def rel(p: str, root: Path) -> str | None:
    q = Path(p).expanduser()
    try:
        return q.resolve().relative_to(root.resolve()).as_posix() if q.is_absolute() else (None if p.startswith("../") else q.as_posix().removeprefix("./"))
    except ValueError:
        return None


def check(ev: dict, root: Path) -> list[str]:
    hits = []
    if ev["kind"] == "write":
        hits = [ev["path"]]
    elif ev["kind"] == "command":
        hits = ev["writes"]
    elif ev["kind"] == "change":
        hits = ev["paths"] + ev["deleted"]
    return [f"{h} is in legacy/, which is read only" for h in hits if (r := rel(h, root)) and (r + "/").startswith(PREFIX)]
