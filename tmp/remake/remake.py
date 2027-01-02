"""Lays a finished tree down again as a few clean commits on a new branch. The rules stand in rules.py beside it.

Usage: python3 -B tmp/remake/remake.py --base origin/feat --tree COMMIT --new BRANCH [--session URL]
       python3 -B tmp/remake/remake.py --base origin/feat --tree COMMIT --plan      only show which file goes where

It works in an index of its own: the project folder, the current branch and the remote stay as they are, and it pushes
nothing. It stops when the tree does not hold the base, when a changed file is in no rule or in two, when a state cannot
be made, or when the branch is there already. At the end the tree of the last commit must be the finished tree.
It knows nothing of approvals: they come later, as a commit of their own, with their real day.
"""

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from fnmatch import fnmatchcase
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules

INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))
STAGE = re.compile(r'^( *"versionStage": "dev\.)(\d+)(",?)$', re.M)  # a record
INFO = re.compile(r"^(  version: [\"']?\d+\.\d+\.\d+-dev\.)(\d+)(\+.*)$", re.M)  # the contract
DART_TEST = re.compile(
    r"^  test\(\s*'([^']*)'.*?^  (?:\}\)|\));\n\n?", re.M | re.S
)  # a test of its own, not in a group
LAYOUT = re.compile(r"layout_lock_test\.dart$|approved_layout\.json$|/goldens/.+\.png$")
YES = re.compile(r"^Layout-approved: Developer \d{4}-\d{2}-\d{2} \S.*$", re.M)
TITLE_MAX = 72


class Stop(Exception):
    pass


def git(*args, data=None, env=None):
    done = subprocess.run(
        ["git", *args], input=data, capture_output=True, env={**os.environ, **(env or {})}, check=False
    )
    if done.returncode:
        raise Stop(f"git {' '.join(args[:4])}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def line(*args, **more):
    return git(*args, **more).decode("utf-8").strip()


def change(base, tree):
    """path -> (status, mode, blob) of every file that differs."""
    out, words = {}, git("diff-tree", "-r", "-z", "--no-renames", base, tree).decode("utf-8").split("\0")
    for head, path in zip(words[::2], words[1::2], strict=False):
        _, mode, _, blob, status = head.split(" ")
        out[path] = (status, mode, blob)
    return out


def fits(path, patterns):
    return any(fnmatchcase(path, one) for one in patterns)


def sorted_out(files, gone=()):
    """commit id -> its whole files. Every file fits exactly one rule."""
    out, wrong = {one["id"]: [] for one in rules.COMMITS}, []
    for path in sorted(files):
        if path in rules.STATES:
            continue
        moved = [
            to for one in gone if fits(path, one["take"]) for form, to in one["else"].items() if fnmatchcase(path, form)
        ]
        found = moved or [
            one["id"] for one in rules.COMMITS if fits(path, one["take"]) and not fits(path, one.get("but", ()))
        ]
        if len(found) != 1:
            wrong.append(f"{path}: {'in no rule' if not found else 'in the rules ' + ', '.join(found)}")
            continue
        out[found[0]].append(path)
    if wrong:
        raise Stop("each file belongs to exactly one rule of rules.py:\n  " + "\n  ".join(wrong))
    return out


def leave_out(gone):
    """A repair that feat got from another team is no repair any more: what is left of its files goes to other commits."""
    kinds = {one["id"]: one for one in rules.COMMITS}
    for name in gone:
        if "else" not in kinds.get(name, {}):
            raise Stop(
                f"--gone {name}: only these can be left out: {', '.join(n for n, one in kinds.items() if 'else' in one)}"
            )
        for path, states in rules.STATES.items():
            rules.STATES[path] = [one for one in states if one[0] != name]
        for rule in rules.COMMITS:
            old, new = rule.get("text_gone", {}).get(name, ("", ""))
            text = " ".join(rule["text"].split())
            if old and old not in text:
                raise Stop(f"{rule['id']}: its text does not hold the words that go with {name}")
            rule["text"] = text.replace(old, new) if old else text
    rules.COMMITS = [one for one in rules.COMMITS if one["id"] not in gone]
    return [kinds[name] for name in gone]


def check_rules():
    order = [one["id"] for one in rules.COMMITS]
    if len(set(order)) != len(order):
        raise Stop("two commits have the same id")
    for one in rules.COMMITS:
        if len(one["title"]) > TITLE_MAX:
            raise Stop(f"the title has more than {TITLE_MAX} letters: {one['title']}")
    for path, states in rules.STATES.items():
        places = [order.index(name) for name, _ in states]
        if places != sorted(set(places)) or states[-1][1] != "finished":
            raise Stop(f"{path}: its states must follow the commits, and the last one is the finished file")


def earlier(path, text, how, number):
    """An earlier state, made from the finished file."""
    if how == "finished":
        return text
    if how == "counter":
        form = INFO if path.endswith((".yaml", ".yml")) else STAGE
        found = form.search(text)
        if not found:
            raise Stop(f"{path}: has no counter dev.N, so no earlier state can be made")
        if int(found[2]) <= number:
            raise Stop(f"{path}: the finished counter is dev.{found[2]}, and state {number} needs a lower one")
        return text[: found.start()] + f"{found[1]}{number}{found[3]}" + text[found.end() :]
    if how.startswith("without: "):
        wanted = re.compile(how.removeprefix("without: "))
        lines = text.splitlines(keepends=True)
        kept = [one for one in lines if not wanted.search(one)]
        if len(kept) == len(lines):
            raise Stop(f"{path}: no line fits {wanted.pattern}; look at the file and change its state in rules.py")
        return "".join(kept)
    if how.startswith("swap: "):
        late, early = how.removeprefix("swap: ").split(" => ")
        if text.count(late) != 1:
            raise Stop(f"{path}: {text.count(late)} places have: {late}; look at the file and change its state in rules.py")
        return text.replace(late, early)
    if how.startswith("without tests: "):
        return without_tests(path, text, how.removeprefix("without tests: "))
    raise Stop(f"{path}: unknown state {how}")


def without_tests(path, text, wanted):
    """Each name of the pattern (split at |) must take out exactly one test, or the program stops."""
    for name in wanted.split("|"):
        found = [one for one in DART_TEST.finditer(text) if re.search(name, one[1])]
        if len(found) != 1:
            raise Stop(
                f"{path}: {len(found)} tests have the words: {name}; look at the file and change its state in rules.py"
            )
        text = text[: found[0].start()] + text[found[0].end() :]
    return text


def states_of(files):
    """(commit id, path) -> (mode, blob) for the files that come in several commits."""
    out = {}
    for path, states in rules.STATES.items():
        if path not in files:
            print(f"note: {path} is not changed, so its states are left out")
            continue
        status, mode, blob = files[path]
        if status == "D":
            raise Stop(f"{path}: is deleted, so it has no states")
        text = git("cat-file", "blob", blob).decode("utf-8")
        for number, (name, how) in enumerate(states, 1):
            made = earlier(path, text, how, number)
            out[name, path] = (mode, line("hash-object", "-w", "--stdin", data=made.encode("utf-8")))
    return out


def days(base, tree, paths):
    """Author dates of the first and the last original commit that touched these files."""
    told = git(
        "log", "--no-merges", "--format=%aI", "--stdin", data="\n".join([f"{base}..{tree}", "--", *paths]).encode()
    )
    found = sorted(told.decode().split(), key=dt.datetime.fromisoformat)
    if not found:
        raise Stop(f"no original commit changed {paths[0]} and the files beside it")
    return found[0], found[-1]


def day(when):
    return dt.datetime.fromisoformat(when).astimezone(INDIA).date().isoformat()


def layout_words(base, tree, files, paths):
    """The Developer's words on a changed picture or layout, copied letter by letter from the commit that changed it."""
    held = [p for p in paths if LAYOUT.search(p) and not (p.endswith(".png") and files[p][0] == "A")]
    out = {}
    for path in held:
        for commit in line("log", "--no-merges", "--format=%h", f"{base}..{tree}", "--", path).split():
            for found in YES.findall(line("log", "-1", "--format=%B", commit)):
                out.setdefault(found, commit)
    if held and not out:
        print(f"note: no original commit has the word of the Developer for {held[0]}; guard G-016 will be red")
    return out


def message(rule, base, tree, files, own, args, when):
    first, last = when
    text = [rule["title"], "", *textwrap.wrap(" ".join(rule["text"].split()), 100)]
    if rule.get("code") or rule["id"] == "log":
        spec = rule.get("spec", "FEAT-033")
        text += ["", f"Built {day(first)} to {day(last)} on {args.branch}, before the approval of its {"specs" if " and " in spec else "spec"} ({spec})."]
    else:
        text += ["", f"Written {day(first)} to {day(last)} on {args.branch}."]
    text.append(f"Laid down again from {tree[:9]}, where the single steps stand.")
    words = layout_words(base, tree, files, own)
    if words:
        text += [
            "",
            *(f"The next word on the layout is copied from {commit}." for commit in dict.fromkeys(words.values())),
        ]
    foot = [*textwrap.wrap(" ".join(rule["footer"].split()), 100)] if "footer" in rule else []
    foot += list(words)
    foot += [f"Claude-Session: {args.session}"] if args.session else []
    return "\n".join([*text, "", *foot, args.helper]) + "\n"


def lay(args):
    base, tree = (line("rev-parse", "--verify", f"{one}^{{commit}}") for one in (args.base, args.tree))
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, tree], check=False).returncode:
        lost = line("rev-list", "--count", f"{tree}..{base}")
        names = line("diff", "--name-only", f"{tree}...{base}").splitlines()
        raise Stop(
            f"the finished tree does not hold the base: {lost} commit(s) of {args.base} are missing in it. Its tree would take"
            f" their work out again ({', '.join(names[:8])}). Merge the base into the finished branch first, or give the"
            f" commit of the base that it holds: {line('merge-base', base, tree)[:9]}"
        )
    gone = leave_out(args.gone)
    check_rules()
    files = change(base, tree)
    whole, made = sorted_out(files, gone), states_of(files)
    print(f"{len(files)} files, {len(rules.COMMITS)} rules")
    if args.plan:
        for rule in rules.COMMITS:
            parts = [path for name, path in made if name == rule["id"]]
            print(
                f"\n{rule['title']}",
                *(f"  {p}" for p in whole[rule["id"]]),
                *(f"  {p} (a state)" for p in parts),
                sep="\n",
            )
        return None
    ref = f"refs/heads/{args.new}"
    if line("for-each-ref", ref) or line("for-each-ref", f"refs/remotes/origin/{args.new}"):
        raise Stop(f"the branch {args.new} is there already; take a new name, nothing is written over")
    parent = base
    with tempfile.TemporaryDirectory(prefix="remake-", dir=Path(__file__).resolve().parent) as place:
        own_index = {"GIT_INDEX_FILE": str(Path(place) / "index")}
        git("read-tree", base, env=own_index)
        for rule in rules.COMMITS:
            name = rule["id"]
            rows = {path: files[path][1:] for path in whole[name]}
            parts = {path: row for (at, path), row in made.items() if at == name}
            told = [
                f"{'0' if files.get(p, 'M')[0] == 'D' else mode} {blob}\t{p}"
                for p, (mode, blob) in {**rows, **parts}.items()
            ]
            git(
                "update-index",
                "--index-info",
                data=("\n".join(told) + "\n").encode("utf-8") if told else b"",
                env=own_index,
            )
            now = line("write-tree", env=own_index)
            if now == line("rev-parse", f"{parent}^{{tree}}"):
                print(f"note: nothing is left for: {rule['title']}")
                continue
            # A file without some of its lines says nothing about the day of the work that is in it.
            dated = [*rows, *(p for p in parts if not dict(rules.STATES[p])[name].startswith(("without", "swap")))]
            when = days(base, tree, dated or list(parts))
            around = {"GIT_AUTHOR_DATE": when[1]}
            text = message(rule, base, tree, files, [*rows], args, when)
            parent = line("commit-tree", now, "-p", parent, data=text.encode("utf-8"), env=around)
            print(f"{parent[:9]} {len(rows) + len(parts):4} files  {rule['title']}")
    same = line("rev-parse", f"{parent}^{{tree}}") == line("rev-parse", f"{tree}^{{tree}}")
    if not same or subprocess.run(["git", "diff", "--quiet", parent, tree], check=False).returncode:
        raise Stop(f"the last tree is not the finished tree: git diff {parent[:9]} {tree[:9]}")
    git("update-ref", ref, parent, "0" * 40)
    print(f"{args.new} = {parent[:9]}; its tree is the tree of {tree[:9]}: {line('rev-parse', parent + '^{tree}')}")
    for spec in ("docs/specs/FEAT-033.json", "docs/specs/FEAT-157.json"):
        if "built first" not in git("show", f"{tree}:{spec}").decode("utf-8").lower():
            print(f"open: {spec} does not say yet that the code was built first and the spec approved afterwards")
    return parent


def main(argv):
    parser = argparse.ArgumentParser(description="Lays a finished tree down again as a few clean commits.")
    parser.add_argument("--base", required=True, help="the commit of feat that the finished tree holds")
    parser.add_argument("--tree", required=True, help="the finished commit")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--new", help="the name of the new branch")
    what.add_argument("--plan", action="store_true", help="only show which file goes where")
    parser.add_argument(
        "--gone", action="append", default=[], metavar="ID", help="a repair that feat has already: log or copy"
    )
    parser.add_argument("--branch", default="feat-033-portfolio-goals", help="where the work was built, for the text")
    parser.add_argument("--session", help="the address of the session, for the text")
    parser.add_argument(
        "--helper", default="Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>", help="the last line"
    )
    try:
        lay(parser.parse_args(argv))
    except Stop as why:
        print(f"ERROR {why}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
