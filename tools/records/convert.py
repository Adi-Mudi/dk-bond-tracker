#!/usr/bin/env python3
"""Turns Markdown, CSV and plain text records into JSON records and corrects every path that names them.

Usage: convert.py FOLDER_OR_FILE...   convert, correct the paths, raise the versions (nothing is committed)
       convert.py --paths             only correct paths again, for example after a rebase
       convert.py --versions          raise a version that is still the one of the last commit
       convert.py --locks             renew the checksums of signed files whose paths were corrected
Every converted text is compared with the old file, character by character, before the old file goes.
"""

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_text as rt
import record_version as rv  # noqa: E402 - record_text put its folder into the path
from check_versions import same_words  # noqa: E402

ROOT = rt.ROOT
MOVES = Path(__file__).with_name("moves.json")
KEEP = re.compile(
    r"(^|/)(README|CHANGELOG|CONTRIBUTING|SECURITY|CODE_OF_CONDUCT|SUPPORT|GOVERNANCE|MAINTAINERS|AGENTS|CLAUDE|SKILL)\.md$"
    r"|^\.github/|^legacy/|^tools/workshop-kit/|^apps/|^config/|^contracts/|^db/"
)
UNTOUCHED = re.compile(
    r"^legacy/|^tools/workshop-kit/|(^|/)CHANGELOG\.md$|^contracts/openapi\.yaml$|^contracts/schemas/|^design/db/erd/|^contracts/paths/|^(?!design/db/).*/locks/|(^|/)(lock-record|be-lock)\.json$"
    r"|^tools/records/|^docs/reviews/kit-audit/\d|^design/frontend/stitch/confirmed/|/generated/|^contracts/changelog\.json$"
)
TOKEN = re.compile(r"[\w.][\w./-]*\.(?:md|csv|txt)\b|(?:[\w.-]+/)*(?:app-navigation|checkpoints)\.yaml\b")
QUOTED = re.compile(r"\bgit (?:log|show|blame) [^|`\"\n]*\Z")   # a command somebody ran on the old file: its answer belongs to that name
WORDS = "owner-without-a-false-signature"
GENERATED = {
    "tools/db-design/gen_docs.py": ("design/db/dictionary.md", "design/db/physical/index-list.md", "design/db/coverage/field_register.csv", "design/db/coverage/coverage_tracker.csv"),
    "tools/db-design/config_audit.py": ("design/db/verification/config-audit.md",),
    "tools/db-design/gen_locks.py": tuple(f"design/db/locks/{n}_pass1_lock.md" for n in (
        "01_inputs", "02_requirements-coverage", "03_select", "04_conceptual", "05_logical", "06_physical", "07_governance-security",
        "08_operations-resilience", "09_migrations")),
    "tools/db-design/gen_coverage.py": tuple(f"design/db/coverage/{n}" for n in (
        "requirement-extraction.csv", "data-requirements-inventory.csv", "entities.csv", "code-lists.csv", "crud-matrix.csv", "role-access.csv",
        "field-mapping.csv", "backward-trace.csv", "business-rules.csv", "gap-log.csv", "coverage-report.md")),
    "tools/db-physical/p8_measure.py": ("design/db/physical/P8_measured_baseline.md",),
    "tools/be-design/gen_coverage.py": ("design/backend/inputs/coverage.csv", "design/backend/inputs/coverage-report.md"),
    "docs/reviews/requirements/gen_traceability.py": ("docs/planning/traceability-matrix.csv",),
    "docs/reviews/requirements/gen_domain_model.py": ("docs/planning/domain-model.md",),
    "docs/reviews/requirements/gen_nfr_requirements.py": ("docs/planning/non-functional-requirements.md",),
    "docs/reviews/requirements/gen_security_requirements.py": ("docs/planning/security-requirements.md",),
    "docs/reviews/requirements/gen_handoff_files.py": tuple(f"docs/planning/{n}.csv" for n in ("feature-inventory", "component-inventory", "feature-component-map")),
    "tools/be-design/gen_verification_trace.py": ("design/backend/output-gate/verification-trace.csv",),
}
WRITER = {name: program for program, names in GENERATED.items() for name in names}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def tracked():
    new = json.loads(MOVES.read_text(encoding="utf-8")).values() if MOVES.exists() else []   # .gitignore hides new files in docs/
    return sorted(f for f in {*git("ls-files", "-co", "--exclude-standard").splitlines(), *new} if (ROOT / f).is_file())


def convert(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as file:
        text = file.read()
    new = name.rsplit(".", 1)[0] + ".json"
    if (ROOT / new).exists():
        raise SystemExit(f"{new} exists already")
    record = rt.new(name, text, WORDS, git("log", "-1", "--format=%cs", "--", name).strip(), WRITER.get(name))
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
    there = set(tracked())
    names_left = {f.split("/")[-1] for f in there}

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
                return word.rsplit(".", 1)[0] + "." + moves[full].rsplit(".", 1)[1]
        if word.endswith("glossary.md"):
            return None
        fits = [old for old in by_name.get(word.split("/")[-1], []) if old.endswith("/" + word.lstrip("./"))]
        alone = "/" not in word and word not in names_left
        return word.rsplit(".", 1)[0] + ".json" if len(fits) == 1 or (fits and alone) else None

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
    told = rv.joined(data)
    if told is None or not isinstance(old, dict) or told != rv.joined(old) or same_words(before, text):
        return text
    if "generated_by" in data:
        print(f"RAISE IN ITS GENERATOR {name}: {told}")
        return text
    a, b, c = (re.findall(r"\d+", told.split("+")[0].split("-")[0]) + ["0", "0"])[:3]
    counter = re.search(r"-dev\.(\d+)\+", told)
    if rv.closed(data):
        new = f"{a}.{b}.{int(c) + 1}"
    elif name in BASELINED:
        new = f"{a}.{b}.{int(c) + 1}+{WORDS}"
    elif counter:
        new = f"{a}.{b}.{c}-dev.{int(counter[1]) + 1}+{WORDS}"
    else:
        new = f"{a}.{b}.{int(c) + 1}-dev.1+{WORDS}"
    day = datetime.datetime.now(datetime.UTC).date().isoformat()
    return rv.put_day(rv.put(text, new, three=not name.startswith(rv.ONE_WORD)), day)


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
        after = TOKEN.sub(lambda m, where=name, text=text: m[0] if QUOTED.search(text, 0, m.start()) else new_name(m[0], where) or m[0], text)
        if after != text:
            (ROOT / name).write_text(raise_version(name, after), encoding="utf-8", newline="")
            changed.append(name)
    return changed


def renew_pins(moves):
    """The fixed checksums of guard cases, finished features and specs: only a corrected path may be the reason."""
    import hashlib

    back = {new: old for old, new in moves.items()}
    old_words = re.compile("|".join(re.escape(one) for one in sorted(back, key=len, reverse=True)))
    checker = ROOT / "tools/build-plan/check_feature_checklists.py"
    text = checker.read_text(encoding="utf-8")
    for feature, known in re.findall(r'"(FEAT-\d{3})": "([0-9a-f]{64})"', text):
        found = []
        for file in sorted((ROOT / "docs/build/features" / feature).glob("*.json")):
            found += [[file.name, r["subtab"], r["id"], r["title"], r["status"], r["note"], r["evidence"]] for r in json.loads(file.read_text(encoding="utf-8"))["items"]]
        now = json.dumps(found, ensure_ascii=False)
        if (new := hashlib.sha256(now.encode()).hexdigest()) != known:
            only_paths = hashlib.sha256(old_words.sub(lambda m: back[m[0]], now).encode()).hexdigest() == known
            print(f"  {feature}: {'only paths changed' if only_paths else 'LOOK AT IT: more than full paths changed'}")
            text = text.replace(known, new)
    checker.write_text(text, encoding="utf-8")
    subprocess.run([sys.executable, "-B", ".agents/guard-tests/run_tests.py", "--pin"], cwd=ROOT, check=True)
    for spec in sorted((ROOT / "docs/specs").glob("FEAT-*.*")):
        words = rt.text(spec)
        body = hashlib.sha256(("## 1. " + words.split("\n## 1. ", 1)[1]).encode()).hexdigest()
        fresh = re.sub(r"(\| Content hash \| )[0-9a-f]{64}", rf"\g<1>{body}", words, count=1)
        if fresh != words:
            rt.save(spec, fresh)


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


def raise_versions():
    """After a rebase two changes may hold the same version: raise it once more."""
    for name in git("diff", "--name-only", "--diff-filter=AM", "HEAD", "--", "*.json", ":!legacy").splitlines():
        text = (ROOT / name).read_text(encoding="utf-8")
        if (new := raise_version(name, text)) != text:
            (ROOT / name).write_text(new, encoding="utf-8")
            print(f"  version of {name}")


def main(args):
    if args == ["--versions"]:
        return raise_versions()
    if args == ["--locks"]:
        renew_pins(json.loads(MOVES.read_text(encoding="utf-8")))
        return renew_locks()
    moves = json.loads(MOVES.read_text(encoding="utf-8")) if MOVES.exists() else {}
    if args != ["--paths"]:
        for name in tracked():
            if name.endswith((".md", ".csv", ".txt")) and name != "docs/planning/glossary.md" and not KEEP.search(name) and any(name == a or name.startswith(a.rstrip("/") + "/") for a in args):
                moves[name] = convert(name)
        MOVES.write_text(json.dumps(moves, indent=0) + "\n", encoding="utf-8")
    changed = correct_paths(moves)
    print(f"{len(moves)} records in JSON; paths corrected in {len(changed)} files")
    print("\n".join(f"  {one}" for one in changed if not one.endswith(".json")))


if __name__ == "__main__":
    main(sys.argv[1:])
