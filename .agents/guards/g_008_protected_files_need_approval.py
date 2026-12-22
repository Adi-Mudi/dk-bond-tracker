"""G-008: an AI commit that changes the rule files, the agent set-up or the workflows carries the Developer's
approval: a trailer line "Approved-change: <issue, pull request or dated ruling>" (AGENTS.md rule 3)."""

import re
from pathlib import Path

GUARD = "G-008"
COVERS = ["AGENTS.md rule 3"]
ALTERNATIVE = "ask the Developer; after the yes add the line \"Approved-change: <#issue or 'Developer YYYY-MM-DD'>\" to the commit message"
PROTECTED = ("AGENTS.md", "CLAUDE.md", ".agents/", ".claude/", ".github/workflows/")
AI = re.compile(r"^(Co-Authored-By: .*(Claude|Kimi|Gemini|AGY|OpenCode|anthropic)|.*Generated with \[Claude Code\])", re.I | re.M)


def check(ev: dict, root: Path) -> list[str]:
    msg = ev.get("message", "")
    if ev["kind"] != "change" or not msg or not AI.search(msg) or re.search(r"^Approved-change: \S", msg, re.M):
        return []
    return [f"{p} needs the Developer's approval" for p in ev["paths"] + ev["deleted"] if p.startswith(PROTECTED)]
