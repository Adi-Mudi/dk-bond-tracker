"""Code and its records change together: docs/build/change-rules.json says which record belongs to which code.

Usage: check_records.py --rules                          the rule file itself: no dead rule, no code folder without a rule
       check_records.py --pull 571 --base origin/feat    a pull request: every record changed too, or one fixed reason
       check_records.py --release [--write FILE]         every change since the last release, its records and reasons
exit 1: a record is missing. It only reads GitHub.
"""

import argparse
import itertools
import json
import re
import subprocess
import sys
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/versioning"))
import record_text as rt
import release as version

ROOT = Path(__file__).resolve().parents[2]
REPO = "Adi-Mudi/dk-bond-tracker"
RULES = ROOT / "docs/build/change-rules.json"
REASON = re.compile(r"^Records: none, ([a-z ]+?)(?:, read at ([0-9a-f]{7,40}))?\.?\s*$", re.M)
NOTES = re.compile(r"<!--.*?-->", re.S)
TESTS = ("apps/backend/tests/*", "apps/frontend/test/*", "apps/frontend/integration_test/*", "tests/*")
RECORDS = (
    "docs/*",
    "design/*",
    "observability/*",
    "*.md",
    "contracts/changelog.json",
    "contracts/errors.json",
    "contracts/catalog.json",
    "contracts/third_party_contract.json",
    "apps/backend/.env.example",
)
FEATURE = re.compile(r"\bFEAT-\d{3}\b")
IMPORT = re.compile(r"\s*(?:(?:from \S+ )?import .*[^(,]|import '[^']*'.*;|)\s*$")
MERGE = re.compile(r"^Merge pull request #(\d+) ")
RELEASE = re.compile(r"[0-9a-f]+ chore\(release\): \d")


def run(*args):
    out = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)
    if out.returncode:
        raise SystemExit(f"{' '.join(args[:3])}: {out.stderr.strip()}")
    return out.stdout


def pull_of(number):
    return json.loads(run("gh", "api", f"repos/{REPO}/pulls/{number}"))


def fits(path, patterns):
    return any(fnmatchcase(path, one) for one in patterns)


def named(rule):
    return [path for group in rule["records"] for path in group["one_of"]]


def rule_gaps(book, tracked):
    """The rule file against the files that exist."""
    out = []
    for rule in book["rules"]:
        for paths in (rule["when"], named(rule)):
            dead = [one for one in paths if not any(fnmatchcase(f, one) for f in tracked)]
            out += [f"rule {rule['id']}: no file fits {one}; move or remove it" for one in dead]
    held = [one for rule in book["rules"] if "lines" not in rule for one in rule["when"]]
    out += [
        f"{f} is code without a rule: add its folder to docs/build/change-rules.json"
        for f in tracked
        if fits(f, book["code"]) and not fits(f, held)
    ]
    tops = {f.split("/")[0] for f in tracked if "/" in f}
    ruled = {one.split("/")[0] for one in held} | set(book["without_a_rule"])
    return out + [f"the folder {top} has no rule and no reason in docs/build/change-rules.json" for top in tops - ruled]


def lines_of(patch):
    """The changed lines of each file."""
    out, name = {}, ""
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            name = line.rpartition(" b/")[2]
        elif line[:1] in "+-" and not line.startswith(("+++ ", "--- ")):
            out.setdefault(name, []).append(line)
    return out


def only_imports(changed):
    """Nothing but import lines and empty lines: that cannot change what the app does."""
    return bool(changed) and all(IMPORT.match(line[1:]) for line in changed)


def joined(patch):
    """The changed lines of each file; a call that is cut after its bracket stands together with its next line."""
    out, name, last = {}, "", ""
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            name, last = line.rpartition(" b/")[2], ""
        elif line[:1] in "+- " and not line.startswith(("+++ ", "--- ")):
            text = line[1:]
            if line[0] != " ":
                out.setdefault(name, []).append(text)
            if last.rstrip().endswith("(") and line[0] != " ":
                out[name].append(last.rstrip() + text.strip())
            last = text
    return out


def met(book, files, patch, features=None):
    """The rules that this change meets: the code, and the changed records of each group.
    features: the numbers that its commits name; a criterion of another feature does not count."""
    whole = joined(patch)
    lines, out = lines_of(patch), {}
    moved = {f for f in files if only_imports(lines.get(f))}
    for rule in book["rules"]:
        code = [f for f in files if fits(f, rule["when"]) and f not in moved]
        if "lines" in rule:
            code = [f for f in code if any(re.search(rule["lines"], line) for line in whole.get(f, []))]
        if code:
            out[rule["id"]] = (
                code,
                [[f for f in files if counts(f, group, lines, features)] for group in rule["records"]],
            )
    return out


def counts(path, group, lines, features=None):
    """Is it a record of this group, and did a line with a number change where the group asks for one?"""
    if not fits(path, group["one_of"]):
        return False
    if "holds" in group and not any(re.search(group["holds"], line) for line in lines.get(path, [])):
        return False
    if "numbers" not in group:
        return True
    changed = [line for line in lines.get(path, []) if re.search(group["numbers"], line)]
    if features is None:
        return bool(changed)
    of_file = FEATURE.search(path)
    return any(({of_file[0]} if of_file else set(FEATURE.findall(line)[:1])) & features for line in changed)


def reason_gaps(book, given, head, files, changed, subjects):
    """Is the reason one of the list, given for the newest commit, and true?"""
    reason, commit = given
    if reason not in book["reasons"]:
        return [f'"{reason}" is no reason; allowed: {", ".join(book["reasons"])}']
    out = []
    if not commit or not head.startswith(commit):
        out.append(f'the reason was not given for the newest commit: end the line with "read at {head[:7]}"')
    app = [f for f in files if fits(f, book["production"]) and not fits(f, book["not_in_the_app"])]
    if reason != "no visible change" and app:
        out.append(f'"{reason}" is not true: {app[0]} belongs to the app')
    if reason == "record typo only" and (code := [f for f in files if not fits(f, RECORDS)]):
        out.append(f'"{reason}" is not true: {code[0]} is no record')
    if reason == "no visible change":
        visible = [
            f
            for f in files
            if f.startswith(("contracts/openapi", "contracts/paths/", "contracts/schemas/", "db/on-device/v"))
        ]
        out += [f'"{reason}" is not true: {f} is the contract or the database' for f in visible]
        out += [f'"{reason}" is not true: the old test {f} was changed' for f in changed if fits(f, TESTS)]
        out += [f'"{reason}" is not true: {s}' for s in subjects if re.match(r"feat\b", s)]
    return out


def missing(book, files, patch, features=None):
    """Every group of records that did not change with its code."""
    rules = {rule["id"]: rule for rule in book["rules"]}
    return [
        f"{code[0]} changed, its record did not: {' or '.join(group['one_of'])} ({rules[name]['why']})"
        for name, (code, found) in met(book, files, patch, features).items()
        for group, records in zip(rules[name]["records"], found, strict=True)
        if not records
    ]


def change_gaps(book, pull, files, patch, changed, subjects):
    """pull: its text, its newest commit and its labels. An emergency brings its records later (check_change.py --after)."""
    body, head, labels = pull["body"], pull["head"]["sha"], {one["name"] for one in pull["labels"]}
    given = REASON.findall(NOTES.sub("", (body or "").replace("\r\n", "\n")))
    if len(given) > 1:
        return ["the text gives more than one reason"]
    if given and "no-docs" not in labels:
        return ["a reason for no record needs the label no-docs on the pull request"]
    if given:
        return reason_gaps(book, given[0], head, files, changed, subjects)
    if "no-docs" in labels:
        return ['the label no-docs needs its reason in the text: "Records: none, tests only, read at 1a2b3c4"']
    if "emergency" in labels:
        return []
    return missing(book, files, patch, {n for one in subjects for n in FEATURE.findall(one)})


def late_gaps(pull, files, code_of):
    """A pull request of only records, for an issue whose code is merged already: the records came too late."""
    if not files or not all(fits(f, RECORDS) for f in files) or "emergency" in {one["name"] for one in pull["labels"]}:
        return []
    numbers = dict.fromkeys(re.findall(r"#(\d+)\b", NOTES.sub("", pull["body"] or "")))
    return [
        f"the code of #{n} is merged already ({code_of[n]}): its records belong in the same pull request"
        for n in numbers
        if n in code_of
    ]


def merged_code(base):
    """The issues whose commits changed something other than records, up to this point."""
    out = {}
    for one in run(
        "git", "log", "--no-merges", "--since=2026-12-30", "--format=%x1e%h%x1f%B%x1f", "--name-only", base
    ).split("\x1e")[1:]:
        commit, text, files = one.split("\x1f")
        if any(not fits(f, RECORDS) for f in files.split()):
            out |= dict.fromkeys(re.findall(r"#(\d+)\b", text), commit)
    return out


def work(base, head):
    files = run("git", "diff", "--name-only", f"{base}...{head}").splitlines()
    changed = run("git", "diff", "--name-only", "--diff-filter=MDR", f"{base}...{head}").splitlines()
    subjects = run("git", "log", "--no-merges", "--format=%s", f"{base}..{head}").splitlines()
    return files, run("git", "diff", "--unified=1", f"{base}...{head}"), changed, subjects


def check_pull(book, number, base):
    if number < book["first_pull_request"]:
        print(f"#{number} is older than the rule")
        return []
    pull = pull_of(number)
    files, patch, changed, subjects = work(base, "HEAD")
    return change_gaps(book, pull, files, patch, changed, subjects) + late_gaps(pull, files, merged_code(base))


def told(book, pull, files, patch, gaps):
    """One line of the release list."""
    issues = re.findall(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+#(\d+)", pull["body"] or "", re.I)
    given = REASON.findall(NOTES.sub("", (pull["body"] or "").replace("\r\n", "\n")))
    records = sorted({f for _, groups in met(book, files, patch).values() for found in groups for f in found})
    more = f" and {len(records) - 3} more" if len(records) > 3 else ""
    if "emergency" in {one["name"] for one in pull["labels"]}:
        more += " (emergency: its records follow within 2 working days)"
    says = f"no record: {given[0][0]}" if given else ", ".join(records[:3]) + more or "no code with a rule"
    kind = pull["title"].split(":")[0]
    issue = f"issue #{', #'.join(issues)}" if issues else "no issue"
    return {
        "line": f"- #{pull['number']} {kind} · {issue} · {says}" + "".join(f" · MISSING: {one}" for one in gaps),
        "reason": given[0][0] if given else "",
        "issues": issues,
        "records_only": bool(files) and all(fits(f, RECORDS) for f in files),
    }


def late_records(rows):
    """Changes that only bring the record of another change of the same issue."""
    code = {n for row in rows if not row["records_only"] for n in row["issues"]}
    return [row for row in rows if row["records_only"] and set(row["issues"]) & code]


def summary(rows, gaps):
    reasons = Counter(row["reason"] for row in rows if row["reason"])
    count = ", ".join(f"{name} {n}" for name, n in sorted(reasons.items())) or "none"
    late = len(late_records(rows))
    return "\n".join(
        [
            "### Changes and their records",
            "",
            *[row["line"] for row in rows],
            "",
            f"Counted: {len(rows)} changes · without a record, by reason: {count} · records that came later: {late}"
            f" · records missing: {gaps}",
            "",
        ]
    )


def ends_here(line):
    """The last release. A person may merge the pull request of the robot under another title: then its files decide."""
    commit, _, subject = line.partition(" ")
    if RELEASE.match(line) or not MERGE.match(subject):
        return bool(RELEASE.match(line))
    inside = run("git", "log", "-1", "--format=%H %s", f"{commit}^2")
    return bool(RELEASE.match(inside)) and version.is_release(f"{commit}^1", f"{commit}^2")


def check_release(book, write, until="HEAD"):
    log = run("git", "log", "--first-parent", "--format=%H %s", until).splitlines()
    log = list(itertools.takewhile(lambda line: not ends_here(line), log))[::-1]
    rows, out = [], []
    for commit, _, subject in (line.partition(" ") for line in log):
        found = MERGE.match(subject)
        if not found or int(found[1]) < book["first_pull_request"]:
            continue
        pull = pull_of(found[1])
        files, patch, changed, subjects = work(f"{commit}^1", f"{commit}^2")
        gaps = change_gaps(book, pull, files, patch, changed, subjects)
        rows.append(told(book, pull, files, patch, gaps))
        out += [f"#{found[1]}: {one}" for one in gaps]
    text = summary(rows, len(out))
    print(text)
    if write:
        rt.save(Path(write), text)
    return out


def main(argv):
    parser = argparse.ArgumentParser(description="Code and its records change together.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--rules", action="store_true")
    what.add_argument("--pull", type=int)
    what.add_argument("--release", action="store_true")
    parser.add_argument("--base", default="origin/feat")
    parser.add_argument("--write")
    parser.add_argument("--until", default="HEAD", help="with --release: the changes up to this commit")
    args = parser.parse_args(argv)
    book = rt.load(RULES)
    found = rule_gaps(book, run("git", "ls-files").splitlines())
    if args.pull:
        found += check_pull(book, args.pull, args.base)
    elif args.release:
        found += check_release(book, args.write, args.until)
    for one in found:
        print(f"ERROR {one}")
    print(f"record check: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
