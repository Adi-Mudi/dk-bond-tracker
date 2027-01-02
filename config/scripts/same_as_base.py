#!/usr/bin/env python3
"""Is feat the same as the tested base after the last landing? Code byte for byte; records without number, day and sum.

Usage: same_as_base.py BASE FEAT (exit 1 when something differs)"""

import re
import subprocess
import sys

B, F = sys.argv[1:]


def git(*a, must=True):
    return subprocess.run(["git", *a], check=must, capture_output=True, text=True).stdout


REC = re.compile(r"(docs|design|observability|contracts)/")
WRITTEN = re.compile(
    r"CHANGELOG\.md|docs/records\.json|docs/release/|docs/planning/(phone-speed|traceability-matrix)\.json|.*/locks?/|.*lock(-record)?\.json|.*evidence-manifest\.json|design/db/verification/"
)


def bare(t):
    return re.sub(
        r'\b\d+\.\d+\.\d+(-dev\.\d+)?\b|\b20\d\d-\d\d-\d\d\b|\b[0-9a-f]{64}\b|\s*"versionStage": "[^"]*",?',
        "",
        t,
    )


code = text = 0
written = []
for f in git("diff", "--name-only", "--no-renames", B, F).split("\n")[:-1]:
    if WRITTEN.match(f):
        written.append(f)
    elif not REC.match(f):
        code += 1
        print("CODE  ", f)
    elif bare(git("show", f"{B}:{f}", must=False)) != bare(git("show", f"{F}:{f}", must=False)):
        text += 1
        print("RECORD", f)
print(f"{code} code files and {text} records differ; {len(written)} written by programs: read these by make check")
sys.exit(bool(code or text))
