"""G-017: a new work tree holds the number of its issue in the name of its folder, and so does a new branch made with it.
git has no hook for a work tree without a branch. The rule for a name stands once, in config/scripts/issue_number.py;
it is read only for such a command, because the pipeline takes the guards of the base without the other files.
It also gives the sign that git does not give (#799): when the folder of core.hooksPath is missing, git runs no hook and
says nothing, so a commit, a push and a merge wait until the lock is there again."""

import importlib.util
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g_005_git_flow as flow  # noqa: E402

GUARD = "G-017"
COVERS = ["AGENTS.md Q1 (the Developer 2027-01-02, #773)"]
ALTERNATIVE = (
    "git worktree add -b 773-issue-number-lock tmp/wt/773-issue-number-lock origin/feat, with the number of your own approved issue "
    "at the begin of both names, written out; a branch that exists already keeps its name"
)
RULES = Path(__file__).resolve().parents[2] / "config/scripts/issue_number.py"


def names(words: list[str]) -> tuple[str, list[str]]:
    """The folder and the new branches of the words after 'git worktree add'."""
    plain, branches, rest = [], [], iter(words)
    for word in rest:
        if word == "--":
            plain += list(rest)
        elif word.startswith("--"):
            if word == "--reason":
                next(rest, "")
        elif word.startswith("-") and len(word) > 1:
            at = min((word.find(letter) for letter in "bB" if letter in word), default=0)
            if at:
                branches.append(word[at + 1:] or next(rest, ""))
        else:
            plain.append(word)
    return (plain or [""])[0], branches


def load():
    spec = importlib.util.spec_from_file_location("issue_number", RULES)
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    return rules


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] != "command":
        return []
    out = []
    for a in map(flow.bare, ev["argvs"]):
        if os.path.basename(a[0]) != "git":
            continue
        if a[1:2] and a[1] in ("commit", "push", "merge") and (gap := load().folder_gap(root)):
            out.append(gap)
        if a[1:3] != ["worktree", "add"]:
            continue
        rules = load()
        folder, branches = names(a[3:])
        if not rules.name_numbers(os.path.basename(folder.rstrip("/"))):
            out.append(f"the folder of the new work tree ({folder or 'none'}) does not begin with an issue number")
        out += [f"the branch {name} does not begin with an issue number" for name in branches if not (rules.is_free(name) or rules.name_numbers(name))]
    return out
