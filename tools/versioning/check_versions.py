#!/usr/bin/env python3
"""Version check for versioned documents (developer rule 2026-12-13).

A versioned document is a tracked JSON file with a top-level "version" or "manifestVersion"
string, or a YAML file with an OpenAPI "info.version". For every such file that a pull request
ADDS or CHANGES (compared with the base branch):

  1. the version must change when the content changes;
  2. the new version must be  MAJOR.MINOR.PATCH+suffix   e.g. 1.1.0+db-changelog-paths-added
  3. the number must be higher than the base version (old "v1.1" / "1.6" read as 1.1.0 / 1.6.0);
  4. the suffix names the change: lower-case words joined by "-", 2 to 8 words, at most 60
     characters, and at least 2 words that are not vague (update, fix, changes, misc, wip, ...).

Files the PR does not touch keep their current version until their next change.
Excluded: legacy/, node_modules/, tools/package.json, tools/package-lock.json (npm owns those).

Usage:  python3 tools/versioning/check_versions.py --base origin/feat      (CI)
        python3 tools/versioning/check_versions.py --self-test
"""
import argparse
import json
import re
import subprocess
import sys

EXCLUDE_PREFIX = ("legacy/", "legacy2/")
EXCLUDE_FILES = {"tools/package.json", "tools/package-lock.json"}
VAGUE = {
    "update", "updates", "updated", "updating", "fix", "fixes", "fixed", "change", "changes", "changed",
    "misc", "wip", "minor", "major", "patch", "tweak", "tweaks", "edit", "edits", "edited", "stuff",
    "temp", "tmp", "test", "testing", "new", "latest", "final", "version", "bump", "various", "small",
    "some", "more", "other", "cleanup", "clean", "improve", "improved", "improvements", "work",
    "draft", "sync", "refresh", "again", "v", "file", "files", "doc", "docs", "and", "the", "of", "to",
}
NEW = re.compile(r"^(\d+)\.(\d+)\.(\d+)\+([a-z0-9]+(?:-[a-z0-9]+)*)$")
OLD = re.compile(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[+-].*)?$")


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def read_version(text, path):
    """The version string of a document, or None when the file carries none."""
    if text is None:
        return None
    if path.endswith(".json"):
        try:
            d = json.loads(text)
        except ValueError:
            return None
        if isinstance(d, dict):
            for k in ("version", "manifestVersion"):
                if isinstance(d.get(k), str):
                    return d[k]
        return None
    m = re.search(r"^info:\s*\n(?:[ \t]+.*\n)*?[ \t]+version:[ \t]*[\"']?([^\"'\n]+?)[\"']?[ \t]*$", text, re.M)
    return m.group(1).strip() if m else None


def number(v):
    m = NEW.match(v) or OLD.match(v)
    if not m:
        return None
    return tuple(int(x or 0) for x in m.groups()[:3])


def suffix_problem(s):
    words = s.split("-")
    if not 2 <= len(words) <= 8:
        return f"suffix '{s}' has {len(words)} word(s); use 2 to 8 words that name the change"
    if len(s) > 60:
        return f"suffix '{s}' is longer than 60 characters"
    specific = [w for w in words if w not in VAGUE and not w.isdigit()]
    if len(specific) < 2:
        return (f"suffix '{s}' is vague; name WHAT changed with at least 2 specific words "
                f"(e.g. glossary-terms-added, payment-exit-rule) — vague words: {', '.join(w for w in words if w in VAGUE) or 'numbers only'}")
    return None


def check_one(path, old_text, new_text):
    """Problems for one file (empty list = fine)."""
    new_v = read_version(new_text, path)
    if new_v is None:
        return []                                   # not a versioned document
    old_v = read_version(old_text, path)
    if old_text is not None and old_text == new_text:
        return []
    if old_v is not None and new_v == old_v:
        return [f"{path}: content changed but the version is still '{old_v}' — raise it to MAJOR.MINOR.PATCH+suffix"]
    m = NEW.match(new_v)
    if not m:
        return [f"{path}: version '{new_v}' must look like MAJOR.MINOR.PATCH+suffix, e.g. 1.2.0+payment-exit-rule-added"]
    out = []
    p = suffix_problem(m.group(4))
    if p:
        out.append(f"{path}: {p}")
    if old_v is not None:
        o, n = number(old_v), number(new_v)
        if o is not None and n <= o:
            out.append(f"{path}: version {'.'.join(map(str, n))} is not higher than the base version '{old_v}'")
    return out


def changed_files(base):
    names = git("diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD")
    if names is None:
        sys.exit(f"cannot diff against '{base}' — fetch it first (actions/checkout with fetch-depth: 0)")
    return [n for n in names.split() if n.endswith((".json", ".yaml", ".yml"))
            and not n.startswith(EXCLUDE_PREFIX) and n not in EXCLUDE_FILES and "node_modules/" not in n]


def self_test():
    j = lambda v, body="a": json.dumps({"version": v, "body": body})
    cases = [
        (j("v1.1"), j("1.2.0+glossary-terms-added", "b"), True),
        (j("v1.1"), j("v1.1", "b"), False),                                   # content changed, version same
        (j("v1.1"), j("1.2.0", "b"), False),                                  # no suffix
        (j("v1.1"), j("1.2.0+update", "b"), False),                           # vague
        (j("v1.1"), j("1.2.0+fix-changes", "b"), False),                      # vague words only
        (j("v1.1"), j("1.2.0+fix-glossary-typo", "b"), True),
        (j("1.6"), j("1.5.0+rule-wording-aligned", "b"), False),              # lower
        (j("0.9.0"), j("0.10.0+payment-exit-rule-added", "b"), True),
        (None, j("1.0.0+first-data-source-register"), True),                  # new file
        (None, j("1.0.0+x"), False),                                          # one word
        (j("1.0.0"), j("1.0.0"), True),                                       # unchanged
        ('{"no": "version"}', '{"no": "versions"}', True),                    # not versioned
        ("openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.2.9\n", "openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.3.0+feedback-retry-operation\n", True),
        ("openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.2.9\n", "openapi: 3.1.0\ninfo:\n  title: u\n  version: 0.2.9\n", False),
    ]
    bad = 0
    for i, (o, n, ok) in enumerate(cases, 1):
        path = "x.yaml" if n.startswith("openapi") else "x.json"
        got = not check_one(path, o, n)
        if got != ok:
            bad += 1
            print(f"self-test case {i}: expected {'pass' if ok else 'fail'}, got {'pass' if got else 'fail'}: {check_one(path, o, n)}")
    print(f"self-test · {len(cases)} cases · failures {bad}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/feat")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    problems = []
    files = changed_files(a.base)
    for f in files:
        problems += check_one(f, git("show", f"{a.base}:{f}"), open(f, encoding="utf-8").read())
    for p in problems:
        print("::error::" + p if "GITHUB_ACTIONS" in __import__("os").environ else "ERROR " + p)
    print(f"version-check: {len(files)} versioned-file candidate(s) changed vs {a.base} · {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
