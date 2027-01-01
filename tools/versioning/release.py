#!/usr/bin/env python3
"""Automatic version + release notes (developer rule 2026-12-13, industry practice).

Standards followed:
  * Semantic Versioning 2.0.0 — MAJOR.MINOR.PATCH; "+suffix" is SemVer build metadata (ignored for ordering).
  * Conventional Commits 1.0.0 — "feat: ..." -> MINOR, "fix: ..." -> PATCH, "feat!: ..." or a
    "BREAKING CHANGE:" footer -> MAJOR; other types (docs, chore, ci, refactor, test, ...) -> PATCH
    (developer rule 2026-12-17: every merge into feat gets a VERSION+suffix tag).
  * Keep a Changelog 1.1.0 — CHANGELOG.md, newest first, Added / Changed / Fixed / Removed sections.
  * Annotated, never-reused tags. No leading "v" (one style, version first).

Tag = VERSION+suffix only, e.g. 1.2.0+payment-exit-rule. The suffix names the main change: it is
taken from the description of the most important commit (breaking > feat > fix > newest other).

Document versions (developer rule 2026-12-15): a working branch writes MAJOR.MINOR.PATCH-dev.N+suffix
in each versioned document it changes (SemVer pre-release; the number is raised once per branch, the
counter N on every later commit). When the branch lands on feat, --apply first FINALIZES every such
document: "-dev.N" is removed (1.5.0-dev.3+x -> 1.5.0+x); if feat already holds that number or a
higher one (another branch landed first), the same kind of raise is applied to feat's version instead
(minor 1.5.0 over 1.5.0 -> 1.6.0). The finalize changes go into the chore(release) commit, so branches
never race for a final number.

Usage:
  python3 tools/versioning/release.py                # dry run: show the next version and notes
  python3 tools/versioning/release.py --apply        # write CHANGELOG.md, commit, create the tag
  python3 tools/versioning/release.py --check-tag 1.2.0+payment-exit-rule
  python3 tools/versioning/release.py --check-commit "feat(db): add payment exit rule"
  python3 tools/versioning/release.py --is-release origin/feat     # is HEAD exactly the release that this program makes?
  python3 tools/versioning/release.py --self-test
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import record_version as rv  # noqa: E402
from check_versions import NEW, DEV, EXCLUDE_FILES, EXCLUDE_PREFIX, number, read_version, suffix_problem  # noqa: E402

TAG_RX = re.compile(r"^(\d+)\.(\d+)\.(\d+)\+[a-z0-9]+(?:-[a-z0-9]+)*$")
CC_RX = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?: (?P<desc>\S.*)$")
TYPES = {"feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"}
SECTION = {"feat": "Added", "fix": "Fixed", "perf": "Changed", "refactor": "Changed", "revert": "Removed"}
CHANGELOG = "CHANGELOG.md"
CONTRACT = "contracts/openapi.yaml"
API_CLIENT = "apps/frontend/lib/core/network/generated/engine_api.dart"
AUDIT = "design/db/verification/config-audit.json"   # holds the sums of files that the release changes, and its own version
LIST = "docs/records.json"
RELEASE_PREFIX = "chore(release):"
SUBJECT_MAX = 72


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
    if len(subject) > SUBJECT_MAX and not subject.startswith(RELEASE_PREFIX):
        return f"commit '{subject[:70]}…' has {len(subject)} characters; at most {SUBJECT_MAX} (say the rest in the body)"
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
    raw = git("log", "--no-merges", "--abbrev=9", "--format=%h%x1f%s%x1f%b%x1e", rng)   # a fixed length: every copy writes the same
    out = []
    for rec in filter(None, (r.strip() for r in raw.split("\x1e"))):
        h, s, b = (rec.split("\x1f") + ["", ""])[:3]
        if s.startswith(RELEASE_PREFIX):
            continue
        p = parse_commit(s, b)
        if p:
            out.append((h, *p))
    return out


JOINERS = {"and", "or", "the", "of", "to", "for", "with", "in", "on", "a", "an", "into", "from", "by"}


def slug(text, limit=6):
    words = re.sub(r"[^a-z0-9]+", " ", text.lower()).split()[:limit]
    while len(words) > 2 and words[-1] in JOINERS:              # never end a name on "and", "into", ...
        words.pop()
    return "-".join(words)


def plan(commits, current):
    if not commits:
        return None
    rank = lambda c: 3 if c[3] else {"feat": 2, "fix": 1}.get(c[1], 0)
    top = max(rank(c) for c in commits)                        # 0 = docs/chore/ci only: PATCH (every merge is tagged)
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
        sec = "Changed" if brk else SECTION.get(t, "Changed" if top == 0 else None)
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


def next_free(dev_num, prev_num):
    """Final number for a -dev.N document: its own number, unless feat already holds that number or a
    higher one; then the same kind of raise (patch / minor / major, read from the branch number)
    is applied to feat's number."""
    if prev_num is None or dev_num > prev_num:
        return dev_num
    ma, mi, pa = prev_num
    if dev_num[2]:
        return (ma, mi, pa + 1)
    if dev_num[1]:
        return (ma, mi + 1, 0)
    return (ma + 1, 0, 0)


def set_version(text, path, old, new):
    """The document text with its own version `old` replaced by `new`; one deeper inside stays."""
    if path.endswith(".json"):
        if read_version(text, path) != old:
            sys.exit(f"finalize: cannot find version '{old}' in {path}")
        return rv.put(text, new, three=not path.startswith(rv.ONE_WORD))
    rx = re.compile(r"(^info:\s*\n(?:[ \t]+.*\n)*?[ \t]+version:[ \t]*[\"']?)" + re.escape(old), re.M)
    out, n = rx.subn(lambda m: m.group(1) + new, text, count=1)
    if n != 1:
        sys.exit(f"finalize: cannot find version '{old}' in {path}")
    return out


def finalize(before):
    """Remove -dev.N from every versioned document on HEAD; returns [(path, old, new)]."""
    done = []
    for path in git("ls-files", "*.json", "*.yaml", "*.yml").split():
        if path.startswith(EXCLUDE_PREFIX) or path in EXCLUDE_FILES or "node_modules/" in path:
            continue
        text = open(path, encoding="utf-8").read()
        v = read_version(text, path)
        m = DEV.match(v or "")
        if not m:
            continue
        prev = read_version(git("show", f"{before}:{path}", check=False) or None, path) if before else None
        # a -dev.N version on feat was never finalized (e.g. an earlier release run failed): it holds no number
        prev_num = number(prev) if prev and not DEV.match(prev) else None
        final = next_free(tuple(map(int, m.groups()[:3])), prev_num)
        new = f"{'.'.join(map(str, final))}+{m.group(5)}"
        open(path, "w", encoding="utf-8").write(set_version(text, path, v, new))
        done.append((path, v, new))
    return done


def version_at(commit):
    """The newest version in CHANGELOG.md of that commit, with its text."""
    found = re.search(r"^## \[\d[^\n]* — (\S+)$.*?(?=^## \[|\Z)", git("show", f"{commit}:{CHANGELOG}", check=False), re.M | re.S)
    return (found[1], found[0].strip()) if found else (None, "")


def last_release(ref="HEAD"):
    """The version on top of CHANGELOG.md and the commit that brought it; a line that was taken back again is no release.
    The title of a merge does not count, because a person may merge under any title."""
    tag = version_at(ref)[0]
    changed = set(git("log", "--first-parent", "-m", "--format=%H", ref, "--", CHANGELOG).splitlines())
    for line in git("log", "--first-parent", "--format=%H %s", ref).splitlines():
        commit, _, subject = line.partition(" ")
        if subject.startswith(f"{RELEASE_PREFIX} finalize"):
            return commit, None
        if tag and commit in changed and version_at(commit)[0] == tag:
            before = git("show", f"{commit}^1:{CHANGELOG}", check=False).splitlines()
            if not any(line.startswith("## [") and line.endswith(f" — {tag}") for line in before):
                return commit, tag
    return None, None


def is_release(base, head):
    """Does head hold exactly what this program makes from base? The program of base makes it. The checks also
    start this comparison from the base (version-check.yml, tracking-check.yml), so a change of this file cannot judge itself."""
    written = re.search(r"^## \[\d+\.\d+\.\d+\] - (\d{4}-\d{2}-\d{2})", git("show", f"{head}:{CHANGELOG}", check=False), re.M)
    if not written:
        return False
    with tempfile.TemporaryDirectory() as folder:
        copy = os.path.join(folder, "copy")
        git("worktree", "add", "--detach", copy, base)
        try:
            made = subprocess.run([sys.executable, "-B", "tools/versioning/release.py", "--apply", "--since-release", "--stage-only",
                                   "--date", written[1]], cwd=copy, capture_output=True, text=True)
            tree = subprocess.run(["git", "write-tree"], cwd=copy, capture_output=True, text=True).stdout.strip()
        finally:
            git("worktree", "remove", "--force", copy)
    return made.returncode == 0 and tree == git("rev-parse", f"{head}^{{tree}}") != git("rev-parse", f"{base}^{{tree}}")


def refresh_client(old, new):
    text = open(API_CLIENT, encoding="utf-8").read()
    line = "const contractVersion = '{}';"
    if text.count(line.format(old)) != 1:
        sys.exit(f"finalize: {API_CLIENT} does not hold the contract version {old}")
    open(API_CLIENT, "w", encoding="utf-8").write(text.replace(line.format(old), line.format(new)))
    git("add", "-u", "--", API_CLIENT)


def refresh_lists(day):
    """The tools count the version from origin/feat and take the day of today. is_release makes the same files again when
    feat already holds them, perhaps on another day; so here both come from HEAD and from the day of the release."""
    for tool in ("gen_docs", "config_audit"):
        subprocess.run([sys.executable, "-B", f"tools/db-design/{tool}.py"], check=True, stdout=subprocess.DEVNULL)
    old = git("show", f"HEAD:{AUDIT}", check=False)
    if old and Path(AUDIT).read_text(encoding="utf-8").strip() != old:
        major, minor, _ = number(rv.read(old))
        text = rv.put(Path(AUDIT).read_text(encoding="utf-8"), f"{major}.{minor + 1}.0+{json.loads(old)['versionNote']}")
        Path(AUDIT).write_text(rv.put_day(text, day), encoding="utf-8")
        list_day(AUDIT, day)
    git("add", "-u", "--", "design/db")


def list_day(path, day):
    """The list of all documents says the same day; its own version goes up when finalize did not raise it already."""
    text = Path(LIST).read_text(encoding="utf-8")
    new, rows = re.subn(rf'(\["{re.escape(path)}", "[^"]*", ")[^"]*"', rf'\g<1>{day}"', text)
    if rows != 1:
        sys.exit(f"finalize: {path} does not stand once in {LIST}")
    now = rv.read(text)
    if new != text and now == rv.read(git("show", f"HEAD:{LIST}")):
        major, minor, patch = number(now)
        new = rv.put(new, f"{major}.{minor}.{patch + 1}+{json.loads(text)['versionNote']}")
    Path(LIST).write_text(new, encoding="utf-8")
    git("add", "-u", "--", LIST)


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
    eq(check_commit("fix: " + "x" * 67), None, "72 characters allowed")
    eq(check_commit("fix: " + "x" * 68) is None, False, "73 characters refused")
    c = [("a1", "fix", None, False, "correct seed priority order"), ("b2", "feat", "db", False, "add payment exit rule"),
         ("c3", "docs", None, False, "explain tags")]
    eq(plan(c, (1, 1, 0))[0], "1.2.0+add-payment-exit-rule", "minor bump + suffix from feat")
    eq(plan([c[0]], (1, 1, 0))[0], "1.1.1+correct-seed-priority-order", "patch bump")
    eq(plan([("d4", "feat", None, True, "remove legacy routes")], (1, 1, 0))[0], "2.0.0+remove-legacy-routes", "major bump")
    eq(plan([c[2]], (1, 1, 0))[0].split("+")[0], "1.1.1", "docs only: patch release (every merge is tagged)")
    eq(next_free((1, 5, 0), (1, 4, 3)), (1, 5, 0), "finalize keeps a free number")
    eq(next_free((1, 5, 0), (1, 5, 0)), (1, 6, 0), "finalize: minor taken -> next minor")
    eq(next_free((1, 4, 4), (1, 4, 4)), (1, 4, 5), "finalize: patch taken -> next patch")
    eq(next_free((2, 0, 0), (2, 1, 0)), (3, 0, 0), "finalize: major taken -> next major")
    eq(next_free((1, 0, 0), None), (1, 0, 0), "finalize: new document")
    eq(set_version('{\n  "id": "x",\n  "version": "1.5.0",\n  "versionStage": "dev.2",\n  "versionNote": "a-b"\n}', "x.json", "1.5.0-dev.2+a-b", "1.6.0+a-b"),
       '{\n  "id": "x",\n  "version": "1.6.0",\n  "versionNote": "a-b"\n}', "finalize JSON")
    eq(set_version('{"version": "1.5.0-dev.2+a-b"}', "contracts/x.json", "1.5.0-dev.2+a-b", "1.5.0+a-b"), '{"version": "1.5.0+a-b"}', "finalize a locked folder")
    eq(set_version("openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.3.2-dev.1+a-b\n", "x.yaml", "0.3.2-dev.1+a-b", "0.3.2+a-b"),
       "openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.3.2+a-b\n", "finalize OpenAPI")
    eq(slug("data-access split into repositories and services"), "data-access-split-into-repositories", "name drops a trailing joiner")
    eq(set_version('{"items": [{"version": "1.0.0-dev.1+a-b"}], "version": "1.0.0-dev.1+a-b"}', "x.json", "1.0.0-dev.1+a-b", "1.0.0+a-b"),
       '{"items": [{"version": "1.0.0-dev.1+a-b"}], "version": "1.0.0", "versionNote": "a-b"}', "finalize JSON top-level only")
    eq(set_version('{"note": "a \\"q b", "sub": {"version": "1.0.0-dev.1+x-y"}, "version": "1.0.0-dev.1+x-y"}', "x.json", "1.0.0-dev.1+x-y", "1.0.0+x-y"),
       '{"note": "a \\"q b", "sub": {"version": "1.0.0-dev.1+x-y"}, "version": "1.0.0", "versionNote": "x-y"}', "finalize JSON after an escaped quote")
    eq(rv.depth('{"a": "x\\\\", "b": {', 30), 2, "escaped backslash closes nothing")
    print(f"self-test · 26 checks · failures {bad}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--check-tag")
    ap.add_argument("--check-commit")
    ap.add_argument("--notes-file", help="with --apply: also write the release notes here (for the GitHub Release)")
    ap.add_argument("--before", help="with --apply: the feat commit before this push (finalize compares with it)")
    ap.add_argument("--since-release", action="store_true", help="with --apply: finalize compares with the last release")
    ap.add_argument("--no-tag", action="store_true", help="with --apply: the tag comes after the merge (robot.py)")
    ap.add_argument("--stage-only", action="store_true", help="with --apply: no commit and no tag, the files are only prepared")
    ap.add_argument("--date", help="the day in CHANGELOG.md; without it today")
    ap.add_argument("--is-release", metavar="BASE", help="exit 0 when HEAD holds exactly the release made from BASE")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.check_tag:
        p = check_tag(a.check_tag); print(p or f"tag OK: {a.check_tag}"); return 1 if p else 0
    if a.check_commit:
        p = check_commit(a.check_commit); print(p or "commit OK"); return 1 if p else 0
    if a.is_release:
        found = is_release(git("merge-base", a.is_release, "HEAD"), "HEAD")
        print("exactly the release of the version program" if found else "not a release of the version program")
        return 0 if found else 1
    finalized = []
    day = a.date or datetime.datetime.now(datetime.UTC).date().isoformat()
    if a.apply:
        before = last_release()[0] if a.since_release else a.before if a.before and set(a.before) != {"0"} else (git("rev-parse", "HEAD^1", check=False) or None)
        finalized = finalize(before)
        for path, old, new in finalized:
            print(f"finalized {path}: {old} -> {new}")
            git("add", "-u", "--", path)  # -u: these are tracked; plain add exits 1 for files under an ignored folder (docs/)
            if path == CONTRACT:
                refresh_client(old, new)
        if finalized:
            refresh_lists(day)
    tag, current = last_version()
    commits = commits_since(tag)
    pl = plan(commits, current)
    if not pl:
        print(f"no release: {len(commits)} conventional commit(s) since {tag or 'CHANGELOG ' + '.'.join(map(str, current))}, none is feat/fix/breaking")
        if finalized and not a.stage_only:
            git("commit", "-m", f"{RELEASE_PREFIX} finalize {len(finalized)} document version(s)")
            print(f"created commit: {len(finalized)} document version(s) finalized")
        return 0
    new_tag, groups = pl
    entry = notes_text(new_tag, groups, day)
    print(f"next release: {new_tag} (after {tag or '.'.join(map(str, current))})\n\n{entry}")
    if a.apply:
        assert not check_tag(new_tag), check_tag(new_tag)
        write_changelog(entry)
        git("add", CHANGELOG)
        if not a.stage_only:
            git("commit", "-m", f"{RELEASE_PREFIX} {new_tag}")
        if not (a.stage_only or a.no_tag):
            git("tag", "-a", new_tag, "-m", f"{new_tag}\n\n{entry}")
        if a.notes_file:
            open(a.notes_file, "w").write(entry)
        print(f"release {new_tag} written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
