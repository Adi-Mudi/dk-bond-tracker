"""The real app is made only from what the Developer tried as TEST app (docs/adr/0066-the-tried-app.json).

Usage: check_same_app.py [COMMIT]           the commit of the real app, in a clone with its whole history; without it HEAD
       check_same_app.py --github COMMIT    the same, asked from GitHub: for a clone that has one commit only

docs/release/tested-app.json has one row for each TEST app that the Developer tried and liked; the newest row counts. Between
its commit and the commit of the real app only records may change: docs/, design/, observability/ and CHANGELOG.md. Any other
file stops it: code, a part list, the database, a build script, a workflow, a setting, a test. Then a new TEST app is tried.
It also stops when one of these records goes into the app, and when something cannot be read. There is no switch.
The robot raises version lines in files of the app too. So try the TEST app of a version, built from the commit of its tag.
"""

import argparse
import base64
import binascii
import datetime
import json
import posixpath
import re
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "Adi-Mudi/dk-bond-tracker"
RECORD = "docs/release/tested-app.json"
FOLDERS, FILES = ("docs/", "design/", "observability/"), ("CHANGELOG.md",)
FIELDS = {
    "commit": re.compile(r"[0-9a-f]{40}"),
    "version": re.compile(r"\d+\.\d+\.\d+"),
    "sha256": re.compile(r"[0-9a-f]{64}"),
    "at": re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}"),
    "words": re.compile(r".*\S.*", re.S),
}
BUILD = (  # the files that say what goes into the app; each place must exist
    "apps/frontend/pubspec.yaml",
    "apps/frontend/android/*.kts",
    "apps/backend/src/shared/packed.py",
    "config/scripts/build_android.sh",
    "config/scripts/pack_engine.py",
)
LISTS = ("apps/frontend/pubspec.yaml", "apps/backend/src/shared/packed.py")  # these never leave their own folder
NAMED = re.compile(r"(?<![\w-])(?:docs|design|observability)/|[\"'](?:docs|design|observability)[\"']|CHANGELOG\.md")
COMMENT = re.compile(r"(?:^|\s)(?:#|//).*$", re.M)
LINK = "120000"
SHOWN = 20


class Unreadable(Exception):
    """Something could not be read, so nothing is known: that is a no."""


def ask(path):
    done = subprocess.run(["gh", "api", f"repos/{REPO}/{path}"], capture_output=True, text=True, check=False)
    if done.returncode:
        raise Unreadable(f"GitHub gave no answer to {path}: {done.stderr.strip()[:200]}")
    try:
        return json.loads(done.stdout)
    except ValueError as wrong:
        raise Unreadable(f"GitHub gave no true answer to {path}") from wrong


class Clone:
    """The commits of a folder on this computer."""

    def __init__(self, root):
        self.root = root

    def git(self, *args, fine=(0,)):
        done = subprocess.run(["git", *args], cwd=self.root, capture_output=True, check=False)
        if done.returncode not in fine:
            raise Unreadable(f"git {args[0]}: {done.stderr.decode(errors='replace').strip()[:200]}")
        return done

    def files(self, commit):
        out = {}
        for line in self.git("ls-tree", "-r", "-z", "--full-tree", commit).stdout.decode().split("\0"):
            if line:
                facts, _, path = line.partition("\t")
                mode, _, blob = facts.split()
                out[path] = (mode, blob)
        return out

    def text(self, blob):
        return self.git("cat-file", "blob", blob).stdout.decode()

    def follows(self, old, new):
        return self.git("merge-base", "--is-ancestor", old, new, fine=(0, 1)).returncode == 0


class GitHub:
    """The same commits, asked from GitHub. Its list of differences ends after 300 files, so the whole lists are compared."""

    def files(self, commit):
        said = ask(f"git/trees/{commit}?recursive=1")
        if said["truncated"] is not False:
            raise Unreadable(f"GitHub did not give the whole list of files of {commit[:9]}")
        return {one["path"]: (one["mode"], one["sha"]) for one in said["tree"] if one["type"] != "tree"}

    def text(self, blob):
        return base64.b64decode(ask(f"git/blobs/{blob}")["content"]).decode()

    def follows(self, old, new):
        return ask(f"compare/{old}...{new}")["status"] in ("ahead", "identical")


def is_record(path):
    return path.startswith(FOLDERS) or path in FILES


def record_gaps(book):
    """The rows alone, without the commits."""
    rows, out = book.get("rows") if isinstance(book, dict) else None, []
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return [f"{RECORD}: rows is a list, one row for each TEST app that was tried"]
    for number, row in enumerate(rows, 1):
        if row.keys() != FIELDS.keys():
            out.append(f"{RECORD}: row {number} has the fields {', '.join(FIELDS)}")
            continue
        bad = [name for name, form in FIELDS.items() if not form.fullmatch(str(row[name] or ""))]
        out += [f"{RECORD}: row {number}: {name} is empty or has a wrong form" for name in bad]
        if "at" not in bad:
            try:
                datetime.datetime.strptime(row["at"], "%Y-%m-%d %H:%M")  # noqa: DTZ007 - a day and a minute, compared with nothing
            except ValueError:
                out.append(f"{RECORD}: row {number}: {row['at']} is no day and minute")
    days = [str(row.get("at")) for row in rows]
    if days != sorted(days):
        out.append(f"{RECORD}: the rows are not in the order of their days; the newest stands last")
    return out


def goes_in(source, files):
    """Does a record go into the app? Then it is no longer free to change."""
    out = []
    for path, (mode, blob) in files.items():
        if mode == LINK and not is_record(path):
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), source.text(blob)))
            if is_record(f"{target}/") or target in FILES:
                out.append(f"{path} is a link to {target}: a record goes into the app")
    for place in BUILD:
        found = [path for path in files if fnmatchcase(path, place)]
        if not found:
            out.append(f"{place} is gone; without it nobody knows what goes into the app")
        for path in found:
            words = COMMENT.sub("", source.text(files[path][1]))
            if NAMED.search(words) or (path in LISTS and "../" in words):
                out.append(f"{path} names a place of the records: a record goes into the app")
    return out


def compared(source, real):
    files = source.files(real)
    if RECORD not in files:
        return [f"{RECORD} is missing: no TEST app was tried"]
    book = json.loads(source.text(files[RECORD][1]))
    if out := record_gaps(book):
        return out
    if not book["rows"]:
        return [f"{RECORD} has no row: the Developer has tried no TEST app yet"]
    tried = book["rows"][-1]["commit"]
    if not source.follows(tried, real):
        return [f"the tried commit {tried[:9]} is not in the history of {real[:9]}"]
    old = source.files(tried)
    changed = sorted(p for p in old.keys() | files.keys() if old.get(p) != files.get(p) and not is_record(p))
    out = [f"{path} is not the one that the Developer tried ({tried[:9]})" for path in changed[:SHOWN]]
    if len(changed) > SHOWN:
        out.append(f"and {len(changed) - SHOWN} files more")
    if changed:
        out.append("make a new TEST app from the commit of the newest version, and let the Developer try it")
    return out + goes_in(source, files)


def problems(source, real):
    try:
        return compared(source, real)
    except Unreadable as wrong:
        return [str(wrong)]
    except (KeyError, TypeError, ValueError, binascii.Error) as wrong:
        return [f"something could not be read, so the answer is no: {type(wrong).__name__} {wrong}"]


def main(argv):
    parser = argparse.ArgumentParser(description="The real app is made only from what was tried as TEST app.")
    parser.add_argument("commit", nargs="?", default="HEAD")
    parser.add_argument("--github", action="store_true")
    args = parser.parse_args(argv)
    found = problems(GitHub() if args.github else Clone(ROOT), args.commit)
    for one in found:
        print(f"ERROR {one}")
    print(f"the tried app and the real app: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
