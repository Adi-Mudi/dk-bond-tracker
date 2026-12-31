import argparse
import csv
import difflib
import itertools
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

BASELINE = "docs/build/tracking-baseline.json"
PRD = "docs/planning/dk_bond_tracker_global_prd_20261130.json"
RTM = "docs/planning/dk_bond_tracker_global_rtm_20261130.json"
MATRIX = "docs/planning/traceability-matrix.json"
INVENTORY = "docs/planning/feature-inventory.json"
GATE = "docs/reviews/design-gate/design-gate.json"
FOUNDATION = "docs/build/foundation.json"
ORDER = "docs/build/feature-order.json"
AREAS = (
    "Front end",
    "Contract",
    "Database",
    "Back end",
    "System architecture",
    "Security",
    "Integration",
    "Deployment",
    "Non-functional",
    "Observability",
)
ALIKE = 0.9
TEST_DIRS = ("apps/backend/tests", "apps/frontend/test", "apps/frontend/integration_test", "tests")
CONTRACT = ("contracts/openapi", "contracts/schemas/", "contracts/paths/", "contracts/shared")
NOT_SMALL = (*CONTRACT, "db/on-device/")
APP_CODE = ("apps/backend/src/", "apps/frontend/lib/", *NOT_SMALL)
TOOLS = ("apps/frontend/android/", "config/scripts/")  # a repair here needs its test too, but no feature number
TEST_NAME = re.compile(
    r"^\s*(?:async\s+)?def (test_\w+)|\btest(?:Widgets)?\(\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\")", re.M
)
NUMBER = re.compile(r"\b[A-Z]+(?:-[A-Z]+)*-[A-Z]?\d+\b")
CASE = re.compile(r"TC[-_ ]?(\d+)(?!\d)")


def read(root: Path, path: str) -> str:
    return rt.text(root / path)


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout


def matrix_rows(root: Path) -> dict[str, dict[str, str]]:
    return {row["ID"]: row for row in csv.DictReader(read(root, MATRIX).splitlines())}


def expand(text: str) -> set[str]:
    out = set(NUMBER.findall(text))
    for kind, first, last in re.findall(r"\b([A-Z]+)-(\d+) to [A-Z]+-(\d+)\b", text):
        out |= {f"{kind}-{n:0{len(first)}d}" for n in range(int(first), int(last) + 1)}
    return out


def product_links(text: str) -> dict[str, set[str]]:
    line = re.search(r"^\*\*Product requirements\*\*[^:]*: (.*)$", text, re.M)
    links: dict[str, set[str]] = {}
    for part in line[1].rstrip(".").split(" · ") if line else []:
        numbers = expand(part)
        parts = {n for n in numbers if n.startswith(("FR-", "AC-", "XC-"))}
        for own in parts:
            links.setdefault(own, set()).update(numbers - parts)
    return links


def requirement_gaps(fid: str, text: str, known: set[str]) -> dict[str, str]:
    links = product_links(text)
    out = {}
    for own, row in re.findall(rf"^\| {fid}\.((?:FR|XC)-\d+) \| (.*) \|$", text, re.M):
        if " | none — " in f" | {row}":
            continue
        cell = row.split(" | ")[0] if own.startswith("XC") else row
        numbers = expand(cell) | links.get(own, set())
        if not numbers & known and not any(n.startswith("FR-") for n in numbers):
            out[f"{fid}.{own}"] = (
                "has no requirement number of the PRD or the matrix: add the requirement to the PRD and the RTM, then name it here"
            )
    for own, numbers in links.items():
        for n in sorted(numbers - known):
            out[f"{fid}.{own}>{n}"] = f"names {n}, which is not in the traceability matrix"
    return out


def spec_cases(fid: str, text: str) -> dict[str, bool]:
    rows = re.findall(rf"^\| {fid}\.TC-(\d+) \| (.*) \|$", text, re.M)
    return {number: "manual only" in row for number, row in rows}


def test_files(root: Path) -> dict[str, str]:
    names = git(root, "ls-files", "--cached", "--others", "--exclude-standard", *TEST_DIRS).split()
    return {n: read(root, n) for n in names if n.endswith((".py", ".dart")) and (root / n).exists()}


def tests_of(fid: str, files: dict[str, str]) -> dict[str, str]:
    code = fid.replace("-", "").lower()
    return {n: text for n, text in files.items() if code in Path(n).name.lower()}


def test_gaps(fid: str, cases: dict[str, bool] | None, files: dict[str, str]) -> dict[str, str]:
    out = {}
    code = re.compile(fid.replace("-", "-?"))
    seen: set[str] = set()
    own_files = tests_of(fid, files)
    for name, text in files.items():
        for match in TEST_NAME.finditer(text):
            title = match[1] or match[2] or match[3]
            if name not in own_files and not code.search(title):
                continue
            numbers = set(CASE.findall(title))
            seen |= numbers
            if not numbers:
                out[f"{name}::{title}"] = "this test names no test case number (TC-n)"
            for number in sorted(numbers - set(cases or {})) if cases is not None else ():
                out[f"{name}::{title}>{number}"] = f"names TC-{number}, which is not in the spec of {fid}"
        told = re.sub(r"(?m)(?:^|\s)(?:#|//).*$", "", text)
        if code.search(told):
            seen |= set(CASE.findall(told))
    for number, by_hand in (cases or {}).items():
        if not by_hand and number not in seen:
            out[f"{fid}.TC-{number}"] = "no test in the code carries this test case number"
    return out


def matrix_gaps(fid: str, row: dict[str, str] | None, files: dict[str, str]) -> dict[str, str]:
    if row is None:
        return {fid: "has a spec and no row in the traceability matrix"}
    listed = row["Test file"]
    return {
        f"{fid}>{n}": f"{n} is missing in the column Test file of {fid}"
        for n in tests_of(fid, files)
        if n not in listed
    }


def product_gaps(root: Path, known: set[str]) -> dict[str, str]:
    prd, rtm = json.loads(read(root, PRD)), json.loads(read(root, RTM))
    rows = {r["requirement_id"]: r for r in rtm["rows"]}
    cases = {c["id"] for c in prd["test_cases"]}
    bound = {b["requirement_id"]: b["test_case_id"] for b in prd["test_bindings"]}
    out = {}
    for item in prd["requirements"]:
        number = item["id"]
        if bound.get(number) not in cases:
            out[f"{number}>case"] = "this product requirement has no test case in the PRD"
        if number not in rows:
            out[f"{number}>rtm"] = "this product requirement has no row in the RTM"
        elif rows[number]["requirement_text"] != item["text"]:
            out[f"{number}>text"] = "the PRD and the RTM have different words for it"
        if number not in known:
            out[f"{number}>matrix"] = "this product requirement has no row in the traceability matrix"
    return out


def words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def alike(first: str, second: str) -> bool:
    match = difflib.SequenceMatcher(None, first, second)
    return match.real_quick_ratio() >= ALIKE and match.quick_ratio() >= ALIKE and match.ratio() >= ALIKE


def twice(place: str, numbers: list[str]) -> list[str]:
    return [
        f"{n}: stands {count} times in {place}; a number belongs to one thing only"
        for n, count in Counter(numbers).items()
        if count > 1
    ]


def features(root: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(read(root, INVENTORY).splitlines()))


def double_numbers(root: Path) -> list[str]:
    prd, rtm = json.loads(read(root, PRD)), json.loads(read(root, RTM))
    out = twice("the PRD", [r["id"] for r in prd["requirements"]]) + twice(
        "the PRD", [c["id"] for c in prd["test_cases"]]
    )
    out += twice("the RTM", [r["requirement_id"] for r in rtm["rows"]]) + twice(
        "the RTM", [r["test_case_id"] for r in rtm["rows"]]
    )
    out += twice("the feature inventory", [r["Feature ID"] for r in features(root)])
    out += twice("the traceability matrix", [r["ID"] for r in csv.DictReader(read(root, MATRIX).splitlines())])
    for path in sorted((root / "docs/specs").glob("FEAT-*.json")):
        text = rt.text(path)
        out += twice(path.name, re.findall(rf"^(?:\| |\d+\. \**)({path.stem}\.(?:FR|AC|XC|TC)-\d+)\b", text, re.M))
    return out


def double_words(root: Path) -> dict[str, str]:
    out = {}
    names = [(r["Feature ID"], words(r["Feature Name"])) for r in features(root) if r["Status"] != "Retired"]
    for (a, first), (b, second) in itertools.combinations(sorted(names), 2):
        if first == second:
            out[f"{a}={b}"] = "two features have the same name: use the first one, or give the new one its own name"
    rows = [r for r in json.loads(read(root, PRD))["requirements"] if r.get("status") != "superseded"]
    for one, two in itertools.combinations(sorted(rows, key=lambda r: r["id"]), 2):
        named = {one["id"], two["id"]} & {*one.get("same_as", []), *two.get("same_as", [])}
        if not named and alike(words(one["text"]), words(two["text"])):
            out[f"{one['id']}={two['id']}"] = (
                'two requirements say almost the same: keep one, or name the other in "same_as" with the reason'
            )
    return out


def due_now(root: Path, accepted: set[str]) -> list[str]:
    pairs = [key for key in sorted(accepted) if re.fullmatch(r"[A-Z0-9-]+=[A-Z0-9-]+", key)]
    out = []
    for path in sorted((root / "docs/specs").glob("FEAT-*.json")):
        numbers = expand(rt.text(path)) | {path.stem}
        out += [
            f"{key}: {path.stem} is being built, so this double is solved now: build it once, and close the copy as the same thing"
            for key in pairs
            if path.stem in key.split("=") or (not key.startswith("FEAT-") and numbers & set(key.split("=")))
        ]
    return out


def lost_numbers(root: Path, base: str) -> list[str]:
    shown = subprocess.run(["git", "show", f"{base}:{PRD}"], cwd=root, capture_output=True, text=True, check=False)
    if shown.returncode:
        return []
    now = {r["id"] for r in json.loads(read(root, PRD))["requirements"]}
    old = {r["id"] for r in json.loads(shown.stdout)["requirements"]}
    return [
        f"{n}: was taken out of the PRD; keep it with the status superseded, so nobody uses the number again"
        for n in sorted(old - now)
    ]


def record_gap(fid: str, paths: list[str], small: set[str], new: bool) -> str:
    if fid in small and any(p.startswith(NOT_SMALL) for p in paths):
        return f"{fid} has size S and changes the contract or the database: give it size M or L and a spec"
    if not new:
        return ""
    if fid not in small:
        spec = f"docs/specs/{fid}.json"
        return "" if spec in paths else f"adds to the app and does not change {spec}"
    return "" if MATRIX in paths else f"{fid} has size S: its criterion belongs in its row of {MATRIX}"


EXCUSED = "docs/build/pushed-repairs.json"  # pushed repairs without a test that the Developer named; it never grows


def commit_gaps(root: Path, base: str, since: str) -> dict[str, str]:
    out = {}
    shown = subprocess.run(["git", "rev-list", since], cwd=root, capture_output=True, text=True, check=False)
    old = set(shown.stdout.split())
    small = {r["Feature ID"] for r in features(root) if r.get("Size") == "S"}
    book = root / EXCUSED
    rows = json.loads(book.read_text(encoding="utf-8"))["commits"] if book.is_file() else []
    excused = {row["commit"] for row in rows if "tracking" in row["checks"]}
    for commit in git(root, "rev-list", "--no-merges", f"{base}..HEAD").split():
        if commit in old:
            continue
        subject = git(root, "log", "-1", "--format=%s", commit).strip()
        paths = git(root, "show", "--name-only", "--format=", commit).split()
        kind = re.match(r"(feat|fix)\b", subject)
        added = git(root, "show", "--name-only", "--diff-filter=A", "--format=", commit).split()
        where = f"{commit[:8]} {subject}"
        if not any(p.startswith(APP_CODE) for p in (paths if kind else added)):
            repaired = subject.startswith("fix") and any(p.startswith(TOOLS) for p in paths)
            if commit in excused:
                print(f"named by the Developer in {EXCUSED}: {where}")
            elif repaired and not any(p.startswith(TEST_DIRS) for p in paths):
                out[f"{where}>test"] = "repairs a tool or the Android part and changes no test"
            continue
        if not any(p.startswith(TEST_DIRS) for p in paths):
            out[f"{where}>test"] = "changes the app and no test"
        named = re.findall(r"FEAT-\d{3}", subject)
        if not named:
            out[f"{where}>feature"] = "changes the app and names no feature number"
        for fid in named if kind else ():
            if gap := record_gap(fid, paths, small, new=kind[1] == "feat"):
                out[f"{where}>spec"] = gap
    return out


def record_at(root: Path, commit: str, path: str) -> dict[str, Any]:
    shown = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=root, capture_output=True, text=True, check=False)
    data = json.loads(shown.stdout) if shown.returncode == 0 else {}
    return data if isinstance(data, dict) else {}


def spec_approved(root: Path, commit: str, fid: str) -> bool:
    path = f"docs/specs/{fid}.json"
    shown = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=root, capture_output=True, text=True, check=False)
    if shown.returncode:
        return False
    try:
        data = json.loads(shown.stdout)
    except json.JSONDecodeError:
        data = None
    text = rt.text_of(data) if rt.is_record(data) else shown.stdout
    return re.search(r"^\| Status \| (Approved|Verified) \|", text, re.M) is not None


def open_base(root: Path, commit: str) -> list[str]:
    gate = record_at(root, commit, GATE)
    states = {one["area"]: one.get("lock_state") for one in gate.get("areas", [])}
    out = [f"the design area {area} is not locked" for area in AREAS if states.get(area) != "Frozen"]
    out += [
        f"the design area {area} is not locked" for area in states if area not in AREAS and states[area] != "Frozen"
    ]
    if gate.get("requirements_lock_state") != "Frozen":
        out.append("the requirements are not locked")
    if record_at(root, commit, FOUNDATION).get("lock_state") != "Frozen":
        out.append(f"the foundation is not locked ({FOUNDATION})")
    return out


def early_starts(root: Path, base: str, since: str, begun: set[str]) -> dict[str, str]:
    """The first code of a feature comes after the lock of the base and after the approval of its spec."""
    small = {r["Feature ID"] for r in features(root) if r.get("Size") == "S"}
    started = begun | set(re.findall(r"FEAT-\d{3}", git(root, "log", "--format=%s", base, "--", *APP_CODE)))
    old = set(git(root, "rev-list", since).split())
    out = {}
    for line in git(
        root, "log", "--reverse", "--topo-order", "--no-merges", "--format=%H %s", f"{base}..HEAD", "--", *APP_CODE
    ).splitlines():
        commit, subject = line.split(" ", 1)
        if commit in old:
            continue
        for fid in sorted(set(re.findall(r"FEAT-\d{3}", subject)) - started):
            started.add(fid)
            missing = open_base(root, f"{commit}^")
            if fid not in small and not spec_approved(root, f"{commit}^", fid):
                missing.append(f"docs/specs/{fid}.json is not approved")
            if missing:
                out[f"{commit[:8]} {subject}>start"] = (
                    f"{fid} starts too early. Before its first code: {'; '.join(missing)}"
                )
    return out


def begun_gaps(root: Path, base: str | None, begun: set[str]) -> list[str]:
    order = root / ORDER
    rows = json.loads(order.read_text(encoding="utf-8"))["features"] if order.is_file() else []
    waiting = {row["feature"] for row in rows if row["status"] == "not started"}
    out = [
        f"{fid}: stands in the list of begun features, but {ORDER} says it is not started"
        for fid in sorted(begun & waiting)
    ]
    before = record_at(root, base, BASELINE).get("begun") if base else None
    if before is not None:
        out += [
            f"{fid}: the list of begun features may only get shorter ({BASELINE})"
            for fid in sorted(begun - set(before))
        ]
    return out


def standing_gaps(root: Path) -> dict[str, str]:
    rows, files = matrix_rows(root), test_files(root)
    out = product_gaps(root, set(rows)) | double_words(root)
    texts = {p.stem: rt.text(p) for p in (root / "docs/specs").glob("FEAT-*.json")}
    for fid in sorted(
        {f"FEAT-{n}" for name in files for n in re.findall(r"feat(\d{3})", Path(name).name)} | set(texts)
    ):
        text = texts.get(fid)
        out |= test_gaps(fid, spec_cases(fid, text) if text else None, files)
        if text:
            out |= requirement_gaps(fid, text, set(rows)) | matrix_gaps(fid, rows.get(fid), files)
    return out


def grown(root: Path, base: str, accepted: set[str]) -> set[str]:
    shown = subprocess.run(["git", "show", f"{base}:{BASELINE}"], cwd=root, capture_output=True, text=True, check=False)
    return accepted - set(json.loads(shown.stdout)["accepted"]) if shown.returncode == 0 else set()


def problems(root: Path, base: str | None) -> list[str]:
    baseline = json.loads(read(root, BASELINE))
    accepted = set(baseline["accepted"])
    gaps = standing_gaps(root)
    out = double_numbers(root) + due_now(root, accepted)
    out += [f"{key}: {why}" for key, why in gaps.items() if key not in accepted]
    out += [f"{key}: the gap is closed, take it out of {BASELINE}" for key in sorted(accepted - set(gaps))]
    begun = set(baseline["begun"])
    out += begun_gaps(root, base, begun)
    if base:
        out += lost_numbers(root, base)
        out += [f"{key}: {why}" for key, why in early_starts(root, base, baseline["since"], begun).items()]
        out += [f"{key}: {why}" for key, why in commit_gaps(root, base, baseline["since"]).items()]
        out += [f"{key}: {BASELINE} may only get shorter" for key in sorted(grown(root, base, accepted))]
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Every function has its requirement, test case and test numbers.")
    parser.add_argument("--base", help="also check the new commits since this branch")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    found = problems(args.root, args.base)
    for line in found:
        print(f"ERROR {line}")
    print(f"tracking: {len(found)} error(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
