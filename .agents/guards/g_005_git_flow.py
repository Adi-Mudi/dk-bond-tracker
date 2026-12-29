"""G-005: the git flow — no push to main, dev or feat (pull requests only), no tags or releases by an agent
(AGENTS.md rule 3, versioning rules: tags only by release.yml). A branch on GitHub is deleted only when all its work
is in feat (the Developer, 2026-12-29): one plainly named branch per push, and GitHub is asked for both commits.
What cannot be checked stays forbidden."""

import os
import re
import signal
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run  # noqa: E402

GUARD = "G-005"
COVERS = ["AGENTS.md rule 3", "AGENTS.md Versioning"]
ALTERNATIVE = (
    "push the work branch and open a pull request into feat; release.yml makes every tag; "
    "a branch may be deleted on GitHub only when all its work is already in feat: one branch per push, "
    "alone on its line and plainly named, 'git push origin --delete NAME' or 'git push origin :NAME' (after 'git fetch origin')"
)
PROTECTED = re.compile(r"^(refs/heads/)?(main|dev|feat)$")
VERSION_TAG = re.compile(r"v?\d+\.\d+\.\d+.*")

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
NOT_A_BRANCH = ("refs/", "heads/", "tags/", "remotes/")   # git would read these as another ref than the one asked for
SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
# the whole line: an absolute 'cd' may stand before it, '2>&1' after it, nothing else
DELETE_LINE = re.compile(
    r"\s*(?:cd +(?P<folder>/[A-Za-z0-9._/-]*|'/[^'\n]*'|\"/[^\"\n$`\\!]*\") *&& *)?git +push(?P<words>(?: +[A-Za-z0-9._/:-]+)+)(?: +2>&1)?\s*"
)
DELETE_OPTION = re.compile(r"--de.*|--pru.*|-[A-Za-z]*d[A-Za-z]*")   # git also takes '--del' and '-qd'
SHELL_WORDS = {"do", "then", "else", "elif", "if", "while", "until", "!", "{"}   # a command may follow them on the same line
ANSWER_WITHIN = 12   # seconds for GitHub; the whole check of a command has 30


def git(where: Path, *args: str) -> tuple[int, str]:
    """git without questions, replaced commits or late downloads; code -1 when it does not answer in time."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1", "GIT_GRAFT_FILE": os.devnull}
    with subprocess.Popen(["git", "-C", str(where), *args], env=env, text=True, start_new_session=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
        try:
            out = p.communicate(timeout=ANSWER_WITHIN)[0]
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)   # also the ssh that git started
            return -1, ""
        return p.returncode, out


def why_not_delete(remote: str, name: str, where: Path, seen: str | None = None) -> str:
    """Why this branch must stay on GitHub; "" when all its work is in feat. `seen`: its commit in the push itself."""
    if remote != "origin":
        return "only a branch of origin can be checked"
    if not NAME.fullmatch(name) or name.startswith(NOT_A_BRANCH) or name == "HEAD" or git(where, "check-ref-format", f"refs/heads/{name}")[0]:
        return "the name is not one plain branch name"
    if PROTECTED.match(name) or VERSION_TAG.fullmatch(name):
        return "main, dev, feat and tags are never deleted"
    code, urls = git(where, "remote", "get-url", "--push", "--all", remote)
    if code or len(urls.splitlines()) != 1:
        return "origin has not exactly one address to push to"
    code, answer = git(where, "ls-remote", "--", urls.strip(), "refs/heads/feat", f"refs/heads/{name}", f"refs/tags/{name}")
    if code:
        return "GitHub did not answer, so nothing could be checked"
    now = {ref: sha for sha, _, ref in (line.partition("\t") for line in answer.splitlines())}
    if f"refs/tags/{name}" in now:
        return "a tag has the same name"
    feat, branch = now.get("refs/heads/feat", ""), now.get(f"refs/heads/{name}", "")
    if not SHA.fullmatch(feat) or not SHA.fullmatch(branch):
        return "GitHub does not have both this branch and feat"
    if seen is not None and seen != branch:
        return "the branch moved on GitHub during the push"
    for sha, what in ((branch, "the branch"), (feat, "feat")):
        if git(where, "cat-file", "-e", f"{sha}^{{commit}}")[0]:
            return f"the newest commit of {what} on GitHub is not known here: run 'git fetch origin' first"
    code, _ = git(where, "merge-base", "--is-ancestor", branch, feat)
    return {0: "", 1: "it has work that is not in feat"}.get(code, "git could not compare it with feat")


def same_repository(a: Path, b: Path) -> bool:
    found = [git(p, "rev-parse", "--path-format=absolute", "--git-common-dir") for p in (a, b)]
    return found[0] == found[1] and found[0][0] == 0 and bool(found[0][1].strip())


def why_not_command(text: str, root: Path) -> str:
    """The same question for a shell line: only a line that is this one deletion, nothing else, can be read safely."""
    line = DELETE_LINE.fullmatch(text)
    words = [w for w in line["words"].split() if w not in ("-q", "--quiet")] if line else []
    if len(words) == 3 and words.count("--delete") + words.count("-d") == 1 and words[-1] not in ("--delete", "-d"):
        remote, name = (w for w in words if w not in ("--delete", "-d"))
    elif len(words) == 2 and words[1].startswith(":"):
        remote, name = words[0], words[1][1:]
    else:
        return "the line is not one plain deletion of one branch"
    where = Path(line["folder"].strip("'\"")) if line["folder"] else Path.cwd()
    if not same_repository(where, root):
        return "the folder does not belong to this project"
    return why_not_delete(remote, name.removeprefix("refs/heads/"), where)


def bare(argv: list[str]) -> list[str]:
    """'do git -C x push …' → 'git push …': a loop or a condition hides no command."""
    i = 0
    while i < len(argv) - 1 and argv[i] in SHELL_WORDS:
        i += 1
    return run.git_argv(argv[i:]) if i and os.path.basename(argv[i]) == "git" else argv[i:]


def is_deletion(rest: list[str]) -> bool:
    return any(DELETE_OPTION.fullmatch(x) if x.startswith("-") else x.lstrip("+").startswith(":") for x in rest[1:])


def check(ev: dict, root: Path) -> list[str]:
    out = []
    if ev["kind"] == "push":
        for ref in ev["refs"]:
            if len(ref) < 4:
                continue
            local_ref, local_sha, remote_ref = ref[0], ref[1], ref[2]
            if set(local_sha) == {"0"}:
                if len(ev["refs"]) != 1:
                    why = "a deletion stands alone in its push"
                elif not remote_ref.startswith("refs/heads/"):
                    why = "main, dev, feat and tags are never deleted"
                else:
                    why = why_not_delete(ev["remote"], remote_ref.removeprefix("refs/heads/"), root, ref[3])
                if why:
                    out.append(f"deleting {remote_ref} on the server: {why}")
            elif remote_ref.startswith("refs/tags/"):
                out.append(f"pushing the tag {remote_ref[10:]}")
            elif PROTECTED.match(remote_ref):
                out.append(f"pushing straight to {remote_ref.removeprefix('refs/heads/')}")
        return out
    if ev["kind"] != "command":
        return []
    for a in map(bare, ev["argvs"]):
        name, rest = os.path.basename(a[0]), a[1:]
        if name == "git" and rest[:1] == ["push"]:
            if is_deletion(rest):
                why = why_not_command(ev["command"], root)
                if not why:
                    continue
                out.append(f"git push that deletes on the server: {why}")
            args = [x for x in rest[1:] if not x.startswith("-")]
            if any(o in rest for o in ("--tags", "--follow-tags", "--mirror", "--all")):
                out.append("git push of tags or every branch")
            for spec in args[1:]:
                dest = spec.split(":", 1)[-1].lstrip("+")
                if spec.startswith(":") or PROTECTED.match(dest) or dest.startswith("refs/tags/") or VERSION_TAG.fullmatch(dest):
                    out.append(f"git push to {spec}")
        elif name == "git" and rest[:1] == ["tag"] and [x for x in rest[1:] if x not in ("-l", "--list", "-n") and not x.startswith("--contains") and not x.startswith("--sort") and not x.startswith("--points-at")] and not (len(rest) > 1 and rest[1] in ("-l", "--list", "-v", "--verify")):
            out.append("git tag: release.yml makes every tag")
        elif name == "gh" and rest[:1] == ["release"] and rest[1:2] and rest[1] in ("create", "edit", "upload", "delete"):
            out.append(f"gh release {rest[1]}: releases are made by the workflows")
    return out
