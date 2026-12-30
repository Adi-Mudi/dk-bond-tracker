#!/usr/bin/env python3
"""Turns Markdown, CSV and plain text records into JSON records and corrects every path that names them.

Usage: convert.py FOLDER_OR_FILE...   convert, correct the paths, raise the versions (nothing is committed)
       convert.py --paths             only correct paths again, for example after a rebase
       convert.py --locks             renew the checksums of signed files whose paths were corrected
Every converted text is compared with the old file, character by character, before the old file goes.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_text as rt

ROOT = rt.ROOT
MOVES = Path(__file__).with_name("moves.json")
KEEP = re.compile(
    r"(^|/)(README|CHANGELOG|CONTRIBUTING|SECURITY|CODE_OF_CONDUCT|SUPPORT|GOVERNANCE|MAINTAINERS|AGENTS|CLAUDE|SKILL)\.md$"
    r"|^\.github/|^legacy/|^tools/workshop-kit/|^apps/|^config/|^contracts/|^db/"
)
UNTOUCHED = re.compile(
    r"^legacy/|^tools/workshop-kit/|(^|/)CHANGELOG\.md$|^contracts/openapi\.yaml$|/locks/|(^|/)(lock-record|be-lock)\.json$"
    r"|^tools/records/|^design/frontend/stitch/confirmed/|/generated/|^contracts/changelog\.json$"
)
TOKEN = re.compile(r"[\w.][\w./-]*\.(?:md|csv|txt)\b")
WORDS = "records-kept-as-json"
OWNER = "Claude (tech lead); signed by the Developer"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def tracked():
    new = json.loads(MOVES.read_text(encoding="utf-8")).values() if MOVES.exists() else []   # .gitignore hides new files in docs/
    return sorted(f for f in {*git("ls-files", "-co", "--exclude-standard").splitlines(), *new} if (ROOT / f).is_file())


def record_of(name, text, day):
    kind = {"csv": "table", "txt": "plain"}.get(name.rsplit(".", 1)[1], "document")
    body = rt.body_of(text, kind)
    first = next((b["heading"] for b in body.get("blocks", []) if "heading" in b), None)
    stem = name.rsplit(".", 1)[0]
    title = first or Path(stem).name.replace("-", " ").replace("_", " ").capitalize()
    return {
        "$schema": rt.SCHEMA,
        "id": re.sub(r"^(docs|design)/", "", stem).replace("/", "-"),
        "title": title[:300],
        "version": f"1.0.0-dev.1+{WORDS}",
        "status": "finished" if name.startswith("docs/reviews/") else "in use",
        "owner": OWNER,
        "updatedOn": day,
        **body,
    }


def convert(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as file:
        text = file.read()
    new = name.rsplit(".", 1)[0] + ".json"
    if (ROOT / new).exists():
        raise SystemExit(f"{new} exists already")
    record = record_of(name, text, git("log", "-1", "--format=%cs", "--", name).strip())
    (ROOT / new).write_text(rt.dump(record), encoding="utf-8")
    if rt.text(ROOT / new) != text:
        raise SystemExit(f"{name}: the text does not come back unchanged")
    (ROOT / name).unlink()
    return new


def finder(moves):
    """Says for a word in a file which record it names now."""
    by_name = {}
    for old in moves:
        by_name.setdefault(old.split("/")[-1], []).append(old)
    there = {f for f in tracked()}

    def new_name(word, where):
        if word in moves:
            return moves[word]
        folder = where.rsplit("/", 1)[0] if "/" in where else ""
        parts = folder.split("/")
        for depth in range(len(parts), -1, -1):
            place = Path("/".join(parts[:depth])) / word
            full = "/".join(p for p in re.sub(r"[^/]+/\.\./", "", place.as_posix()).split("/") if p != ".")
            if full in there:
                return None
            if full in moves:
                return word.rsplit(".", 1)[0] + ".json"
        fits = [old for old in by_name.get(word.split("/")[-1], []) if old.endswith("/" + word.lstrip("./"))]
        return word.rsplit(".", 1)[0] + ".json" if len(fits) == 1 else None

    return new_name


def raise_version(name, text):
    """The version of a changed JSON file: once for the branch, then the counter."""
    if not name.endswith(".json"):
        return text
    before = git_show(name)
    if before is None:
        return text
    try:
        data, old = json.loads(text), json.loads(before)
    except ValueError:
        return text
    if not isinstance(data, dict):
        return text
    field = next((k for k in ("version", "manifestVersion") if isinstance(data.get(k), str)), None)
    if field is None or data[field] != old.get(field):
        return text
    found = rt.VERSION.match(data[field])
    if "generated_by" in data:
        print(f"RAISE IN ITS GENERATOR {name}: {data[field]}")
        return text
    if name in BASELINED:
        new = f"{found[1]}.{found[2]}.{int(found[3]) + 1}+{WORDS}"
    elif found and found[4]:
        new = f"{found[1]}.{found[2]}.{found[3]}-dev.{int(found[4]) + 1}+{WORDS}"
    else:
        a, b, c = (re.findall(r"\d+", data[field].split("+")[0].split("-")[0]) + ["0", "0"])[:3]
        new = f"{a}.{b}.{int(c) + 1}-dev.1+{WORDS}"
    return re.sub(rf'("{field}"\s*:\s*){re.escape(json.dumps(data[field], ensure_ascii=False))}', rf'\g<1>"{new}"', text, count=1)


def git_show(name):
    done = subprocess.run(["git", "show", f"HEAD:{name}"], cwd=ROOT, capture_output=True, text=True, check=False)
    return done.stdout if done.returncode == 0 else None


def baselined():
    data = json.loads((ROOT / "design/backend/output-gate/evidence-manifest.json").read_text(encoding="utf-8"))
    return {one["path"] for one in data["artifacts"]}


BASELINED = baselined()


def correct_paths(moves):
    new_name = finder(moves)
    changed = []
    for name in tracked():
        if UNTOUCHED.search(name):
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        after = TOKEN.sub(lambda m, where=name: new_name(m[0], where) or m[0], text)
        if after != text:
            (ROOT / name).write_text(raise_version(name, after), encoding="utf-8", newline="")
            changed.append(name)
    return changed


def renew_locks():
    """A signed file whose paths were corrected gets its new checksum in the current lock record."""
    sys.path.insert(0, str(ROOT / "tools/versioning"))
    import check_locks as cl
    from check_versions import read_version

    for _ in range(6):
        renewed = 0
        for name, _earlier in cl.current_records():
            path = ROOT / name
            text = before = path.read_text(encoding="utf-8")
            record = json.loads(text)
            for file, section, want in cl.entries(record):
                try:
                    now = cl.checksum(file, section)
                except (OSError, KeyError, ValueError):
                    print(f"MISSING {file} in {name}")
                    continue
                if now != want:
                    text = text.replace(want, now)
            for file, told in cl.version_rows(record):
                if "via" in told or not file.endswith(".json"):
                    continue
                is_now = read_version((ROOT / file).read_text(encoding="utf-8"), file) if (ROOT / file).exists() else None
                if is_now and cl.DEV.sub("+", is_now) != cl.DEV.sub("+", told.split(" ")[0]):
                    text = re.sub(rf'("path": "{re.escape(file)}",\s*"version": "){re.escape(told)}"', rf'\g<1>{cl.DEV.sub("+", is_now)}"', text)
            if text != before:
                path.write_text(raise_version(name, text), encoding="utf-8")
                renewed += 1
                print(f"  renewed {name}")
        if not renewed:
            return


def main(args):
    if args == ["--locks"]:
        return renew_locks()
    moves = json.loads(MOVES.read_text(encoding="utf-8")) if MOVES.exists() else {}
    if args != ["--paths"]:
        for name in tracked():
            if name.endswith((".md", ".csv", ".txt")) and not KEEP.search(name) and any(name == a or name.startswith(a.rstrip("/") + "/") for a in args):
                moves[name] = convert(name)
        MOVES.write_text(json.dumps(moves, indent=0) + "\n", encoding="utf-8")
    changed = correct_paths(moves)
    print(f"{len(moves)} records in JSON; paths corrected in {len(changed)} files")
    print("\n".join(f"  {one}" for one in changed if not one.endswith(".json")))


if __name__ == "__main__":
    main(sys.argv[1:])
