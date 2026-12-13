#!/usr/bin/env python3
"""Automatic version + release notes (developer rule 2026-12-13, industry practice).

Standards followed:
  * Semantic Versioning 2.0.0 — MAJOR.MINOR.PATCH; "+suffix" is SemVer build metadata (ignored for ordering).
  * Conventional Commits 1.0.0 — "feat: ..." -> MINOR, "fix: ..." -> PATCH, "feat!: ..." or a
    "BREAKING CHANGE:" footer -> MAJOR; other types (docs, chore, ci, refactor, test, ...) make no release.
  * Keep a Changelog 1.1.0 — CHANGELOG.md, newest first, Added / Changed / Fixed / Removed sections.
  * Annotated, never-reused tags. No leading "v" (one style, version first).

Tag = VERSION+suffix only, e.g. 1.2.0+payment-exit-rule. The suffix names the main change: it is
taken from the description of the most important commit (breaking > feat > fix).

Usage:
  python3 tools/versioning/release.py                # dry run: show the next version and notes
  python3 tools/versioning/release.py --apply        # write CHANGELOG.md, commit, create the tag
  python3 tools/versioning/release.py --check-tag 1.2.0+payment-exit-rule
  python3 tools/versioning/release.py --check-commit "feat(db): add payment exit rule"
  python3 tools/versioning/release.py --self-test
"""
import argparse
import datetime
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_versions import NEW, suffix_problem  # noqa: E402

TAG_RX = re.compile(r"^(\d+)\.(\d+)\.(\d+)\+[a-z0-9]+(?:-[a-z0-9]+)*$")
CC_RX = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?: (?P<desc>\S.*)$")
TYPES = {"feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"}
SECTION = {"feat": "Added", "fix": "Fixed", "perf": "Changed", "refactor": "Changed", "revert": "Removed"}
CHANGELOG = "CHANGELOG.md"
RELEASE_PREFIX = "chore(release):"


def git(*a, check=True):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"git {' '.join(a)} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def check_tag(name):
    """None when the tag name is VERSION+clear-suffix, else the reason."""
    if not TAG_RX.match(name):
        return f"tag '{name}' must be MAJOR.MINOR.PATCH+suffix (version first, no 'v', no branch names), e.g. 1.2.0+payment-exit-rule"
    return suffix_problem(name.split("+", 1)[1])


def parse_commit(subject, body=""):
    """(type, scope, breaking, description) or None when the subject is not a Conventional Commit."""
    m = CC_RX.match(subject.strip())
    if not m or m["type"] not in TYPES:
        return None
    breaking = bool(m["bang"]) or bool(re.search(r"^BREAKING[ -]CHANGE: ", body or "", re.M))
    return m["type"], m["scope"], breaking, m["desc"].strip()


def check_commit(subject):
    if subject.startswith(("Merge ", "Revert \"")):
        return None
    if parse_commit(subject) is None:
        return (f"commit '{subject[:70]}' is not a Conventional Commit — start with a type: "
                f"feat: / fix: / docs: / chore: / ci: / refactor: / test: (add ! for a breaking change)")
    return None


def last_version():
    """(tag or None, (major, minor, patch)) — newest VERSION+suffix tag reachable from HEAD, else CHANGELOG."""
    tags = [t for t in git("tag", "--merged", "HEAD").split() if TAG_RX.match(t)]
    if tags:
        best = max(tags, key=lambda t: tuple(map(int, TAG_RX.match(t).groups())))
        return best, tuple(map(int, TAG_RX.match(best).groups()))
    m = re.search(r"^## \[(\d+)\.(\d+)\.(\d+)\]", open(CHANGELOG).read(), re.M)
    return None, tuple(map(int, m.groups())) if m else (0, 0, 0)


def commits_since(tag):
    rng = f"{tag}..HEAD" if tag else "HEAD"
    raw = git("log", "--no-merges", "--format=%h%x1f%s%x1f%b%x1e", rng)
    out = []
    for rec in filter(None, (r.strip() for r in raw.split("\x1e"))):
        h, s, b = (rec.split("\x1f") + ["", ""])[:3]
        if s.startswith(RELEASE_PREFIX):
            continue
        p = parse_commit(s, b)
        if p:
            out.append((h, *p))
    return out


def slug(text, limit=6):
    words = re.sub(r"[^a-z0-9]+", " ", text.lower()).split()
    return "-".join(words[:limit])


def plan(commits, current):
    if not commits:
        return None
    rank = lambda c: 3 if c[3] else {"feat": 2, "fix": 1}.get(c[1], 0)
    top = max(rank(c) for c in commits)
    if top == 0:
        return None                                            # docs/chore/ci only: no release
    ma, mi, pa = current
    version = (ma + 1, 0, 0) if top == 3 else (ma, mi + 1, 0) if top == 2 else (ma, mi, pa + 1)
    main = next(c for c in commits if rank(c) == top)          # newest most important commit
    suffix = slug(main[4])
    problem = suffix_problem(suffix)
    if problem:
        sys.exit(f"cannot name the release: the main commit '{main[1]}: {main[4]}' gives suffix '{suffix}' — {problem}. "
                 f"Write a clearer commit description.")
    groups = {}
    for h, t, scope, brk, desc in commits:
        sec = "Changed" if brk else SECTION.get(t)
        if sec:
            groups.setdefault(sec, []).append(f"- {'**BREAKING** ' if brk else ''}{f'{scope}: ' if scope else ''}{desc} ({h})")
    return f"{'.'.join(map(str, version))}+{suffix}", groups


def notes_text(tag, groups, date):
    lines = [f"## [{tag.split('+')[0]}] - {date} — {tag}", ""]
    for sec in ("Changed", "Added", "Removed", "Fixed"):
        if sec in groups:
            lines += [f"### {sec}", "", *groups[sec], ""]
    return "\n".join(lines)


def write_changelog(entry):
    text = open(CHANGELOG).read()
    m = re.search(r"^## \[", text, re.M)
    head, rest = (text[:m.start()], text[m.start():]) if m else (text.rstrip() + "\n\n", "")
    m = re.search(r"^## \[Unreleased\]\n((?:(?!^## ).*\n?)*)", rest, re.M)
    carried = m.group(1).strip() if m else ""                  # hand-written notes move into this release
    if m:
        rest = rest[:m.start()] + rest[m.end():]
    entry = entry.rstrip() + ("\n\n" + carried if carried else "") + "\n"
    open(CHANGELOG, "w").write(head + "## [Unreleased]\n\n" + entry + "\n" + rest.lstrip("\n"))


def self_test():
    bad = 0
    def eq(a, b, what):
        nonlocal bad
        if a != b:
            bad += 1; print(f"self-test {what}: got {a!r}, want {b!r}")
    eq(check_tag("1.2.0+payment-exit-rule"), None, "good tag")
    eq(bool(check_tag("db-baseline-1.2.0+x-y")), True, "name before version")
    eq(bool(check_tag("v1.2.0+payment-exit-rule")), True, "v prefix")
    eq(bool(check_tag("1.2.0")), True, "no suffix")
    eq(bool(check_tag("1.2.0+update")), True, "vague suffix")
    eq(parse_commit("feat(db): add payment exit rule")[:3], ("feat", "db", False), "feat")
    eq(parse_commit("fix!: drop old column")[2], True, "bang breaking")
    eq(parse_commit("refactor: x", "BREAKING CHANGE: api")[2], True, "footer breaking")
    eq(parse_commit("db-claude: CR-011 fixes"), None, "not conventional")
    eq(check_commit("Merge pull request #1 from x"), None, "merge allowed")
    c = [("a1", "fix", None, False, "correct seed priority order"), ("b2", "feat", "db", False, "add payment exit rule"),
         ("c3", "docs", None, False, "explain tags")]
    eq(plan(c, (1, 1, 0))[0], "1.2.0+add-payment-exit-rule", "minor bump + suffix from feat")
    eq(plan([c[0]], (1, 1, 0))[0], "1.1.1+correct-seed-priority-order", "patch bump")
    eq(plan([("d4", "feat", None, True, "remove legacy routes")], (1, 1, 0))[0], "2.0.0+remove-legacy-routes", "major bump")
    eq(plan([c[2]], (1, 1, 0)), None, "docs only: no release")
    print(f"self-test · 14 checks · failures {bad}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--check-tag")
    ap.add_argument("--check-commit")
    ap.add_argument("--notes-file", help="with --apply: also write the release notes here (for the GitHub Release)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.check_tag:
        p = check_tag(a.check_tag); print(p or f"tag OK: {a.check_tag}"); return 1 if p else 0
    if a.check_commit:
        p = check_commit(a.check_commit); print(p or "commit OK"); return 1 if p else 0
    tag, current = last_version()
    commits = commits_since(tag)
    pl = plan(commits, current)
    if not pl:
        print(f"no release: {len(commits)} conventional commit(s) since {tag or 'CHANGELOG ' + '.'.join(map(str, current))}, none is feat/fix/breaking")
        return 0
    new_tag, groups = pl
    entry = notes_text(new_tag, groups, datetime.date.today().isoformat())
    print(f"next release: {new_tag} (after {tag or '.'.join(map(str, current))})\n\n{entry}")
    if a.apply:
        assert not check_tag(new_tag), check_tag(new_tag)
        write_changelog(entry)
        git("add", CHANGELOG)
        git("commit", "-m", f"{RELEASE_PREFIX} {new_tag}")
        git("tag", "-a", new_tag, "-m", f"{new_tag}\n\n{entry}")
        if a.notes_file:
            open(a.notes_file, "w").write(entry)
        print(f"created commit + tag {new_tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
