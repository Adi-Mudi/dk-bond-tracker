"""Every new, raised or removed library has its record in docs/stack/library-changes.json (kit: Adding a Library, 9, 11 and 13).

Compared are the direct packages of apps/frontend/pubspec.yaml and apps/backend/requirements*.txt with the branch of --base.
  added       record with the search in what we already have, the page of the library, who proposed it, and the approval
  raised      a big step: changelog and migration guide read; native code: the changed code read and scanned;
              saved data or sign-in: a test with data of the old version, and the way back
  removed     nothing of it is left in the manifests, the register and the code
  young       a version younger than 7 days needs its own entry in early_fixes, at most 14 days long
The list itself is reviewed every 180 days.

Usage: check_library_changes.py [--base origin/feat]     without --base only the file itself is checked
"""

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = "docs/stack/library-changes.json"
REGISTER = "docs/stack/stack-register.json"
APP = "apps/frontend/pubspec.yaml"
ENGINE = ("apps/backend/requirements.txt", "apps/backend/requirements-dev.txt")
LOCKS = ("apps/frontend/pubspec.lock", "apps/backend/requirements.lock", "apps/backend/requirements-dev.lock")
CODE = {".dart": r"package:{}/", ".py": r"^\s*(?:import|from)\s+{}\b"}
EVERY = 180
WAIT = 7
LONGEST = 14
NEEDS = {
    "added": ("existing_options", "page", "proposed_by", "approved", "why"),
    "big step": ("changelog", "migration_guide", "what_breaks", "tests"),
    "native code": ("code_read", "static_scan"),
    "saved data or sign-in": ("old_data_test", "way_back"),
    "removed": ("decision_closed", "settings_and_secrets", "shrinker_rules", "gradle_entries", "permissions", "licence_notice"),
}
EARLY = ("package", "version", "advisory", "approved_by", "from", "until")


def app_packages(text):
    """The packages of a pubspec.yaml; the parts of Flutter itself have no version."""
    found = {}
    for block in re.findall(r"(?ms)^(?:dev_)?dependencies:\n(.*?)(?=^\S|\Z)", text):
        for name, version in re.findall(r"(?m)^  (\w+):[ ]*([^#\n]*)", block):
            if version.strip():
                found[name] = version.strip().strip("'\"")
    return found


def engine_packages(text):
    return dict(re.findall(r"(?m)^([\w.-]+)==([^\s;\\]+)", text))


def locked(name, text):
    if name.endswith("pubspec.lock"):
        blocks = re.findall(r'(?ms)^  (\w+):\n    dependency:.*?source: hosted\n    version: "([^"]+)"', text)
        return {("pub", package): version for package, version in blocks}
    return {("pypi", package): version for package, version in engine_packages(text).items()}


def direct(read):
    found = {("pub", n): v for n, v in app_packages(read(APP)).items()}
    for name in ENGINE:
        found |= {("pypi", n): v for n, v in engine_packages(read(name)).items()}
    return found


def big(old, new):
    """Is this a major step? Below 1.0 the second number is the major one."""
    a, b = (([*re.findall(r"\d+", v), "0", "0"])[:2] for v in (old, new))
    return a[0] != b[0] or (a[0] == "0" and a[1] != b[1])


def day(text):
    try:
        return date.fromisoformat(str(text))
    except ValueError:
        return None


def file_gaps(record, packages, today):
    """The record file itself: every direct package stands in it, the review is not too old, early fixes are short."""
    out = [f"{name} is missing in libraries" for _, name in sorted(packages) if name not in record["libraries"]]
    out += [f"{name} stands in libraries, but no manifest names it" for name in record["libraries"] if name not in {n for _, n in packages}]
    for one in record["libraries"].items():
        if set(one[1]) != {"native_code", "saved_data_or_sign_in"}:
            out.append(f"{one[0]}: say native_code and saved_data_or_sign_in, yes or no")
    last = max((day(r["date"]) for r in record["reviews"]), default=None)
    if not last or (today - last).days > EVERY:
        out.append(f"the list was not reviewed in the last {EVERY} days")
    for one in record["early_fixes"]:
        missing = [k for k in EARLY if not one.get(k)]
        if missing:
            out.append(f"early fix {one.get('package')}: {', '.join(missing)} is missing")
        elif not day(one["from"]) or not day(one["until"]) or not 0 <= (day(one["until"]) - day(one["from"])).days <= LONGEST:
            out.append(f"early fix {one['package']}: at most {LONGEST} days")
    return out


def needed(kind, old, new, traits):
    if kind != "raised":
        return NEEDS[kind]
    out = NEEDS["big step"] if big(old, new) else ()
    if traits.get("native_code"):
        out += NEEDS["native code"]
    if traits.get("saved_data_or_sign_in") and big(old, new):
        out += NEEDS["saved data or sign-in"]
    return out


def change_gaps(record, before, now, leftovers):
    """One record for each package that is new, raised or gone."""
    out = []
    for key in sorted(before.keys() | now.keys()):
        old, new, name = before.get(key), now.get(key), key[1]
        if old == new:
            continue
        kind = "added" if old is None else "removed" if new is None else "raised"
        fields = needed(kind, old or "0", new or "0", record["libraries"].get(name, {}))
        found = [r for r in record["changes"] if (r["package"], r["kind"], r.get("from"), r.get("to")) == (name, kind, old, new)]
        if fields and not found:
            out.append(f"{name} {kind} ({old or 'new'} to {new or 'gone'}): no record in {RECORD}, needed: {', '.join(fields)}")
        for one in found:
            out += [f"{name} {kind}: {field} is empty" for field in fields if len(str(one.get(field) or "")) < 3]
        if kind == "removed":
            out += [f"{name} was removed, but {place} still names it" for place in leftovers(name)]
    return out


def young_gaps(record, before, now, released, today):
    """Every changed version of the lock files is old enough, or has its early fix."""
    out = []
    for key, version in sorted(now.items()):
        if before.get(key) == version:
            continue
        seen = released(*key, version)
        if seen and (today - seen).days >= WAIT:
            continue
        early = [e for e in record["early_fixes"] if (e.get("package"), e.get("version")) == (key[1], version)]
        if not any(day(e.get("from")) and day(e.get("until")) and day(e["from"]) <= today <= day(e["until"]) for e in early):
            age = f"only {(today - seen).days} days old" if seen else "of unknown age"
            out.append(f"{key[1]} {version} is {age}: wait {WAIT} days, or an entry in early_fixes")
    return out


def released(registry, name, version):
    address = f"https://pub.dev/api/packages/{name}/versions/{version}" if registry == "pub" else f"https://pypi.org/pypi/{name}/{version}/json"
    try:
        with urllib.request.urlopen(address, timeout=20) as answer:
            data = json.load(answer)
    except (OSError, ValueError):
        return None
    told = data.get("published") if registry == "pub" else min((u["upload_time"] for u in data.get("urls", [])), default=None)
    return day(told[:10]) if told else None


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def leftovers(name):
    """Where a removed package is still named: the register and the imports of our code."""
    listed = json.loads((ROOT / REGISTER).read_text(encoding="utf-8"))["components"]
    out = [REGISTER] if name.lower() in {c["name"].lower() for c in listed} else []
    for path in git("ls-files", "apps", "tools", "config").splitlines():
        pattern = CODE.get(Path(path).suffix)
        file = ROOT / path
        if pattern and file.is_file():
            word = name if path.endswith(".dart") else name.replace("-", "_")
            if re.search(pattern.format(re.escape(word)), file.read_text(encoding="utf-8"), re.M):
                out.append(path)
    return out


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    base = parser.parse_args(argv).base
    today = datetime.now(tz=UTC).date()
    record = json.loads((ROOT / RECORD).read_text(encoding="utf-8"))

    def here(path):
        return (ROOT / path).read_text(encoding="utf-8")

    now = direct(here)
    out = file_gaps(record, now, today)
    if base:
        start = git("merge-base", base, "HEAD").strip()

        def there(path):
            return git("show", f"{start}:{path}")

        out += change_gaps(record, direct(there), now, leftovers)
        old, new = ({k: v for f in LOCKS for k, v in locked(f, read(f)).items()} for read in (there, here))
        out += young_gaps(record, old, new, released, today)
    for one in out:
        print(f"ERROR {one}")
    print(f"library changes: {len(now)} direct packages, {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
