"""G-009: added lines hold no hidden Unicode (bidirectional controls, zero-width characters) and no secret."""

import re
from pathlib import Path

GUARD = "G-009"
COVERS = ["AGENTS.md rule 1", "agents checklist 09 2.11"]
ALTERNATIVE = "remove the hidden character or the secret; secrets live only in the GitHub environment android-release"
HIDDEN = re.compile("[\u202a-\u202e\u2066-\u2069\u200b-\u200d\u2060\ufeff]")
SECRET = re.compile("|".join([
    r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    r"\bgithub_pat_[A-Za-z0-9_]{40,}",
    r"\bsk-ant-[A-Za-z0-9_-]{20,}",
    r"\bsk-[A-Za-z0-9]{40,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\bAIza[0-9A-Za-z_-]{35}\b",
    r"\bxox[baprs]-[A-Za-z0-9-]{10,}",
]))


def check(ev: dict, root: Path) -> list[str]:
    out = []
    if ev["kind"] == "change":
        lines = ev["added"]
    elif ev["kind"] == "write":
        lines = [(ev["path"], l) for l in ev.get("content", "").splitlines()]
    else:
        return []
    for path, line in lines:
        if HIDDEN.search(line):
            out.append(f"{path}: hidden character U+{ord(HIDDEN.search(line).group()):04X}")
        if SECRET.search(line):
            out.append(f"{path}: a line that looks like a key or token")
    return out
