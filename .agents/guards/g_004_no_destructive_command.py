"""G-004: destructive commands are refused before they run: wide deletes, history rewrite, skipped hooks,
removing the app or its data from the Developer's phone, emptying the Trash."""

import os
import shlex
import sys
import re
from pathlib import Path

GUARD = "G-004"
COVERS = ["AGENTS.md rule 3"]
ALTERNATIVE = "delete only your own work files under $CLAUDE_JOB_DIR or with a guarded name like \"${A:?}/x\"; never rewrite history, skip hooks or remove the app; ask the Developer when a delete is really needed"
WIDE = {"/", "/*", "~", "~/", "~/*", "$HOME", "${HOME}", "$HOME/", "*", ".", "./", "..", "../", "./*", ".*"}

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run  # noqa: E402

INTERPRETERS = run.INTERPRETERS


def safe_target(t: str, home: str) -> bool:
    if ".." in t.replace("\\", "/").split("/"):
        return False
    if ":?" in t:   # "${A:?}/x" stops when A is empty
        return True
    if t in WIDE or ".local/share/Trash" in t:
        return False
    full = os.path.expanduser(t.replace("$HOME", home).replace("${HOME}", home))
    jobs = os.path.join(home, ".claude", "jobs")
    if t.startswith(("$CLAUDE_JOB_DIR", "${CLAUDE_JOB_DIR}", "$TMPDIR", "${TMPDIR}", "$W", "${W}")):
        return True
    if os.path.isabs(full):
        return full.startswith(jobs + os.sep)
    return not t.startswith("..")


def guard_file(t: str) -> bool:
    t = t.strip("'\"").removeprefix("./")
    return any(t == p or t.startswith(p + "/") or ("/" + p + "/") in t or t.endswith("/" + p) for p in GUARD_PATHS)


GUARD_PATHS = (".agents", ".claude/hooks", ".claude/settings.json", "tools/git-hooks")


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] != "command":
        return []
    out, home = [], ev["home"]
    for a in ev["argvs"]:
        name, rest = os.path.basename(a[0]), a[1:]
        opts = [x for x in rest if x.startswith("-")]
        args = [x for x in rest if not x.startswith("-")]
        if name == "rm" and any(o in ("-r", "-R", "--recursive") or (o.startswith("-") and not o.startswith("--") and ("r" in o or "R" in o)) for o in opts):
            out += [f"rm -r on {t}" for t in args if not safe_target(t, home)]
        elif name == "rm":
            out += [f"rm on {t}" for t in args if t in WIDE or ".local/share/Trash" in t]
        if name in ("chmod", "chown", "chgrp") and any(o in ("-R", "--recursive") or (o.startswith("-") and "R" in o) for o in opts):
            out += [f"{name} -R on {t}" for t in args[1:] if not safe_target(t, home)]
        if name in ("sed", "perl") and any(o.startswith("-i") or o == "--in-place" or (o.startswith("-") and "i" in o[1:]) for o in opts):
            out += [f"{name} -i on {t}, a guard file (edit it with the editor tool, so the change is seen)" for t in args if guard_file(t)]
        if name == "find" and any(x in rest for x in ("-delete", "-exec", "-execdir", "-ok")):
            out += [f"find on {t} deletes or changes guard files" for t in args if guard_file(t)]
        if INTERPRETERS.match(name) and re.search(r"rmtree|unlink|remove|rename|replace|truncate|rmdir|os\.system|subprocess", " ".join(rest)):
            out += [f"a {name} script on {t}, a guard file" for t in run.script_literals(" ".join([a[0], *[shlex.quote(x) for x in rest]])) if guard_file(t.rstrip("*").rstrip("/") or t)]
        if name in ("rm", "mv", "truncate", "shred", "unlink") or (name == "git" and rest[:1] in (["rm"], ["mv"])):
            out += [f"{name} on {t}, a guard file (the guards would stop working)" for t in args if guard_file(t)]
        elif name == "git" and rest:
            sub, more = rest[0], rest[1:]
            if sub == "push" and (any(o.startswith(("--force", "-f")) and not o.startswith("--follow") for o in more if o.startswith("-")) or any(x.startswith("+") for x in more)):
                out.append("git push with force rewrites history")
            if sub in ("commit", "push", "merge", "rebase") and ("--no-verify" in more or (sub == "commit" and "-n" in more)):
                out.append(f"git {sub} --no-verify skips the guards")
            if sub == "reset" and "--hard" in more:
                out.append("git reset --hard throws away work")
            if sub == "clean" and any(o.startswith("-") and "f" in o for o in more):
                out.append("git clean -f deletes untracked files")
            if sub in ("checkout", "restore") and ("." in more or "--" in more and more[-1] in (".", "*")):
                out.append(f"git {sub} . throws away every change")
            if sub == "branch" and any(o in ("-D", "--delete", "-d") for o in more):
                out.append("deleting a branch")
            if sub == "filter-branch" or sub == "filter-repo":
                out.append("history rewrite")
        elif name == "adb":
            words = " ".join(rest)
            serial = rest[rest.index("-s") + 1] if "-s" in rest and rest.index("-s") + 1 < len(rest) else ""
            if "uninstall" in words or ("pm clear" in words and not re.fullmatch(r"emulator-\d+", serial)):
                out.append("removing the app or its data from the phone (pm clear is allowed on an emulator, AGENTS.md Q8)")
            elif any(x in rest for x in ("install", "shell", "push", "pull")) and "-s" not in rest:
                out.append("adb without -s <serial> may reach the wrong phone")
        elif name in ("gio", "trash-empty") and ("--empty" in rest or name == "trash-empty"):
            out.append("emptying the Trash")
        elif name == "gh" and len(rest) >= 2 and rest[1] == "delete" and rest[0] in ("repo", "release", "secret", "variable", "ruleset"):
            out.append(f"gh {rest[0]} delete")
        elif name in ("mkfs", "dd", "shred", "wipefs"):
            out.append(f"{name} destroys data")
        elif name == "find" and "-delete" in rest and not all(safe_target(t, home) for t in args[:1]):
            out.append("find -delete outside the work folder")
    return out
