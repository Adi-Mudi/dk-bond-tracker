"""Every new, raised or removed library has its record in docs/stack/library-changes.json (kit: Adding a Library, 9, 11 and 13).

Compared with the branch of --base are: every part that a file of the project names (all spellings: tools/stack/part_lists.py),
every other part of docs/stack/stack-register.json (tools, services, fonts), and
the packages that come along with others (the lock files).
  added       record with the search in what we already have, the page of the library, who proposed it, the
              comparison, the trial, its row in the score table and its signed page (docs/stack/part-pages.json)
  raised      a big step: changelog and migration guide read; native code: the changed code read and scanned;
              saved data or sign-in: a test with data of the old version, and the way back
  came along  a package with native code or build steps that comes with another one: the changed code read and scanned
  removed     nothing of it is left: manifests, locks, register, settings, keep rules, Android parts, licences and code
  young       a version younger than 7 days needs its own entry in early_fixes, at most 14 days long
  approved    docs/stack/part-approvals.json: the yes of the Developer in six parts, with the approved issue; never one of an AI
  big steps   one in each pull request
The list itself is reviewed every 180 days.

Usage: check_library_changes.py [--base origin/feat [--pull 571]]     without --base only the file itself is checked;
       --pull also reads the field "What we already have" in the text of the pull request
"""

import argparse
import io
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import part_lists

ROOT = Path(__file__).resolve().parents[2]
RECORD = "docs/stack/library-changes.json"
REGISTER = "docs/stack/stack-register.json"
OTHER_NAMES = {"zaproxy": "OWASP ZAP", "python": "CPython"}  # the file or image has another name than the part
READ = ("version", "by", "day", "what", "result")
PACKAGES = {"pub", "pypi"}   # these stand in `libraries`, with native code and saved data
ANDROID = "apps/frontend/android/gradle/verification-metadata.xml"
NODE = "config/settings/api-tools/package-lock.json"
LOCKS = (
    "apps/frontend/pubspec.lock",
    "apps/backend/requirements.lock",
    "apps/backend/requirements-dev.lock",
    "apps/backend/requirements-android.lock",
    ANDROID,
    NODE,
)
MATRIX, MARKS, PAGES = "docs/stack/decision-matrix.json", "docs/stack/library-marks.json", "docs/stack/part-pages.json"
ANSWERS, IN_USE = "docs/stack/part-answers.json", "docs/stack/part-pages-in-use.json"
KIT = "tools/workshop-kit/checklists/01_overview/01_overall-flow.json"
APPROVALS = "docs/stack/part-approvals.json"
SIX = ("request", "today", "different", "why", "agreed", "date")
# the 83 parts that the Developer approved with one yes, without Waitress, HTTPX and four others that left the same day; no other name can use it
FIRST_YES = "2026-12-31 06:56"
FIRST_PULL = 560
FIRST = frozenset((
    "@stoplight/prism-cli|@stoplight/spectral-cli|Android Gradle Plugin|CPython|CodeQL|Dart SDK|Dependabot|"
    "DrawDB (drawdb-mcp build)|Flutter SDK|GitHub encrypted secrets and environments|Gradle|Inter|JDK|JetBrains Mono|Kotlin|"
    "Liquibase|NDK|OWASP ZAP|PlantUML|SQLite|ShellCheck|Stitch|Structurizr|actionlint|actions/attest|"
    "actions/attest-build-provenance|actions/attest-sbom|actions/cache|actions/checkout|actions/dependency-review-action|"
    "actions/download-artifact|actions/setup-go|actions/setup-java|actions/setup-python|actions/upload-artifact|"
    "apksigner (Android build-tools)|certifi|com.android.application|cosign|crypto|dev.flutter.flutter-gradle-plugin|"
    "dev.flutter.flutter-plugin-loader|flask|flutter_riverpod|flutter_secure_storage|"
    "flutter_secure_storage_platform_interface|github/codeql-action|gitleaks|go_router|http|hypothesis|import-linter|"
    "intl|jsonschema|local_auth|lychee|minSdk (Android 9)|mutmut|mypy|oasdiff|"
    "org.jetbrains.kotlin.android|ossf/scorecard-action|osv-scanner|path_provider|pip-audit|pytest|"
    "pytest-cov|pyyaml|ruff|schemathesis|serious_python|sqlite-jdbc|syft|targetSdk and compileSdk (Android 16)|"
    "uv|werkzeug|zizmor"
).split("|"))
ADVISORY = re.compile(r"GHSA(-[23456789cfghjmpqrvwx]{4}){3}|CVE-\d{4}-\d{4,}|(PYSEC|OSV|GO|RUSTSEC)-\d{4}-\d+")
PULL_FIELD = "What we already have:"
SIGNERS = {"tech lead", "supply-chain owner"}
COMES_ALONG = ("apps/frontend/pubspec.lock", "docs/security/supply-chain.json")
MAVEN = (
    "https://repo1.maven.org/maven2",
    "https://dl.google.com/dl/android/maven2",
    "https://plugins.gradle.org/m2",
    "https://storage.googleapis.com/download.flutter.io",
)
# where a removed part can leave something behind; the history (decisions, lock records, change records) may still name it
LEFT = re.compile(
    r"^(apps/frontend/(pubspec\.(yaml|lock)|\.importlinter.*|android/.*\.(kts|pro|xml|lockfile|properties))"
    r"|apps/backend/([^/]*\.(txt|lock|toml|ini)|\.env\.example)|config/(settings|env)/.*|\.github/.*\.yml|Makefile"
    r"|docs/stack/(stack-register|library-marks|library-judgements|licences|part-pages|part-pages-in-use|decision-matrix)\.json"
    r"|docs/security/(supply-chain|secrets)\.json|docs/source-policy\.json|design/backend/settings\.json"
    r"|config/scripts/check_supply_chain\.py)$"
)
OPEN = re.compile(r"^(apps/frontend/android/|apps/backend/\.env\.example$|config/(settings|env)/|\.github/)")   # here every spelling counts
CODE = {".dart": r"package:{}/", ".py": r"^\s*(?:import|from)\s+{}\b"}
EVERY = 180
WAIT = 7
LONGEST = 14
NEEDS = {
    "added": ("existing_options", "page", "proposed_by", "why", "compared", "trial"),
    "big step": ("changelog", "migration_guide", "what_breaks", "tests", "hours"),
    "native code": ("code_read", "static_scan"),
    "saved data or sign-in": ("old_data_test", "way_back"),
    "removed": ("decision_closed", "settings_and_secrets", "shrinker_rules", "gradle_entries", "permissions", "licence_notice"),
}
EARLY = ("package", "version", "advisory", "approved_by", "from", "until")


def engine_packages(text):
    return dict(re.findall(r"(?m)^([\w.-]+)==([^\s;\\]+)", text))


def locked(name, text):
    if name == ANDROID:
        found = re.findall(r'<component group="([^"]+)" name="([^"]+)" version="([^"]+)"', text)
        return {("maven", f"{group}:{part}:{version}"): version for group, part, version in found}
    if name == NODE:
        found = json.loads(text)["packages"] if text else {}
        return {("npm", f"{path.rpartition('node_modules/')[2]}@{one['version']}"): one["version"] for path, one in found.items() if path}
    if name.endswith("pubspec.lock"):
        blocks = re.findall(r'(?ms)^  (\w+):\n    dependency:(?:(?!^  \w).)*?source: hosted\n    version: "([^"]+)"', text)
        return {("pub", package): version for package, version in blocks}
    return {("pypi", package): version for package, version in engine_packages(text).items()}


def unknown(known, name, text):
    """The versions of one lock file that no lock file held before."""
    return {key: version for key, version in locked(name, text).items() if (key, version) not in known}


def direct(read, files):
    """Every part that one of our files names, in whatever form (part_lists.py). A download of the register is that part."""
    known = {c["name"].lower() for c in json.loads(read(REGISTER) or '{"components": []}')["components"]}
    found = part_lists.parts(files, read)
    return {key: version for key, version in found.items() if key[0] != "download" or OTHER_NAMES.get(key[1], key[1]).lower() not in known}


def others(read, mine):
    """The parts of the register that no list of packages names: tools, services, fonts, the Flutter SDK."""
    names = {name.lower() for _, name in mine}
    parts = json.loads(read(REGISTER) or '{"components": []}')["components"]
    return {("part", c["name"]): c["version"] for c in parts if c["name"].lower() not in names}


def aligned(before, now):
    """A part that was known only from the register and stands in a list of packages today is the same part."""
    known = {name.lower(): (kind, name) for kind, name in now}
    return {known.get(key[1].lower(), key) if key not in now else key: version for key, version in before.items()}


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
    for name, one in record["came_along"].items():
        out += [f"{name} in came_along: {key} is empty" for key in ("what", "read") if len(str(one.get(key) or "")) < 10]
        if re.search(r"not read|too large", str(one.get("read"))) and not one.get("instead"):
            out.append(f"{name} in came_along: it was not read, so say in instead what protects us")
    out += [f"{name} stands in libraries, but no manifest names it" for name in record["libraries"] if name not in {n for _, n in packages}]
    for one in record["libraries"].items():
        if set(one[1]) - {"read"} != {"native_code", "saved_data_or_sign_in"}:
            out.append(f"{one[0]}: say native_code and saved_data_or_sign_in, yes or no")
        elif one[1]["native_code"]:
            out += read_gaps(one[0], one[1].get("read") or {}, {v for (_, name), v in packages.items() if name == one[0]})
    last = max((day(r["date"]) for r in record["reviews"]), default=None)
    if not last or (today - last).days > EVERY:
        out.append(f"the list was not reviewed in the last {EVERY} days")
    for one in record["early_fixes"]:
        missing = [k for k in EARLY if not one.get(k)]
        if missing:
            out.append(f"early fix {one.get('package')}: {', '.join(missing)} is missing")
        elif not ADVISORY.fullmatch(one["advisory"]):
            out.append(f"early fix {one['package']}: the advisory is a number like GHSA-xxxx-xxxx-xxxx or CVE-2026-12345, not {one['advisory']}")
        elif "the Developer" not in one["approved_by"]:
            out.append(f"early fix {one['package']}: only the Developer approves it")
        elif not day(one["from"]) or not day(one["until"]) or not 0 <= (day(one["until"]) - day(one["from"])).days <= LONGEST:
            out.append(f"early fix {one['package']}: at most {LONGEST} days")
    return out


def read_gaps(name, read, versions):
    """Native code: which version was read, by whom, when, what and with which result; or honestly not, and what helps instead."""
    out = [f"{name}: read says no {key}" for key in READ if not read.get(key)]
    if not out and read["version"] not in versions:
        out.append(f"{name}: its native code was read in {read['version']}, in use is {', '.join(sorted(versions))}")
    if not out and (not day(read["day"]) or not re.match(r"(read|not read|has none): \S", read["result"])):
        out.append(f"{name}: the day is a day, and the result starts with read:, not read: or has none:")
    if str(read.get("result", "")).startswith("not read") and not read.get("instead"):
        out.append(f"{name}: its native code was not read, so say in instead what protects us")
    return out


def approval_gaps(parts, book):
    """Only the Developer approves a part, and no part waits any more."""
    given, out = book["parts"], []
    for name in sorted({name for _, name in parts}):
        said = given.get(name, {}).get("approval")
        if not isinstance(said, dict):
            out.append(f"{name} has no approval in {APPROVALS}: a new part needs the yes of the Developer, in the six parts {', '.join(SIX)}")
        else:
            short = [key for key in SIX[:-1] if len(str(said.get(key) or "").split()) < 5]
            short += [] if re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", str(said.get("date"))) else ["date (a day and a time)"]
            short += [] if said.get("by") == "the Developer" else ["by (the Developer; an AI never approves a part)"]
            short += [] if isinstance(said.get("issue"), int) else ["issue (the number of the approved issue)"]
            if name not in FIRST and (said.get("date") == FIRST_YES or said.get("issue") == FIRST_PULL):
                out.append(f"{name} was not in the list that the Developer approved on {FIRST_YES}: it needs its own yes")
            if short:
                out.append(f"{name}: its approval in {APPROVALS} does not explain {', '.join(short)}")
    return out + [f"{name} is in {APPROVALS}, but it is no part any more" for name in sorted(given.keys() - {name for _, name in parts})]


def alone_gaps(before, now):
    """Each big step comes alone: two parts with the same old and new version are one step (the plugin and its register row)."""
    steps = {}
    for key, new in now.items():
        old = before.get(key)
        if old and new and old != new and big(old, new):
            steps.setdefault((old, new), key[1])
    return [f"{len(steps)} big steps in one pull request ({', '.join(sorted(steps.values()))}): each one needs its own"] if len(steps) > 1 else []


def needed(kind, old, new, traits):
    if kind != "raised":
        return NEEDS[kind]
    out = NEEDS["big step"] if big(old, new) else ()
    if traits.get("native_code"):
        out += NEEDS["native code"]
    if traits.get("saved_data_or_sign_in") and big(old, new):
        out += NEEDS["saved data or sign-in"]
    return out


def records_of(record, name, kind, old, new):
    return [r for r in record["changes"] if (r["package"], r["kind"], r.get("from"), r.get("to")) == (name, kind, old, new)]


def brings(other, name, versions):
    """Does this library need the part, itself or through what it needs? In the versions of our lock file."""
    seen, ask_next = set(), [other]
    while ask_next:
        one = ask_next.pop()
        if one in seen or one not in versions:
            continue
        seen.add(one)
        needs = pub_needs(one, versions[one])
        if name in needs:
            return True
        ask_next += needs
    return False


def still_there(name, with_others, places, lock):
    """A part that we name no more may come along with another library: then only the lock file and the list of issues name it."""
    if not with_others:
        return [f"{name} was removed, but {place} still names it" for place in places]
    out = [f"{name} was removed, but {place} still names it" for place in places if place not in COMES_ALONG]
    kinds = dict(re.findall(r'(?m)^  (\w+):\n    dependency: "?([\w ]+?)"?$', lock))
    versions = dict(re.findall(r'(?m)^  (\w+):\n(?:    .*\n)*?    version: "([^"]+)"$', lock))
    named = all(str(kinds.get(other)).startswith("direct") and brings(other, name, versions) for other in with_others)
    if kinds.get(name) != "transitive" or not named:
        out.append(f"{name} does not come with {', '.join(with_others)}, as {RECORD} says: {COMES_ALONG[0]} and pub.dev do not show it")
    return out


def change_gaps(record, before, now, leftovers, extra=lambda key: [], lock=""):
    """One record for each package that is new, raised or gone. extra: score, page and platform of a new one."""
    out = []
    for key in sorted(before.keys() | now.keys()):
        old, new, name = before.get(key), now.get(key), key[1]
        if old == new:
            continue
        kind = "added" if old is None else "removed" if new is None else "raised"
        fields = needed(kind, old or "0", new or "0", record["libraries"].get(name, {}))
        if key[0] == "part" and kind != "removed":
            fields += ("released",)  # no list of packages tells its age
        found = records_of(record, name, kind, old, new)
        if fields and not found:
            out.append(f"{name} {kind} ({old or 'new'} to {new or 'gone'}): no record in {RECORD}, needed: {', '.join(fields)}")
        for one in found:
            out += [f"{name} {kind}: {field} is empty" for field in fields if len(str(one.get(field) or "")) < 3]
        if kind == "added":
            out += [f"{name} added: {gap}" for gap in extra(key)]
        if kind == "removed":
            out += still_there(name, [one["still_comes_with"] for one in found if one.get("still_comes_with")], leftovers(name), lock)
    return out


def score_gaps(name, register, matrix):
    """A new part stands in a table with at least two options, scored by weights that add up to 100."""
    part = next((c for c in register["components"] if name.lower() in (c["name"].lower(), *map(str.lower, c.get("also", [])))), None)
    if not part:
        return ["it is not in the register"]
    table = next((a for a in matrix["areas"] if part["id"] in a["component"].split(", ")), None)
    if not table or len(table["options"]) < 2 or sum(c["weight"] for c in matrix["criteria"]) != 100:
        return [f"{part['id']} has no score table with two options in {MATRIX}"]
    return []


def of_kind(kinds, name):
    """The answers of a kind, with those of the kind it is like."""
    one = kinds.get(name, {})
    taken = of_kind(kinds, one["like"]) if "like" in one else {}
    taken = {k: v for k, v in taken.items() if k not in one.get("waiting", {})}  # "never in the app" is no answer for a part of the app
    return taken | {k: v for k, v in one.items() if re.fullmatch(r"\d+\.\d+", k)}


def page_gaps(name, version, pages, points, *, in_use=False):
    """The signed page of a part: every point of the kit has its answer, both owners signed for this version.

    What a kind lets wait counts only for parts that were in use before; a new part answers these points.
    """
    page = pages["parts"].get(name)
    if not page:
        return [f"no page in {PAGES}"]
    kinds = pages.get("kinds", {})
    kind = of_kind(kinds, page.get("kind"))
    waiting = pages.get("waiting", {}) | (kinds.get(page.get("kind"), {}).get("waiting", {}) if in_use else {})
    answers = kind | page["points"]
    out = [f"point {p} has no answer" for p in points if p not in answers and p not in waiting]
    out += [f"point {p} needs its own answer, not the one of its kind" for p in pages.get("own", []) if p in points and p not in page["points"] and p not in waiting]
    for point, one in answers.items():
        if point in waiting:
            continue
        if one["status"] not in ("done", "n/a") or len(str(one.get("why") or "")) < 10:
            out.append(f"point {point} is open or has no reason")
    signed = {s["role"] for s in page["signed"] if s.get("by") and day(s.get("date")) and s.get("version") == version}
    return out + [f"the {role} has not signed for {version}" for role in sorted(SIGNERS - signed - waiting.keys())]


def android_gaps(key, name, register, marks):
    """A package of the app runs on Android; the web app is dropped (AGENTS.md, Platform Scope)."""
    if key != "pub":
        return []
    part = next((c["id"] for c in register["components"] if c["name"] == name), None)
    row = marks["parts"].get(part, {}).get("package", {})
    return [] if row.get("android") else ["no fact says that it runs on Android"]


def came_along_gaps(record, before, now, own, native):
    """A package that comes with another one and brings native code or build steps: its changed code is read."""
    changed = [key for key, version in now.items() if before.get(key) != version]
    names = {key: re.sub(r"(?<=.)[:@][^:@]*$", "", key[1]) if key[0] in ("maven", "npm") else key[1] for key in changed}
    changed = [key for key in changed if names[key].lower() not in own]
    with ThreadPoolExecutor(8) as pool:
        asked = dict(zip(changed, pool.map(lambda key: native(key[0], names[key], now[key]), changed), strict=True))
    out = []
    for key in sorted(changed):
        if names[key] not in record["came_along"] and not asked[key]:
            continue
        found = [r for r in record["changes"] if (r["package"], r.get("to")) == (names[key], now[key])]
        if not any(all(len(str(r.get(field) or "")) >= 3 for field in NEEDS["native code"]) for r in found):
            out.append(f"{names[key]} {now[key]} came along with native code: its record needs {', '.join(NEEDS['native code'])}")
    return out


def pull_gaps(body, added):
    """The pull request says what we already have before it brings something new."""
    said = re.search(rf"(?m)^{PULL_FIELD}[ \t]*(.*)$", re.sub(r"<!--.*?-->", "", body or "", flags=re.S))
    if added and (not said or len(said[1].strip()) < 20):
        return [f'the text of the pull request must answer "{PULL_FIELD}" for {", ".join(sorted(added))}']
    return []


def part_age_gaps(record, before, now, today):
    """A new version of a tool or service: its record holds the day it came out."""
    out = []
    for key, version in now.items():
        old = before.get(key)
        if old == version:
            continue
        for one in records_of(record, key[1], "raised" if old else "added", old, version):
            out += young_gaps(record, {}, {key: version}, lambda *_, seen=day(one.get("released")): seen, today)
    return out


def young_gaps(record, before, now, released, today):
    """Every changed version of the lock files is old enough, or has its early fix."""
    out, changed = [], sorted((key, version) for key, version in now.items() if before.get(key) != version)
    with ThreadPoolExecutor(12) as pool:
        days = list(pool.map(lambda one: released(*one[0], one[1]), changed))
    for (key, version), seen in zip(changed, days, strict=True):
        if seen and (today - seen).days >= WAIT:
            continue
        early = [e for e in record["early_fixes"] if (e.get("package"), e.get("version")) == (key[1], version)]
        if not any(day(e.get("from")) and day(e.get("until")) and day(e["from"]) <= today <= day(e["until"]) for e in early):
            age = f"only {(today - seen).days} days old" if seen else "of unknown age"
            out.append(f"{key[1]} {version} is {age}: wait {WAIT} days, or an entry in early_fixes")
    return out


def native_file(address):
    """Does this Android or Java archive hold machine code? None: it is not there."""
    try:
        with urllib.request.urlopen(address, timeout=60) as answer, zipfile.ZipFile(io.BytesIO(answer.read())) as archive:
            return any(re.search(r"\.(so|dll|dylib|jnilib|exe)$", one) for one in archive.namelist())
    except (OSError, zipfile.BadZipFile):
        return None


def ask(address):
    try:
        with urllib.request.urlopen(address, timeout=20) as answer:
            return json.load(answer)
    except (OSError, ValueError):
        return {}


def dated(address):
    """The day a file was put on the server."""
    try:
        with urllib.request.urlopen(urllib.request.Request(address, method="HEAD"), timeout=20) as answer:
            return parsedate_to_datetime(answer.headers["Last-Modified"]).date()
    except (OSError, TypeError, ValueError):
        return None


@cache
def released(registry, name, version):
    """The day this version came out, or None when nobody tells it."""
    if registry == "maven":
        group, part, _ = name.split(":")
        file = f"{group.replace('.', '/')}/{part}/{version}/{part}-{version}.pom"
        return next((seen for host in MAVEN if (seen := dated(f"{host}/{file}"))), None)
    if registry == "npm":
        package = name.rpartition("@")[0]
        return dated(f"https://registry.npmjs.org/{package}/-/{package.rpartition('/')[2]}-{version}.tgz")
    if registry == "pub":
        told = ask(f"https://pub.dev/api/packages/{name}/versions/{version}").get("published")
    else:
        told = min((u["upload_time"] for u in ask(f"https://pypi.org/pypi/{name}/{version}/json").get("urls", [])), default=None)
    return day(told[:10]) if told else None


@cache
def pub_needs(name, version):
    """What this version of a Dart package needs; nothing when pub.dev gives no answer, so nothing is proved."""
    return tuple(ask(f"https://pub.dev/api/packages/{name}/versions/{version}").get("pubspec", {}).get("dependencies") or ())


@cache
def has_native_code(registry, name, version):
    """Does the registry show native code or a build step in this package?"""
    if registry == "pypi":
        wheels = [u["filename"] for u in ask(f"https://pypi.org/pypi/{name}/{version}/json").get("urls", []) if u["filename"].endswith(".whl")]
        return any(not wheel.endswith("-any.whl") for wheel in wheels) or not wheels
    if registry == "pub":
        spec = ask(f"https://pub.dev/api/packages/{name}/versions/{version}").get("pubspec", {})
        return "android" in ((spec.get("flutter") or {}).get("plugin") or {}).get("platforms", {}) or "hooks" in (spec.get("dependencies") or {})
    if registry == "npm":
        packages = json.loads((ROOT / NODE).read_text(encoding="utf-8"))["packages"]
        return any(one.get("hasInstallScript") for path, one in packages.items() if path.rpartition("node_modules/")[2] == name)
    group, part = name.split(":")[:2]
    listed = re.search(rf'(?s)<component group="{re.escape(group)}" name="{re.escape(part)}" version="{re.escape(version)}">(.*?)</component>', (ROOT / ANDROID).read_text(encoding="utf-8"))
    files = re.findall(r'<artifact name="([^"]+)"', listed[1] if listed else "")
    archives = [file for file in files if file.endswith((".aar", ".jar"))]
    if files and not archives:
        return False   # only a list of versions
    place = f"{group.replace('.', '/')}/{part}/{version}"
    told = [next((seen for host in MAVEN if (seen := native_file(f"{host}/{place}/{file}")) is not None), None) for file in archives]
    return not told or any(one is not False for one in told)   # what nobody can read has to be read by hand


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def our_files():
    """All files of the project, also new ones that nobody added yet."""
    return [name for name in git("ls-files", "--cached", "--others", "--exclude-standard").splitlines() if (ROOT / name).is_file()]


def leftovers(name):
    """Where a removed package is still named: our lists, settings and Android files, and the imports of our code."""
    spelled = f"(?:{re.escape(name)}|{re.escape(name.replace('-', '_'))})"
    words = [re.escape(word) for word in re.split(r"[-_./:]", name) if word]
    free = r"[-_./:]?".join(words) if len(words) > 1 else None   # ghost_box, ghost-box, GHOST_BOX_URL, com.ghostbox
    alone = rf"-keep[^\n]*\b{words[0]}\b|^\W*{words[0]}_\w+\s*[=:]"   # one plain word: only in a keep rule or as a setting
    ours = re.compile(rf"(?im)(?<![a-z0-9]){free}(?![a-z0-9])" if free else rf"(?im){alone}")
    listed = re.compile(rf"""(?mi)(?:^\s*|["'(,]|dependency-name: ){spelled}(?:["'),]|==|:$|: \d)""")
    out = []
    for path in git("ls-files", "apps", "tools", "config", "docs", "design/backend", ".github", "Makefile").splitlines():
        file, pattern = ROOT / path, CODE.get(Path(path).suffix)
        if not file.is_file():
            continue
        if LEFT.match(path):
            text = file.read_text(encoding="utf-8")
            if listed.search(text) or (OPEN.match(path) and ours.search(text)):
                out.append(path)
        elif pattern:
            word = name if path.endswith(".dart") else name.replace("-", "_")
            if re.search(pattern.format(re.escape(word)), file.read_text(encoding="utf-8"), re.M):
                out.append(path)
    return out


def kit_points():
    tab = next(t for t in json.loads((ROOT / KIT).read_text(encoding="utf-8"))["subtabs"] if "library" in json.dumps(t)[:400].lower())
    return [c["id"] for level in tab["levels"] for group in level["groups"] for c in group["checkpoints"]]


def compare(record, base, pull, today, here):
    start = git("merge-base", base, "HEAD").strip()

    def there(path):
        told = subprocess.run(["git", "show", f"{start}:{path}"], cwd=ROOT, capture_output=True, text=True, check=False)
        return told.stdout

    book = {name: json.loads(here(name)) for name in (REGISTER, MATRIX, MARKS, PAGES, ANSWERS, IN_USE)}
    signed = book[ANSWERS] | {"parts": book[IN_USE]["parts"] | book[PAGES]["parts"]}
    now, tracked = direct(here, our_files()), direct(there, git("ls-tree", "-r", "--name-only", start).splitlines())
    now, before = now | others(here, now), tracked | others(there, tracked)
    before = aligned(before, now)

    def extra(key):
        gaps = score_gaps(key[1], book[REGISTER], book[MATRIX])
        gaps += page_gaps(key[1], now[key], signed, kit_points())
        return gaps + android_gaps(key[0], key[1], book[REGISTER], book[MARKS])

    out = change_gaps(record, before, now, leftovers, extra, here("apps/frontend/pubspec.lock") or "")
    out += approval_gaps(now, json.loads(here(APPROVALS))) + alone_gaps(before, now)
    known = {one for file in LOCKS for one in locked(file, there(file)).items()}
    own, came = {name.lower() for _, name in now}, set()
    for file in LOCKS:   # each lock file by itself: a version in one of them never hides another one in the next
        fresh = unknown(known, file, here(file) if (ROOT / file).is_file() else "")
        out += young_gaps(record, {}, fresh, released, today) + came_along_gaps(record, {}, fresh, own, has_native_code)
        came |= {key for key in fresh if key[1].lower() not in own}
    out += part_age_gaps(record, others(there, tracked), others(here, now), today)
    if pull:
        asked = ["gh", "api", f"repos/{os.environ.get('GITHUB_REPOSITORY', 'Adi-Mudi/dk-bond-tracker')}/pulls/{pull}", "--jq", ".body"]
        body = subprocess.run(asked, capture_output=True, text=True, check=True).stdout
        out += pull_gaps(body, {key[1] for key in now.keys() - before.keys()})
    print(f"new parts: {len(now.keys() - before.keys())} named by us, {len(came)} new or raised ones came along with others")
    return list(dict.fromkeys(out))


BUILD_CODE = re.compile(r"apps/.*\.gradle(\.kts)?$|apps/frontend/android/(?!app/src/).*\.(kt|java|groovy)$")   # also buildSrc


def catalog_gaps(here, files):
    """Adding a Library 8.3: every version of the Android build stands in gradle/libs.versions.toml, and nowhere else."""
    return [
        f"{path}: {name} does not come through the catalog; write it into gradle/libs.versions.toml and name it by libs"
        for path in files if BUILD_CODE.match(path)
        for name in part_lists.beside_the_catalog(here(path))
    ]


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--pull")
    args = parser.parse_args(argv)
    today = datetime.now(tz=UTC).date()
    record = json.loads((ROOT / RECORD).read_text(encoding="utf-8"))

    def here(path):
        return (ROOT / path).read_text(encoding="utf-8")

    named = direct(here, our_files())
    packages = {key: version for key, version in named.items() if key[0] in PACKAGES}
    book = json.loads(here(APPROVALS))
    out = file_gaps(record, packages, today) + catalog_gaps(here, our_files())
    out += [] if args.base else approval_gaps(named | others(here, named), book)
    if args.base:
        out += compare(record, args.base, args.pull, today, here)
    for one in out:
        print(f"ERROR {one}")
    print(f"library changes: {len(packages)} direct packages, {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
