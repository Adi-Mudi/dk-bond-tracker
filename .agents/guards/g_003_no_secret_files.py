"""G-003: key files, passwords and tokens are never read, printed, copied or committed (AGENTS.md rule 1).
Limit: a path built inside an inline script (python -c, a here-document) is not seen; the read deny list of the
tool settings and the Developer's review cover it."""

import fnmatch
import os
from pathlib import Path

GUARD = "G-003"
COVERS = ["AGENTS.md rule 1"]
ALTERNATIVE = "the release job alone uses the signing key; ask the Developer to run the command that needs a secret"
NAMES = ["*.jks", "*.keystore", "*.p12", "*.pem", "key.properties", "keystore.properties", ".env", ".env.*", "id_rsa", "id_ed25519*", "*.key", "credentials.json", "hosts.yml", ".netrc", ".npmrc", ".pypirc", ".git-credentials", "shadow", "gshadow"]
ALLOWED = [".env.example", "*.pub"]
PATHS = [".kimi-code/config.toml", "App_development_Key/", ".config/gh/", ".ssh/"]


def secret(p: str, home: str) -> bool:
    p = p.replace("$HOME", home).replace("${HOME}", home)
    name = os.path.basename(p.rstrip("/"))
    if any(fnmatch.fnmatch(name, a) for a in ALLOWED):
        return False
    full = os.path.expanduser(p)
    return any(fnmatch.fnmatch(name, n) for n in NAMES) or any(x in full for x in PATHS)


def check(ev: dict, root: Path) -> list[str]:
    home = ev["home"]
    if ev["kind"] in ("read", "write"):
        hits = [ev["path"]]
    elif ev["kind"] == "command":
        hits = ev["reads"] + ev["writes"]
    elif ev["kind"] == "change":
        hits = ev["paths"]
    else:
        return []
    return [f"{h} is a key, password or token file" for h in hits if secret(h, home)]
