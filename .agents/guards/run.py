#!/usr/bin/env python3
"""The one guard runner (agents checklist 07, Guards & configuration 4.1).

Every layer calls this file, never a single guard: the AI tool adapters (.claude/hooks/), the git hooks
(tools/git-hooks/) and the pipeline (.github/workflows/agent-guards.yml).

  run.py event FILE|-          one event as JSON (the tool adapters)
  run.py staged                the staged change (pre-commit)
  run.py message FILE          the commit message and the staged paths (commit-msg)
  run.py push REMOTE           the refs on stdin, as git gives them to pre-push
  run.py diff BASE             every commit from BASE to HEAD (the pipeline)
  run.py pr FILE               the body of a pull request (the pipeline)
  options: --skip G-NNN        run without one guard (the mutation check of the guard tests)
           --root DIR          the repository to read (default: the current one)

An event is {"kind": "command" | "write" | "read" | "change", ...}. Exit 0 = pass, 1 = block; a crash blocks too.
Guards read only what is given and the repository files; they change nothing and call no model. No network either,
but for one question: before a branch is deleted, G-005 asks GitHub which commits it holds now.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = "1.0.0"
AI_TRAILER = re.compile(r"^(Co-Authored-By: .*(Claude|Kimi|Gemini|AGY|OpenCode|noreply@anthropic\.com)|Generated with \[Claude Code\])", re.I | re.M)
WRAPPERS = {"sudo", "env", "nice", "nohup", "command", "exec", "time", "xargs", "stdbuf"}
ROBOT = "github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com>"   # release.yml signs the version commit with it
VERSION_LINES = {"version", "versionStage", "versionNote", "updatedOn"}


def strip_heredocs(text: str) -> str:
    """The body of a here-document is data (a commit message, a file), not a command."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        ends = re.findall(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?", line)
        i += 1
        for end in ends:
            while i < len(lines) and lines[i].strip() != end:
                i += 1
            i += 1
    return "\n".join(out)


def commands(text: str) -> list[list[str]]:
    """The simple commands of a shell line, each as its words, wrappers and VAR=value prefixes removed."""
    text = strip_heredocs(text)
    inner = re.findall(r"`([^`]*)`", text) + re.findall(r"\$\(([^()]*)\)", text)   # command substitution, also inside quotes
    text = " ; ".join([text.replace("`", " ; "), *inner])
    try:
        lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>")
        lexer.whitespace_split = True
        lexer.commenters = "#"
        words = list(lexer)
    except ValueError:
        words = text.split()
    result, cur = [], []
    for w in words + [";"]:
        if w and set(w) <= set(";&|()\n"):
            if cur:
                result.append(cur)
            cur = []
        else:
            cur.append(w)
    clean = []
    for argv in result:
        while argv and (re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", argv[0]) or argv[0] in WRAPPERS):
            argv = argv[1:]
        if argv and argv[0] == "timeout":
            argv = [a for a in argv[1:] if not a.startswith("-")][1:]
        if argv and os.path.basename(argv[0]) in SHELLS and "<<<" in argv:
            clean += commands(" ".join(argv[argv.index("<<<") + 1:]))
            continue
        if argv and os.path.basename(argv[0]) in SHELLS:
            script = shell_script(argv)
            if script is not None:
                clean += commands(script)
                continue
        if argv and argv[0] == "eval":
            clean += commands(" ".join(argv[1:]))
            continue
        if argv and os.path.basename(argv[0]) == "git":
            argv = git_argv(argv)
        if argv:
            clean.append(argv)
    return clean


SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env", "--super-prefix"}


def shell_script(argv: list[str]) -> str | None:
    """The script of 'sh -c X', 'bash -lc X', 'bash -e -c X'; None when the shell runs no inline script."""
    for i, a in enumerate(argv[1:], 1):
        if not a.startswith("-") or a == "--":
            return None
        if not a.startswith("--") and "c" in a[1:]:
            return argv[i + 1] if i + 1 < len(argv) else ""
    return None


def git_argv(argv: list[str]) -> list[str]:
    """'git -C dir -c k=v --no-pager push …' → 'git push …': global options never hide the subcommand."""
    i = 1
    while i < len(argv) and argv[i].startswith("-"):
        i += 2 if argv[i] in GIT_OPTS_WITH_VALUE else 1
    return [argv[0], *argv[i:]]


def write_targets(text: str) -> list[str]:
    """Files a shell line writes to: redirections and the usual writing commands."""
    text = strip_heredocs(text)
    found = re.findall(r"(?<![<>])(?:\d+|&)?>(?:>|\|)?(?![&>])\s*([^\s;&|()<>]+)", text)
    for argv in commands(text):
        name = os.path.basename(argv[0])
        if name == "tee":
            found += [a for a in argv[1:] if not a.startswith("-")]
        elif name in ("cp", "mv", "install", "rsync") and len(argv) > 2:
            found.append(argv[-1])
        elif name in ("sed", "perl") and any(a.startswith("-i") or a == "--in-place" for a in argv):
            found += [a for a in argv[2:] if not a.startswith("-") and "/" in a or a.endswith((".md", ".json", ".py", ".dart", ".sh"))]
        elif name in ("rm", "touch", "truncate", "mkdir", "rmdir", "chmod", "ln"):
            found += [a for a in argv[1:] if not a.startswith("-")]
        elif name == "curl":
            found += [argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("-o", "--output")]
            found += [a[2:] for a in argv[1:] if a.startswith("-o") and len(a) > 2] + [a[9:] for a in argv[1:] if a.startswith("--output=")]
    found += [s for s in script_literals(text) if s.startswith(("/tmp", "/var/tmp", "legacy/", "design/frontend/stitch/confirmed/"))
              and re.search(r"['\"](w|a|x|wb|ab)['\"]|write_text|write_bytes|>", text)]   # an inline script that writes there   # an inline script that writes to /tmp
    return [t.strip("'\"") for t in found if t not in ("/dev/null", "/dev/stderr", "/dev/stdout", "&1", "&2")]


INTERPRETERS = re.compile(r"(python[0-9.]*|node|perl|ruby|php)$")


def script_literals(text: str) -> list[str]:
    """Limit: paths or commands built at run time (a variable, a here-document body fed to python3 -, 'git $C') are not seen.
    Quoted strings inside inline scripts (python -c, node -e, perl -e): paths a script may open."""
    out = []
    for argv in commands(text):
        if INTERPRETERS.match(os.path.basename(argv[0])):
            for i, a in enumerate(argv[:-1]):
                if a in ("-c", "-e", "-E") or (a.startswith("-") and not a.startswith("--") and a[-1] in "ce"):
                    out += re.findall(r"['\"]([^'\"]+)['\"]", argv[i + 1])
    return out


def read_targets(text: str) -> list[str]:
    """Every word of a shell line that looks like a path: a reading command may take any of them."""
    words = [w for argv in commands(text) for w in argv[1:]]
    words += re.findall(r"<\s*([^\s;&|)]+)", strip_heredocs(text)) + script_literals(text)
    return [w.strip("'\"") for w in words if not w.startswith("-")]


def git(root: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)   # bytes: text=True would make a line end of every return sign
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8")


def plain(name: str) -> str:
    """git writes a name with special letters in quotes and numbers; here it is the real name."""
    return name[1:-1].encode().decode("unicode_escape").encode("latin-1").decode("utf-8", "replace") if name.startswith('"') else name


def added_lines(diff: str) -> list[tuple[str, str]]:
    out, path, head = [], "", False
    for line in diff.split("\n"):   # only git's own line end; other signs belong to the text
        if line.startswith(("diff --git ", "@@")):   # a line of a file begins with + or -, so these two are always git's own
            head = line[0] == "d"
        elif head and line.startswith("+++ "):
            name = plain(line[4:].removesuffix("\t"))   # git ends a name with a space in it by a tab
            path = name[2:] if name.startswith("b/") else ""
        elif not head and line.startswith("+") and path:
            out.append((path, line[1:]))
    return out


def list_texts(root: Path, paths: list[str], before: str, after: str) -> dict:
    """The two lists of locked designs, before and after the change ("" = the staged version), for G-002."""
    names = [p for p in paths if p.endswith(("confirmed/INDEX.json", "confirmed/STITCH_LOCK_REGISTRY.json"))]
    return {p: {"before": git(root, "show", f"{before}:{p}", check=False), "after": git(root, "show", f"{after}:{p}", check=False)} for p in names}


def change_event(root: Path, status: list[str], diff: str, message: str = "", before: str = "HEAD", after: str = "") -> dict:
    pick = lambda codes: [plain(s.split("\t", 1)[1]) for s in status if s[:1] in codes]  # noqa: E731
    return {"kind": "change", "paths": pick("AMT"), "new_files": pick("A"), "deleted": pick("D"), "added": added_lines(diff), "message": message,
            "lists": list_texts(root, pick("M"), before, after)}


def staged(root: Path, message: str = "") -> dict:
    status = git(root, "diff", "--cached", "--name-status", "--no-renames").splitlines()
    return change_event(root, status, git(root, "diff", "--cached", "--no-color", "--no-ext-diff", "-U0"), message)


def without_version(text: str) -> str | None:
    """A JSON record without its own version lines; None: not such a record. repr keeps true and 1 apart, tuples keep double keys."""
    try:
        record = json.loads(text, object_pairs_hook=tuple)
    except ValueError:
        return None
    if not isinstance(record, tuple):
        return None
    return repr([(k, v) for k, v in record if not (k in VERSION_LINES and isinstance(v, str) and re.fullmatch(r"[\w.+-]{1,80}", v))])


def only_version_lines(root: Path, base: str, merges: list[str], paths: list[str]) -> list[str]:
    """The files in which the version robot changed nothing but the version lines. A name can be written by anybody, so the
    name is not enough: every commit is the robot's, the only merge is GitHub's plain one, and all other lines are the same."""
    authors = set(git(root, "log", "--no-merges", "--format=%an <%ae>", f"{base}..HEAD").splitlines())
    if authors != {ROBOT} or merges != [git(root, "rev-parse", "HEAD").strip()]:
        return []
    if git(root, "merge-tree", "--write-tree", "HEAD^1", "HEAD^2", check=False).strip() != git(root, "rev-parse", "HEAD^{tree}").strip():
        return []   # the merge has a line of its own
    start, out = git(root, "merge-base", base, "HEAD").strip(), []
    for path in paths:
        if git(root, "diff", "--summary", start, "HEAD", "--", path).strip():
            continue   # new, or another file mode
        before, after = (without_version(git(root, "show", f"{at}:{path}", check=False)) for at in (start, "HEAD"))
        if before is not None and before == after:
            out.append(path)
    return out


def history(root: Path, base: str) -> list[dict]:
    """One change event per commit from BASE to HEAD, plus the whole tree change when a merge commit is in it."""
    events = []
    for sha in git(root, "rev-list", "--no-merges", "--reverse", f"{base}..HEAD").split():
        status = git(root, "show", "--no-renames", "--name-status", "--format=", sha).splitlines()
        ev = change_event(root, status, git(root, "show", "--no-color", "--no-ext-diff", "-U0", "--format=", sha),
                          git(root, "show", "-s", "--format=%B", sha), f"{sha}^", sha)
        ev["commit"] = sha[:10]
        ev["author"] = git(root, "show", "-s", "--format=%an", sha).strip()
        events.append(ev)
    merges = git(root, "rev-list", "--merges", f"{base}..HEAD").split()
    if merges:   # a merge commit can carry its own lines: check the whole tree change once, with every message
        status = git(root, "diff", "--no-renames", "--name-status", f"{base}...HEAD").splitlines()
        msgs = "\n".join(git(root, "show", "-s", "--format=%B", s) for s in git(root, "rev-list", f"{base}..HEAD").split())
        ev = change_event(root, status, git(root, "diff", "--no-color", "--no-ext-diff", "-U0", f"{base}...HEAD"), msgs,
                          git(root, "merge-base", base, "HEAD").strip(), "HEAD")
        ev["version_only"] = only_version_lines(root, base, merges, ev["paths"])
        ev["commit"] = "whole change (" + ", ".join(m[:10] for m in merges) + " merged)"
        events.append(ev)
    return events


def load_guards(skip: set[str]):
    guards = []
    for f in sorted(HERE.glob("g_[0-9][0-9][0-9]_*.py")):
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if mod.GUARD not in skip:
            guards.append(mod)
    return guards


def enrich(ev: dict) -> dict:
    if ev.get("kind") == "command":
        ev.setdefault("argvs", commands(ev["command"]))
        ev.setdefault("writes", write_targets(ev["command"]))
        ev.setdefault("reads", read_targets(ev["command"]))
    if ev.get("kind") == "command":
        ev.setdefault("text", strip_heredocs(ev["command"]))
    ev.setdefault("home", os.path.expanduser("~"))
    return ev


def check(events: list[dict], root: Path, skip: set[str]) -> list[str]:
    blocks = []
    for guard in load_guards(skip):
        for ev in events:
            for reason in guard.check(enrich(dict(ev)), root):
                where = f" (commit {ev['commit']})" if ev.get("commit") else ""
                blocks.append(f"BLOCKED {guard.GUARD} [{', '.join(guard.COVERS)}]{where}: {reason}. Instead: {guard.ALTERNATIVE}")
    return blocks


def main(argv: list[str]) -> int:
    skip, root = set(), Path.cwd()
    while "--skip" in argv:
        i = argv.index("--skip"); skip.add(argv[i + 1]); del argv[i:i + 2]
    if "--root" in argv:
        i = argv.index("--root"); root = Path(argv[i + 1]); del argv[i:i + 2]
    mode = argv[0] if argv else ""
    if mode == "event":
        src = sys.stdin.read() if argv[1] == "-" else Path(argv[1]).read_text(encoding="utf-8")
        events = [json.loads(src)]
    elif mode == "staged":
        events = [staged(root)]
    elif mode == "message":
        events = [staged(root, Path(argv[1]).read_text(encoding="utf-8"))]
    elif mode == "push":
        events = [{"kind": "push", "remote": argv[1] if len(argv) > 1 else "", "refs": [l.split() for l in sys.stdin.read().splitlines() if l.strip()]}]
    elif mode == "pr":
        events = [{"kind": "pull_request", "body": Path(argv[1]).read_text(encoding="utf-8")}]
    elif mode == "diff":
        events = history(root, argv[1])
    elif mode == "--version":
        print(VERSION); return 0
    else:
        print(__doc__, file=sys.stderr); return 1
    blocks = check(events, root, skip)
    for b in blocks:
        print(b, file=sys.stderr)
    return 1 if blocks else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # a crashed guard never lets the change through (8.4)
        print(f"BLOCKED guard runner crashed: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
