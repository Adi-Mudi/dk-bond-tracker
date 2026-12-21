"""Stops a key or password written into the code (CWE-798). Ruff looks only at names like password, secret and token.

Usage: check_keys.py [FILE...]; without files it reads every code file git knows, except legacy/. A made-up value in a
test carries the words `not a real key` on its line. Not seen: a key shorter than 8 signs or under a name that says
nothing. Push protection of GitHub knows the forms of real keys."""

import re
import subprocess
import sys
from pathlib import Path

KINDS = (".py", ".dart", ".kt", ".kts", ".java", ".sh", ".gradle", ".properties", ".yml", ".yaml")
NAME = (
    r"(?:api|access|private|secret|signing|encryption|client|auth|store)_?(?:key|secret|token|password)"
    r"|password|passwd|secret|token"
)
# the name of a thing about a key, or an address, is no key
ABOUT = r"(?!\w*_?(?:url|uri|name|header|id|file|path|type|label|env|alias)\b)"
RULES = {
    "a key or password as a text": re.compile(
        rf"(?i)\b{ABOUT}\w*(?:{NAME})\w*[\"']?\s*(?::\s*\w+\s*)?(?:=|:|=>)\s*[rbf]?[\"'](?!\w+://)([^\"'\s$]{{8,}})[\"']"
    ),
    "a long mixed text under the name key": re.compile(
        r"(?i)\b(?!\w*(?:idempotency|install|primary|foreign|cache|sort)_?key)\w*key[\"']?\s*(?::\s*\w+\s*)?(?:=|:)\s*[\"'](?=[^\"']*\d)(?=[^\"']*[a-z])[\w+/=-]{16,}[\"']"
    ),
    "a private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "a known form of key": re.compile(r"\b(?:sk_live_|ghp_|github_pat_|AIza|AKIA|xox[abp]-)[\w-]{8,}"),
}
MADE_UP = "not a real key"


def problems(name, text):
    return [
        f"{name}:{number}: {what}"
        for number, line in enumerate(text.splitlines(), 1)
        if MADE_UP not in line
        for what, rule in RULES.items()
        if rule.search(line)
    ]


def main(names):
    if not names:
        listed = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True).stdout
        names = [n for n in listed.split("\0") if n.endswith(KINDS) and not n.startswith("legacy")]
        if not names:
            print("keys: no file was read")
            return 1
    found = [p for n in names if Path(n).is_file() for p in problems(n, Path(n).read_text("utf-8", "replace"))]
    print(*found, f"keys: {len(names)} files, {len(found)} problem(s)", sep="\n")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
