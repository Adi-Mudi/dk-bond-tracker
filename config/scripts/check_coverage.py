"""At least 80 of 100 changed lines of the engine and the app must be run by a test (step 5 of the build, point 5.5).

Usage: check_coverage.py BASE ENGINE_JSON APP_LCOV. Counts only lines a test can run, of files changed since BASE.
A line taken out with `pragma: no cover` counts as not tested.
Not counted: tests, generated files. A changed code file that no test loads counts as not tested."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

LIMIT = 80
COUNTED = re.compile(r"^(apps/backend/src/.*\.py|apps/frontend/lib/.*\.dart)$")
GENERATED = re.compile(r"/generated/|/l10n/app_localizations|core/theme/app_theme\.dart$|\.(g|freezed)\.dart$")
HIDDEN = re.compile(r"coverage:ignore-(?:line|start|file)|pragma: no cover")
NO_CODE = re.compile(r"^\s*(//.*|#.*|import .*|export .*|part .*|library.*|[\s{}()\[\],;]*)$")


def changed_lines(diff):
    """{file: set of new line numbers} from the text of `git diff -U0`."""
    out, name = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            name = line[6:] if line.startswith("+++ b/") else None
        elif name and (m := re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)):
            first, count = int(m[1]), int(m[2] or 1)
            out.setdefault(name, set()).update(range(first, first + count))
    return {f: n for f, n in out.items() if n and COUNTED.match(f) and not GENERATED.search(f)}


def engine_lines(report):
    """{file: (run, not run)} from the JSON report of coverage.py."""
    files = json.loads(report)["files"].items()
    return {
        "apps/backend/" + f.split("apps/backend/")[-1]: (
            set(v["executed_lines"]),
            {*v["missing_lines"], *v.get("excluded_lines", [])},
        )
        for f, v in files
    }


def app_lines(lcov):
    out, name = {}, None
    for line in lcov.splitlines():
        if line.startswith("SF:"):
            name = "apps/frontend/" + line[3:].split("apps/frontend/")[-1]
            out[name] = (set(), set())
        elif line.startswith("DA:"):
            number, hits = line[3:].split(",")[:2]
            out[name][0 if int(hits) else 1].add(int(number))
    return out


def judge(changed, measured, read):
    """(tested, all, problems by file)."""
    tested = total = 0
    open_lines = {}
    for name, numbers in sorted(changed.items()):
        if name in measured:
            run, missed = measured[name][0] & numbers, measured[name][1] & numbers
        else:
            text = read(name).splitlines()
            run, missed = set(), {n for n in numbers if n <= len(text) and not NO_CODE.match(text[n - 1])}
        tested, total = tested + len(run), total + len(run) + len(missed)
        if missed:
            open_lines[name] = sorted(missed)
    return tested, total, open_lines


def hidden(changed, read):
    """Changed files that take lines out of the count: the report of the app does not even name such lines."""
    return [name for name in sorted(changed) if HIDDEN.search(read(name))]


def main(base, engine, app):
    diff = subprocess.run(["git", "diff", "-U0", "--no-color", base], capture_output=True, text=True, check=True)
    measured = engine_lines(Path(engine).read_text(encoding="utf-8")) | app_lines(Path(app).read_text(encoding="utf-8"))
    if not measured:
        print("coverage: the reports are empty")
        return 1
    changed = changed_lines(diff.stdout)
    if names := hidden(changed, lambda f: Path(f).read_text("utf-8")):
        print("coverage: lines are taken out of the count, write a test instead:", ", ".join(names))
        return 1
    tested, total, open_lines = judge(changed, measured, lambda f: Path(f).read_text("utf-8"))
    share = 100 * tested / total if total else 100
    for name, lines in open_lines.items():
        print(f"  not tested: {name}: {', '.join(map(str, lines[:20]))}")
    result = f"coverage: {tested} of {total} changed lines are tested, {share:.0f}%; at least {LIMIT}% is needed"
    print(result)
    if page := os.environ.get("GITHUB_STEP_SUMMARY"):  # the result page of the run on GitHub
        with open(page, "a", encoding="utf-8") as f:
            f.write(result + "\n")
    return 0 if share >= LIMIT else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
