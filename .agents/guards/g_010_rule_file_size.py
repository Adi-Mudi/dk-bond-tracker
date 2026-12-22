"""G-010: the rule file every agent reads stays short: AGENTS.md at most 200 lines."""

from pathlib import Path

GUARD = "G-010"
COVERS = ["agents checklist 07 3.6"]
ALTERNATIVE = "move detail into docs/ or a skill and keep a one-line pointer in AGENTS.md"
LIMIT = 200


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] == "write" and Path(ev["path"]).name == "AGENTS.md" and "content" in ev:
        n = len(ev["content"].splitlines())
    elif ev["kind"] == "change" and "AGENTS.md" in ev["paths"] and (root / "AGENTS.md").exists():
        n = len((root / "AGENTS.md").read_text(encoding="utf-8").splitlines())
    else:
        return []
    return [f"AGENTS.md has {n} lines, more than {LIMIT}"] if n > LIMIT else []
