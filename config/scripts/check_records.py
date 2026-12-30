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

ROOT = Path(__file__).resolve().parents[2]
REPO = "Adi-Mudi/dk-bond-tracker"
RULES = ROOT / "docs/build/change-rules.json"
REASON = re.compile(r"^Records: none, ([a-z ]+?)(?:, read at ([0-9a-f]{7,40}))?\.?\s*$", re.M)
NOTES = re.compile(r"<!--.*?-->", re.S)
TESTS = ("apps/backend/tests/*", "apps/frontend/test/*", "apps/frontend/integration_test/*", "tests/*")
RECORDS = ("docs/*", "design/*", "observability/*", "*.md")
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


def rule_gaps(book, tracked):
    """The rule file against the files that exist."""
    out = []
    for rule in book["rules"]:
        for kind in ("when", "records"):
            dead = [one for one in rule[kind] if not any(fnmatchcase(f, one) for f in tracked)]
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


def met(book, files, patch):
    """The rules that this change meets, each with its changed records."""
    lines, out = lines_of(patch), {}
    for rule in book["rules"]:
        code = [f for f in files if fits(f, rule["when"])]
        if "lines" in rule:
            code = [f for f in code if any(re.search(rule["lines"], line) for line in lines.get(f, []))]
        if code:
            out[rule["id"]] = (code, [f for f in files if fits(f, rule["records"])])
    return out


def reason_gaps(book, given, head, files, changed, subjects):
    """Is the reason one of the list, given for the newest commit, and true?"""
    reason, commit = given
    if reason not in book["reasons"]:
        return [f'"{reason}" is no reason; allowed: {", ".join(book["reasons"])}']
    out = []
    if not commit or not head.startswith(commit):
        out.append(f'the reason was not given for the newest commit: end the line with "read at {head[:7]}"')
    app = [f for f in files if fits(f, book["production"])]
    if reason != "no visible change" and app:
        out.append(f'"{reason}" is not true: {app[0]} belongs to the app')
    if reason == "record typo only" and (code := [f for f in files if not fits(f, RECORDS)]):
        out.append(f'"{reason}" is not true: {code[0]} is no record')
    if reason == "no visible change":
        out += [f'"{reason}" is not true: the old test {f} was changed' for f in changed if fits(f, TESTS)]
        out += [f'"{reason}" is not true: {s}' for s in subjects if re.match(r"feat\b", s)]
    return out


def change_gaps(book, body, head, files, patch, changed, subjects):
    found = met(book, files, patch)
    given = REASON.findall(NOTES.sub("", (body or "").replace("\r\n", "\n")))
    if len(given) > 1:
        return ["the text gives more than one reason"]
    if given:
        return reason_gaps(book, given[0], head, files, changed, subjects)
    whys = {rule["id"]: rule for rule in book["rules"]}
    return [
        f"{code[0]} changed, its record did not: {' or '.join(whys[name]['records'])} ({whys[name]['why']})"
        for name, (code, records) in found.items()
        if not records
    ]


def work(base, head):
    files = run("git", "diff", "--name-only", f"{base}...{head}").splitlines()
    changed = run("git", "diff", "--name-only", "--diff-filter=MDR", f"{base}...{head}").splitlines()
    subjects = run("git", "log", "--no-merges", "--format=%s", f"{base}..{head}").splitlines()
    return files, run("git", "diff", "--unified=0", f"{base}...{head}"), changed, subjects


def check_pull(book, number, base):
    if number < book["first_pull_request"]:
        print(f"#{number} is older than the rule")
        return []
    pull = pull_of(number)
    if pull["user"]["login"] == "dependabot[bot]":
        print("an update of a library by Dependabot: check_library_changes.py looks at its record")
        return []
    return change_gaps(book, pull["body"], pull["head"]["sha"], *work(base, "HEAD"))


def told(book, pull, files, patch, gaps):
    """One line of the release list."""
    issues = re.findall(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+#(\d+)", pull["body"] or "", re.I)
    given = REASON.findall(NOTES.sub("", (pull["body"] or "").replace("\r\n", "\n")))
    records = sorted({f for _, found in met(book, files, patch).values() for f in found})
    more = f" and {len(records) - 3} more" if len(records) > 3 else ""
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


def check_release(book, write):
    log = run("git", "log", "--first-parent", "--format=%H %s").splitlines()
    log = list(itertools.takewhile(lambda line: not RELEASE.match(line), log))[::-1]
    rows, out = [], []
    for commit, _, subject in (line.partition(" ") for line in log):
        found = MERGE.match(subject)
        if not found or int(found[1]) < book["first_pull_request"]:
            continue
        pull = pull_of(found[1])
        files, patch, changed, subjects = work(f"{commit}^1", f"{commit}^2")
        bot = pull["user"]["login"] == "dependabot[bot]"
        gaps = [] if bot else change_gaps(book, pull["body"], pull["head"]["sha"], files, patch, changed, subjects)
        rows.append(told(book, pull, files, patch, gaps))
        out += [f"#{found[1]}: {one}" for one in gaps]
    text = summary(rows, len(out))
    print(text)
    if write:
        Path(write).write_text(text, encoding="utf-8")
    return out


def main(argv):
    parser = argparse.ArgumentParser(description="Code and its records change together.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--rules", action="store_true")
    what.add_argument("--pull", type=int)
    what.add_argument("--release", action="store_true")
    parser.add_argument("--base", default="origin/feat")
    parser.add_argument("--write")
    args = parser.parse_args(argv)
    book = json.loads(RULES.read_text(encoding="utf-8"))
    found = rule_gaps(book, run("git", "ls-files").splitlines())
    if args.pull:
        found += check_pull(book, args.pull, args.base)
    elif args.release:
        found += check_release(book, args.write)
    for one in found:
        print(f"ERROR {one}")
    print(f"record check: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
