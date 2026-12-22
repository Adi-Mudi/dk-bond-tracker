"""G-005: the git flow — no push to main, dev or feat (pull requests only), no tags or releases by an agent,
no branch deletion on GitHub (AGENTS.md rule 3, versioning rules: tags only by release.yml)."""

import os
import re
from pathlib import Path

GUARD = "G-005"
COVERS = ["AGENTS.md rule 3", "AGENTS.md Versioning"]
ALTERNATIVE = "push the work branch (contract-upgrade) and open a pull request into feat; release.yml makes every tag"
PROTECTED = re.compile(r"^(refs/heads/)?(main|dev|feat)$")


def check(ev: dict, root: Path) -> list[str]:
    out = []
    if ev["kind"] == "push":
        for ref in ev["refs"]:
            if len(ref) < 4:
                continue
            local_ref, local_sha, remote_ref = ref[0], ref[1], ref[2]
            if set(local_sha) == {"0"}:
                out.append(f"deleting {remote_ref} on the server")
            elif remote_ref.startswith("refs/tags/"):
                out.append(f"pushing the tag {remote_ref[10:]}")
            elif PROTECTED.match(remote_ref):
                out.append(f"pushing straight to {remote_ref.removeprefix('refs/heads/')}")
        return out
    if ev["kind"] != "command":
        return []
    for a in ev["argvs"]:
        name, rest = os.path.basename(a[0]), a[1:]
        if name == "git" and rest[:1] == ["push"]:
            args = [x for x in rest[1:] if not x.startswith("-")]
            if any(o in rest for o in ("--tags", "--follow-tags", "--mirror", "--all", "--delete", "-d")):
                out.append("git push of tags, every branch or a deletion")
            for spec in args[1:]:
                dest = spec.split(":", 1)[-1].lstrip("+")
                if spec.startswith(":") or PROTECTED.match(dest) or dest.startswith("refs/tags/") or re.fullmatch(r"v?\d+\.\d+\.\d+.*", dest):
                    out.append(f"git push to {spec}")
        elif name == "git" and rest[:1] == ["tag"] and [x for x in rest[1:] if x not in ("-l", "--list", "-n") and not x.startswith("--contains") and not x.startswith("--sort") and not x.startswith("--points-at")] and not (len(rest) > 1 and rest[1] in ("-l", "--list", "-v", "--verify")):
            out.append("git tag: release.yml makes every tag")
        elif name == "gh" and rest[:1] == ["release"] and rest[1:2] and rest[1] in ("create", "edit", "upload", "delete"):
            out.append(f"gh release {rest[1]}: releases are made by the workflows")
    return out
