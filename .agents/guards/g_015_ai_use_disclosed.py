"""G-015: every pull request says which AI tools took part (agents checklist 09, AI build gate 2.19): the line
"AI tools:" of the pull request template is filled in, with "none" when no AI took part."""

import re
from pathlib import Path

GUARD = "G-015"
COVERS = ["agents checklist 09 2.19"]
ALTERNATIVE = "fill in the line 'AI tools:' of the pull request, for example 'AI tools: Claude Code (claude-opus-5-5) builder; Kimi and AGY auditors' or 'AI tools: none'"


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] != "pull_request":
        return []
    body = re.sub(r"<!--.*?-->", "", ev.get("body") or "", flags=re.S)
    m = re.search(r"^AI tools:[ \t]*(\S.*)$", body, re.M)
    return [] if m else ["the pull request does not say which AI tools took part (line 'AI tools:')"]
