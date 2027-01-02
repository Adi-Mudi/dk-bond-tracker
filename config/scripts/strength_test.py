#!/usr/bin/env python3
"""How strong the engine tests are (test plan 8.5): mutmut plants small changes in the rules, and the tests must notice 70 %.

  strength_test.py                   the rules of every feature
  strength_test.py <pattern>         other files, for example 'backend/src/features/watchlist/service.py'
  strength_test.py fault             nearly all tests are left out: the share must fall below the limit (7.4)

mutmut works in tmp/strength, never in the code itself. It names a changed function by its folder, so the copy lies in
tmp/strength/apps, as in the repository. A change that no test notices runs every test of its function; tests longer than
0.1 s are therefore left out. That can only make the share smaller. Needs .venv; about 10 minutes with 4 processors.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAULT = sys.argv[1:] == ["fault"]
WORK = ROOT / ("tmp/strength-fault" if FAULT else "tmp/strength")
BIN = ROOT / ".venv/bin"
RULES = "backend/src/features/*/rules.py"
LINKS = ("contracts", "db", "design", "docs", "tools", "config", "legacy", "apps/frontend")
LIMIT, LONGEST_S = 70, 0.1
CORES = os.cpu_count() or 1


def share(found):
    """The noticed changes in percent; a change that no test runs through counts as not noticed."""
    return 100 * (found["killed"] + found["timeout"]) / found["total"] if found["total"] else 0.0


def times_of(files):
    run = [BIN / "python", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--durations=0", *files]
    done = subprocess.run(run, cwd=ROOT / "apps", capture_output=True, text=True)
    if done.returncode > 1:  # 1 is a test that failed: mutmut itself starts only when the tests pass
        sys.exit(f"pytest did not run:\n{done.stdout[-3000:]}")
    return re.findall(r"(?m)^([\d.]+)s (?:call|setup|teardown) +(\S+?)(?:\[|\s|$)", done.stdout)


def long_tests():
    files = sorted((ROOT / "apps/backend/tests").glob("test_*.py"), key=lambda one: -one.stat().st_size)
    with ThreadPoolExecutor(CORES) as pool:
        parts = pool.map(times_of, [files[n::CORES] for n in range(CORES)])
        return sorted({name for part in parts for seconds, name in part if float(seconds) > LONGEST_S})


def prepare(pattern, tests):
    shutil.rmtree(WORK, ignore_errors=True)
    (WORK / "apps").mkdir(parents=True)
    for name in LINKS:
        (WORK / name).symlink_to(ROOT / name)
    shutil.copytree(ROOT / "apps/backend", WORK / "from/backend", ignore=shutil.ignore_patterns("__pycache__"))
    settings = {
        "source_paths": ["backend/src"],
        "only_mutate": [pattern],
        "mutants_dir": "../apps",
        "also_copy": [
            f"backend/{one}"
            for one in ("tests", "__init__.py", "pyproject.toml", "requirements-android.lock", "run_dev.py")
        ],
        "pytest_add_cli_args": ["-p", "no:cacheprovider"],
        "pytest_add_cli_args_test_selection": tests,
    }
    lines = [f"{key} = {json.dumps(value)}" for key, value in settings.items()]
    (WORK / "from/pyproject.toml").write_text("\n".join(["[tool.mutmut]", *lines, ""]), encoding="utf-8")


def mutmut(*args, **more):
    return subprocess.run([BIN / "mutmut", *args], cwd=WORK / "from", text=True, **more)


def main():
    asked = sys.argv[1] if len(sys.argv) > 1 else RULES
    if FAULT:
        prepare(RULES, ["backend/tests/test_feat022_ledger.py", "-k", "TC1_"])
    else:
        left_out = long_tests()
        print(f"{len(left_out)} tests longer than {LONGEST_S} s are left out", flush=True)
        # pytest names a test from the folder it takes as the root, with or without backend/
        prepare(asked, ["backend/tests", *(f"--deselect={at}{one}" for one in left_out for at in ("", "backend/"))])
    with (WORK / "run.txt").open("w") as log:
        code = mutmut("run", "--max-children", str(CORES), stdout=log, stderr=log).returncode
    mutmut("export-cicd-stats", capture_output=True)
    result = WORK / "apps/mutmut-cicd-stats.json"
    if code or not result.exists():
        sys.exit("mutmut did not finish:\n" + (WORK / "run.txt").read_text(encoding="utf-8")[-3000:])
    found = json.loads(result.read_text(encoding="utf-8"))
    print(mutmut("results", capture_output=True).stdout)
    print(f"planted changes: {found['total']}, noticed: {share(found):.1f} %, at least {LIMIT} % is needed")
    sys.exit(share(found) < LIMIT)


if __name__ == "__main__":
    main()
