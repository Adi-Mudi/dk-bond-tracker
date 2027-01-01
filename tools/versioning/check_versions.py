#!/usr/bin/env python3
"""Version check for versioned documents (developer rules 2026-12-13, 2026-12-15).

A versioned document is a tracked JSON file with a top-level "version" string, or a YAML file with an
OpenAPI "info.version". A JSON record holds it in three fields, version (the number), versionStage (dev.N, only on a
branch) and versionNote (what changed); record_version.py joins them to the one word that is compared here. For every such file that a pull request
ADDS or CHANGES (compared with the base branch):

  1. the version must change when the content changes;
  2. the new version must be one of (SemVer 2.0.0):
       MAJOR.MINOR.PATCH-dev.N+suffix   on a working branch   e.g. 1.5.0-dev.2+gate-decisions-recorded
         in a record: "version": "1.5.0", "versionStage": "dev.2", "versionNote": "gate-decisions-recorded"
       MAJOR.MINOR.PATCH+suffix         a released version   e.g. 1.5.0+gate-decisions-recorded
     The branch writes the -dev.N form; the release workflow on feat removes "-dev.N" when the
     pull request lands. The number is right before that: one that the last release in this branch holds
     already is refused, because signed sums and quotes of it would be wrong after the release;
  3. the number must be higher than the base version (old "v1.1" / "1.6" read as 1.1.0 / 1.6.0);
     it is raised ONCE per branch: every later commit on the same branch that changes the file
     keeps the number and raises only the counter N (1, 2, 3, ...). Only a number that a release has
     taken meanwhile moves on: to the next free one of the same kind with dev.1, or to the one that feat holds already;
  4. the suffix names the change: lower-case words joined by "-", 2 to 8 words, at most 60
     characters, and at least 2 words that are not vague (update, fix, changes, misc, wip, ...).

Files the PR does not touch keep their current version until their next change.
Excluded: legacy/, node_modules/, tools/workshop-kit/ (the checklist kit, not records).

Usage:  python3 tools/versioning/check_versions.py --base origin/feat      (CI, and before a push)
        python3 tools/versioning/check_versions.py --staged                (before a commit: tools/git-hooks/pre-commit)
        python3 tools/versioning/check_versions.py --self-test
"""

import argparse
import datetime
import functools
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_version as rv

EXCLUDE_PREFIX = (
    "legacy/",
    "legacy2/",
    # the Developer's tools kit: its files carry the kit version (e.g. 2.5.518), set by the kit, not by this repo
    "tools/workshop-kit/",
    "tools/structure/structure",
)
EXCLUDE_FILES = set()  # files owned by another tool; none at present
VAGUE = {
    "update",
    "updates",
    "updated",
    "updating",
    "fix",
    "fixes",
    "fixed",
    "change",
    "changes",
    "changed",
    "misc",
    "wip",
    "minor",
    "major",
    "patch",
    "tweak",
    "tweaks",
    "edit",
    "edits",
    "edited",
    "stuff",
    "temp",
    "tmp",
    "test",
    "testing",
    "new",
    "latest",
    "final",
    "version",
    "bump",
    "various",
    "small",
    "some",
    "more",
    "other",
    "cleanup",
    "clean",
    "improve",
    "improved",
    "improvements",
    "work",
    "draft",
    "sync",
    "refresh",
    "again",
    "v",
    "file",
    "files",
    "doc",
    "docs",
    "and",
    "the",
    "of",
    "to",
}
NEW = re.compile(r"^(\d+)\.(\d+)\.(\d+)\+([a-z0-9]+(?:-[a-z0-9]+)*)$")
DEV = re.compile(r"^(\d+)\.(\d+)\.(\d+)-dev\.([1-9]\d*)\+([a-z0-9]+(?:-[a-z0-9]+)*)$")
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
        return rv.joined(d) if isinstance(d, dict) else None
    inside, child = False, None  # line by line, the version: key directly under the top-level info: (no backtracking pattern)
    for line in text.splitlines():
        if not inside:
            inside = line.split(" #")[0].rstrip() == "info:"
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            return None
        indent = len(line) - len(line.lstrip())
        child = indent if child is None else child
        key, _, value = line.strip().partition(":")
        if key == "version" and indent == child:  # a version: deeper down (contact:, x-…:) is not the API version
            value = value.split(" #")[0].strip().strip("\"'").strip()
            return value or None
    return None


FORM_COMMIT = "8a99cfb44a9e27229dada8359e1e979a3b9aa827"   # it wrote every version into three fields and raised none; what it wrote is compared with feat like all else


def number(v):
    m = NEW.match(v) or DEV.match(v) or OLD.match(v)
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
        return (
            f"suffix '{s}' is vague; name WHAT changed with at least 2 specific words "
            f"(e.g. glossary-terms-added, payment-exit-rule) — vague words: {', '.join(w for w in words if w in VAGUE) or 'numbers only'}"
        )
    return None


def counter(v):
    """The -dev.N counter of a version, or None for any other form."""
    m = DEV.match(v or "")
    return int(m.group(4)) if m else None


def check_one(path, old_text, new_text, start_text=None, exempt=False):
    """Problems for one file against the base branch (empty list = fine). start_text = the file
    where this branch started changing it; a -dev.N version is compared with that start, because
    feat may have moved on (another branch landed the same number); taken_problem names the next free number."""
    new_v = read_version(new_text, path)
    if new_v is None:
        return []  # not a versioned document
    old_v = read_version(old_text, path)
    if old_text is not None and old_text == new_text:
        return []
    wrong = rv.problems(path, json.loads(new_text)) if path.endswith(".json") else []
    if wrong:
        return wrong
    if path.endswith(".json") and rv.closed(json.loads(new_text)):
        higher = old_v is None or number(new_v) > (number(old_v) or (0, 0, 0))
        return [] if higher else [f"{path}: version {new_v} is not higher than '{old_v}'"]
    if old_v is not None and new_v == old_v:
        form = (
            "MAJOR.MINOR.PATCH+suffix (generated or baselined document)"
            if exempt or is_generated(new_text, path)
            else "MAJOR.MINOR.PATCH-dev.1+suffix"
        )
        return [f"{path}: content changed but the version is still '{old_v}' — raise it to {form}"]
    m = NEW.match(new_v) or DEV.match(new_v)
    if not m:
        return [
            f"{path}: version '{new_v}' must look like MAJOR.MINOR.PATCH-dev.N+suffix on a branch "
            f"(e.g. 1.2.0-dev.1+payment-exit-rule-added) or MAJOR.MINOR.PATCH+suffix"
        ]
    out = []
    p = suffix_problem(m.groups()[-1])
    if p:
        out.append(f"{path}: {p}")
    ref_v = old_v
    if counter(new_v) is not None and start_text is not None:
        ref_v = read_version(start_text, path)
    if ref_v is not None:
        o, n = number(ref_v), number(new_v)
        same_line = o == n and counter(ref_v) is not None and (counter(new_v) or 0) > counter(ref_v)
        if o is not None and n <= o and not same_line:
            where = "the version where this branch started" if ref_v is not old_v else "the base version"
            out.append(f"{path}: version {'.'.join(map(str, n))} is not higher than {where} '{ref_v}'")
    return out


MANIFESTS = (
    "design/backend/output-gate/evidence-manifest.json",
)  # baselines: files hashed here keep the released form


def baselined_paths():
    """Paths whose hash a baseline records (rule 5b)."""
    out = set()
    for m in MANIFESTS:
        try:
            d = json.load(open(m, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for a in d.get("artifacts", []):
            if isinstance(a, dict) and a.get("path"):
                out.add(a["path"])
    return out


def is_generated(text, path):
    """A generated document names its generator in a top-level "generated_by" field (rule 5a)."""
    if not path.endswith(".json"):
        return False
    try:
        d = json.loads(text)
    except ValueError:
        return False
    return isinstance(d, dict) and bool(d.get("generated_by"))


def form_problem(path, old_text, new_text, exempt):
    """Rule 2: an ordinary document changed on a branch carries -dev.N; generated and baselined
    documents (rule 5) carry the released form."""
    new_v = read_version(new_text, path)
    if new_v is None or (old_text is not None and old_text == new_text) or new_v == read_version(old_text, path):
        return []
    if path.endswith(".json") and rv.closed(json.loads(new_text)):
        return []
    if exempt or is_generated(new_text, path):
        if counter(new_v) is not None:
            return [
                f"{path}: generated or baselined document — write the released form MAJOR.MINOR.PATCH+suffix, not '{new_v}'"
            ]
        return []
    if NEW.match(new_v):
        return [
            f"{path}: '{new_v}' is the released form — on a branch write MAJOR.MINOR.PATCH-dev.N+suffix; the release on feat removes -dev.N"
        ]
    return []


def promotion_problem(path, old_text, new_text):
    """feat into dev or main: the document carries a released version (no -dev.N) that is not lower than the base."""
    new_v, old_v = read_version(new_text, path), read_version(old_text, path)
    if new_v is None:
        return []
    if DEV.match(new_v):
        return [f"{path}: '{new_v}' is not released yet — release it on feat before it goes further"]
    if old_v and number(old_v) and number(new_v) and number(new_v) < number(old_v):
        return [f"{path}: version went down from '{old_v}' to '{new_v}'"]
    return []


def steps(base, path):
    """branch_versions, and each merge in which the branch wrote a number of its own: one that no parent of the branch has yet.
    The parent from base does not count, for the branch goes on from there; its version taken as it is, is no step."""
    out = []
    for sha in (git("log", "--reverse", "--format=%H", f"{base}..HEAD", "--", path) or "").split():
        version = read_version(git("show", f"{sha}:{path}"), path)
        parents = (git("show", "-s", "--format=%P", sha) or "").split()
        if len(parents) > 1:
            ours = [git("merge-base", "--is-ancestor", one, base) is None for one in parents]
            there = [read_version(git("show", f"{one}:{path}"), path) for one in parents]
            mine = [number(v) for v, own in zip(there, ours, strict=True) if own and v]
            if version is None or number(version) in mine or version in there:
                continue
        if sha != FORM_COMMIT:
            out.append(version)
    return out


def given_since(base, path, versions):
    """The versions that base gave this document since the branch began, and the one of the release it began with.
    Asked only when the number changed on the branch."""
    if len({number(v) for v in versions if v}) < 2:
        return []
    first = next(iter(branch_shas(base, path)), None)
    commits = (git("log", "--format=%H", base, *([f"^{first}^1"] if first else []), "--", path) or "").split()
    begun = release_in(base, f"{first}^1") if first else None
    found = {read_version(git("show", f"{sha}:{path}"), path) for sha in (*commits, *([begun] if begun else []))}
    return sorted(one for one in found if one and number(one))


@functools.cache
def release_in(base, place="HEAD"):
    """The last release that this place of the branch contains; a later one counts from the day the branch takes feat in."""
    from release import last_release   # it imports this file itself

    return last_release((git("merge-base", base, place) or base).strip())[0]


def released_number(commit, path):
    """The number that a release holds; a version with -dev.N holds none."""
    v = read_version(git("show", f"{commit}:{path}"), path) if commit else None
    return number(v) if v and not DEV.match(v) else None


def taken_problem(path, text, released, there):
    """A number that a release holds: the release would move it, and every signed sum and quote of it would be wrong.
    there = the version of the document on feat; when feat is further already, the branch goes on from that one."""
    from release import next_free   # the same choice as the release itself

    m = DEV.match(read_version(text, path) or "")
    own = tuple(map(int, m.groups()[:3])) if m else None
    free = next_free(own, released) if m else None
    if own == free:
        return []
    say = lambda n: ".".join(map(str, n))
    stage = 1
    if counter(there) and number(there) >= free:
        free, stage = number(there), counter(there) + 1
    return [f"{path}: {say(own)} is taken, the last release holds {say(released)} — write {say(free)}-dev.{stage}, then its sums and quotes again"]


def check_start(path, start, versions):
    """The first commit of the branch that changed the file must already raise its version."""
    if versions and start is not None and versions[0] == start:
        return [f"{path}: the first change on this branch kept the version '{start}' — raise it in the same commit"]
    return []


def moved_on(last, v, given):
    """feat went on since the branch began, and the branch follows: to the number that feat gave the document itself, or to
    exactly the next free one after a release, with dev.1. What feat gave only grows, so a right move never becomes a wrong one."""
    from release import next_free   # the same choice as the release itself; release.py imports this file

    old, new = number(last), number(v)
    taken = {number(one) for one in given if not DEV.match(one)}
    return old < new and (
        new in {number(one) for one in given} or (counter(v) == 1 and any(old <= one and new == next_free(old, one) for one in taken))
    )


def check_history(path, versions, given=()):
    """Problems in the branch's own commits for one file: versions = the file's version after each
    commit that changed it, oldest first. Once the -dev.N form appears, the number stays the same
    and every later change raises the counter by at least 1; the branch never writes the released
    form after it (the release workflow does that). given = the versions that feat gave the file since the branch began."""
    if versions and versions[-1] and "+" not in versions[-1]:   # a closed form of the kit: the number alone, one higher each time
        alone = [number(v) for v in versions if v and "+" not in v]
        return [] if all(a < b for a, b in itertools.pairwise(alone)) else [f"{path}: the number did not go up on this branch: {versions[-1]}"]
    out, first, last = [], None, None
    for v in versions:
        if v is None:
            continue
        if counter(v) is None:
            if first is not None:
                out.append(
                    f"{path}: '{v}' written after '{last}' on this branch — keep the -dev.N form; "
                    f"the release workflow on feat removes it"
                )
            continue
        if first is None:
            first, last = v, v
            continue
        if number(v) != number(last) and moved_on(last, v, given):
            first, last = v, v
            continue
        if number(v) != number(first):
            out.append(
                f"{path}: number changed from '{last}' to '{v}' on the same branch — raise it once, then only the counter"
            )
        elif counter(v) <= counter(last):
            out.append(
                f"{path}: counter did not go up from '{last}' to '{v}' — every commit that changes the file raises -dev.N"
            )
        last = v
    return out


def raises(base, path):
    """The branch's own commits that changed what the file says, with its version after each, oldest first."""
    out = []
    for sha in branch_shas(base, path):
        text = git("show", f"{sha}:{path}")
        version = read_version(text, path)
        out.append((sha, version))
    return out


def branch_shas(base, path):
    """The branch's own commits (not in base) that changed the file, oldest first."""
    shas = (git("log", "--reverse", "--no-merges", "--format=%H", f"{base}..HEAD", "--", path) or "").split()
    return [sha for sha in shas if sha != FORM_COMMIT]


def branch_versions(base, path):
    """The file's version after each of the branch's own commits that changed it, oldest first."""
    return [version for _, version in raises(base, path)]


def start_text(base, path):
    """The file just before the branch's first own commit that changed it (None for a new file)."""
    shas = branch_shas(base, path)
    return git("show", f"{shas[0]}^1:{path}") if shas else None


def old_day(path, new_text, today):
    """A record that says another version says the day of this change too."""
    day = json.loads(new_text).get("updatedOn") if path.endswith(".json") and read_version(new_text, path) else None
    return [f"{path}: updatedOn is {day}; its words changed today, {today}"] if isinstance(day, str) and day < today else []


def changed_files(base):
    names = git("diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD")
    if names is None:
        sys.exit(f"cannot diff against '{base}' — fetch it first (actions/checkout with fetch-depth: 0)")
    return wanted(names)


def wanted(names):
    return [
        n
        for n in names.split()
        if n.endswith((".json", ".yaml", ".yml"))
        and not n.startswith(EXCLUDE_PREFIX)
        and n not in EXCLUDE_FILES
        and "node_modules/" not in n
    ]


def staged_problems(base):
    """Problems the prepared commit (the git index) would bring: found here, they are still easy to repair.
    A merge is left out: its files were checked on the way in, and the push checks the result."""
    if git("rev-parse", "-q", "--verify", "MERGE_HEAD") is not None:
        return 0, []
    names = git("diff", "--cached", "--name-only", "--diff-filter=AM", "HEAD")
    if names is None or git("rev-parse", "-q", "--verify", base) is None:
        sys.exit(f"cannot compare the prepared commit with '{base}' — run: git fetch origin")
    files, problems, base_lined, last = wanted(names), [], baselined_paths(), release_in(base)
    today = (datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=1)).date().isoformat()   # a day of grace around midnight
    fork = (git("merge-base", base, "HEAD") or base).strip()
    for f in files:
        old, new = git("show", f"{base}:{f}"), git("show", f":{f}")
        start = start_text(base, f) if branch_shas(base, f) else git("show", f"{fork}:{f}")
        problems += check_one(f, old, new, start, f in base_lined)
        if read_version(git("show", f"HEAD:{f}"), f) != read_version(new, f):
            problems += old_day(f, new, today)
        versions = [*branch_versions(base, f), read_version(new, f)]
        line = [*steps(base, f), read_version(new, f)]
        problems += check_history(f, line, given_since(base, f, line))
        problems += taken_problem(f, new, released_number(last, f), read_version(old, f))
        problems += check_start(f, read_version(start, f) if start else None, versions[:-1])
        problems += form_problem(f, old, new, f in base_lined)
    return len(files), problems


def self_test():
    old = lambda v, body="a": json.dumps({"version": v, "body": body})
    j = lambda v, body="a": json.dumps({**(rv.split(v) if rv.WORD.fullmatch(v) else {"version": v}), "body": body})
    cases = [
        (j("v1.1"), j("1.2.0+glossary-terms-added", "b"), True),
        (j("v1.1"), j("v1.1", "b"), False),  # content changed, version same
        (j("v1.1"), j("1.2.0", "b"), False),  # no suffix
        (j("v1.1"), j("1.2.0+update", "b"), False),  # vague
        (j("v1.1"), j("1.2.0+fix-changes", "b"), False),  # vague words only
        (j("v1.1"), j("1.2.0+fix-glossary-typo", "b"), True),
        (j("1.6"), j("1.5.0+rule-wording-aligned", "b"), False),  # lower
        (j("0.9.0"), j("0.10.0+payment-exit-rule-added", "b"), True),
        (None, j("1.0.0+first-data-source-register"), True),  # new file
        (None, j("1.0.0+x"), False),  # one word
        (j("1.0.0"), j("1.0.0"), True),  # unchanged
        (old("1.0.0+a-form-of-old"), j("1.0.0+a-form-of-old"), False),  # new fields of the header are a change too
        (old("1.0.0+a-form-of-old"), j("1.0.0+a-form-of-old", "b"), False),  # more than the form is new
        (old("1.0.0+a-form-of-old"), old("1.1.0+one-word-again", "b"), False),  # the number and the words in one field
        ('{"no": "version"}', '{"no": "versions"}', True),  # not versioned
        (
            "openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.2.9\n",
            "openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.3.0+feedback-retry-operation\n",
            True,
        ),
        (
            "openapi: 3.1.0\ninfo:\n  title: t\n  version: 0.2.9\n",
            "openapi: 3.1.0\ninfo:\n  title: u\n  version: 0.2.9\n",
            False,
        ),
        (j("1.4.3+audits-closed"), j("1.5.0-dev.1+gate-decisions-recorded", "b"), True),  # branch form
        (j("1.4.3+audits-closed"), j("1.5.0-dev.0+gate-decisions-recorded", "b"), False),  # counter starts at 1
        (j("1.4.3+audits-closed"), j("1.4.3-dev.1+gate-decisions-recorded", "b"), False),  # number not raised
        (j("1.4.3+audits-closed"), j("1.5.0-dev.2+update", "b"), False),  # vague suffix
        (j("1.5.0-dev.1+gate-decisions-recorded"), j("1.5.0-dev.2+td5-wording-fixed", "b"), True),  # base on dev form
        (j("1.4.3+audits-closed"), j("1.5.0-beta.1+gate-decisions-recorded", "b"), False),  # only -dev.N
    ]
    bad = 0
    # another branch landed 1.5.0 first; 1.5.0-dev.2 is not lower than its own start, and taken_problem refuses the number
    start = j("1.4.3+audits-closed")
    landed = [
        (j("1.5.0+risk-register-sorted"), j("1.5.0-dev.2+td5-wording-fixed", "b"), start, True),
        (
            j("1.5.0+risk-register-sorted"),
            j("1.5.0+td5-wording-fixed", "b"),
            start,
            False,
        ),  # released form must beat feat
        (j("1.5.0+risk-register-sorted"), j("1.4.3-dev.2+td5-wording-fixed", "b"), start, False),
    ]  # never raised
    for i, (o, n, st, ok) in enumerate(landed, 1):
        got = not check_one("x.json", o, n, st)
        if got != ok:
            bad += 1
            print(f"self-test landed {i}: expected {'pass' if ok else 'fail'}: {check_one('x.json', o, n, st)}")
    forms = [
        (j("1.4.3+a-b-c"), j("1.5.0+gate-decisions-recorded", "b"), False, False),  # ordinary: needs -dev.N
        (j("1.4.3+a-b-c"), j("1.5.0-dev.1+gate-decisions-recorded", "b"), False, True),
        (j("1.4.3+a-b-c"), j("1.5.0+gate-decisions-recorded", "b"), True, True),  # baselined: released form
        (j("1.4.3+a-b-c"), j("1.5.0-dev.1+gate-decisions-recorded", "b"), True, False),
        (None, json.dumps({**rv.split("1.0.0+service-notes-generated"), "generated_by": "g.py"}), False, True),
    ]
    for i, (o, n, ex, ok) in enumerate(forms, 1):
        got = not form_problem("x.json", o, n, ex)
        if got != ok:
            bad += 1
            print(f"self-test form {i}: expected {'pass' if ok else 'fail'}: {form_problem('x.json', o, n, ex)}")
    reads = [  # the OpenAPI reader: only the direct child of info:, inline comments dropped
        ("openapi: 3.1.0\ninfo:\n  x-note:\n    version: 9.9.9\n  version: 1.2.3+a-b-c # api\n", "1.2.3+a-b-c"),
        ("openapi: 3.1.0\ninfo: # the API\n\n  # a comment\n  title: T\n  version: '2.0.0+d-e-f'\npaths: {}\n", "2.0.0+d-e-f"),
        ("openapi: 3.1.0\ninfo:\n  contact:\n    version: 9.9.9\npaths: {}\n", None),
    ]
    for i, (text, want) in enumerate(reads, 1):
        if read_version(text, "x.yaml") != want:
            bad += 1
            print(f"self-test read {i}: expected {want}, got {read_version(text, 'x.yaml')}")
    cases_n = len(cases) + len(landed) + len(forms) + len(reads)
    for i, (o, n, ok) in enumerate(cases, 1):
        path = "x.yaml" if n.startswith("openapi") else "x.json"
        got = not check_one(path, o, n)
        if got != ok:
            bad += 1
            print(
                f"self-test case {i}: expected {'pass' if ok else 'fail'}, got {'pass' if got else 'fail'}: {check_one(path, o, n)}"
            )
    hist = [
        (["1.5.0-dev.1+a-b-c", "1.5.0-dev.2+c-d-e", "1.5.0-dev.3+e-f-g"], True),
        (["1.5.0-dev.1+a-b-c", "1.6.0-dev.2+c-d-e"], False),  # number raised twice
        (["1.5.0-dev.2+a-b-c", "1.5.0-dev.2+c-d-e"], False),  # counter not raised
        (["1.4.4+old-style-bump", "1.5.0-dev.1+a-b-c"], True),  # older commits before the rule
        (["1.5.0-dev.1+a-b-c", "1.5.0+a-b-c"], False),  # hand-released on the branch
    ]
    for i, (vs, ok) in enumerate(hist, 1):
        got = not check_history("x.json", vs)
        if got != ok:
            bad += 1
            print(f"self-test history {i}: expected {'pass' if ok else 'fail'}: {check_history('x.json', vs)}")
    promo = [  # feat into dev or main
        (j("1.0.0+a-b"), j("1.2.0+c-d"), True),
        (j("1.0.0+a-b"), j("1.2.0-dev.1+c-d"), False),  # not released on feat yet
        (j("1.2.0+a-b"), j("1.1.0+c-d"), False),  # went down
        (None, j("0.1.0+new-file"), True),
    ]
    for i, (old, new, ok) in enumerate(promo, 1):
        if (not promotion_problem("x.json", old, new)) != ok:
            bad += 1
            print(f"self-test promotion {i}: expected {'pass' if ok else 'fail'}")
    print(f"self-test · {cases_n + len(hist) + len(promo)} cases · failures {bad}")
    return 1 if bad else 0


def version_lines(before, now):
    """Each version line of CHANGELOG.md becomes a tag that can never be deleted: only the version program writes one."""
    old, new = (re.findall(r"(?m)^## \[\d.*$", text or "") for text in (before, now))
    changed = sorted(set(old) ^ set(new))
    return [f"CHANGELOG.md: only the version program writes a version line, not a change by hand: {one}" for one in changed]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/feat")
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    # feat into dev or main: every version on feat was checked when it entered feat and released there,
    # so only the end state counts (release form, not lower than the base), not the history of feat
    ap.add_argument("--promotion", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.staged:
        n, problems = staged_problems(a.base)
        for p in problems:
            print("ERROR " + p)
        print(f"version-check: {n} versioned file(s) in the prepared commit · {len(problems)} problem(s)")
        return 1 if problems else 0
    problems = []
    files = changed_files(a.base)
    base_lined = baselined_paths()
    last = None if a.promotion else release_in(a.base)
    for f in files:
        if not a.promotion:
            problems += check_one(
                f,
                git("show", f"{a.base}:{f}"),
                open(f, encoding="utf-8").read(),
                start_text(a.base, f),
                f in base_lined,
            )
        if a.promotion:
            problems += promotion_problem(f, git("show", f"{a.base}:{f}"), open(f, encoding="utf-8").read())
            continue
        versions, start = branch_versions(a.base, f), start_text(a.base, f)
        line = steps(a.base, f)
        problems += check_history(f, line, given_since(a.base, f, line))
        problems += check_start(f, read_version(start, f) if start else None, versions)
        problems += form_problem(f, git("show", f"{a.base}:{f}"), open(f, encoding="utf-8").read(), f in base_lined)
    if not a.promotion:
        for f in wanted(git("ls-files")):   # every document, also one that feat brought: the release finalizes them all
            text = Path(f).read_text(encoding="utf-8")
            if DEV.match(read_version(text, f) or ""):
                problems += taken_problem(f, text, released_number(last, f), read_version(git("show", f"{a.base}:{f}"), f))
        start = git("merge-base", a.base, "HEAD").strip()
        problems += version_lines(git("show", f"{start}:CHANGELOG.md"), git("show", "HEAD:CHANGELOG.md"))   # a deleted file loses its lines
    for p in problems:
        print("::error::" + p if "GITHUB_ACTIONS" in __import__("os").environ else "ERROR " + p)
    print(f"version-check: {len(files)} versioned-file candidate(s) changed vs {a.base} · {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
