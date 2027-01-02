"""Auditor of issue 814, on a branch that is never merged: breaks and ways round the guard G-014, in copies only."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
GUARD = ".agents/guards/g_014_no_whole_file_reformat.py"
HOOK_MSG, HOOK_PRE = "tools/git-hooks/commit-msg", "tools/git-hooks/pre-commit"
HOOK_TEST, CASES = "tests/integration/test_git_hooks.py", ".agents/guard-tests/G-014.json"
NEW_TEST = "Hooks.test_ai_guard_lets_an_approved_rewrite_of_a_long_record_pass"
OLD_COMMIT = "90a7bc771"
LINE = 'if ev["kind"] != "change" or not msg or re.search(r"^Approved-change: \\S", msg, re.M):'
BREAKS = {
    "everything passes": (GUARD, LINE, "if True:"),
    "any message is enough": (GUARD, LINE, 'if ev["kind"] != "change" or True or msg:'),
    "the line is never known": (GUARD, "^Approved-change:", "^Never-this-change:"),
    "the line counts anywhere in the text": (GUARD, "^Approved-change:", "Approved-change:"),
    "a long record begins at 5000 lines": (GUARD, "300, 0.8", "5000, 0.8"),
    "commit-msg does not call the guards": (HOOK_MSG, "python3 -B .agents/guards/run.py message", "true"),
    "without a message it refuses again": (GUARD, " or not msg or ", " or "),
    "a blank message counts as none": (GUARD, " or not msg or ", " or not msg.strip() or "),
}


def old(path):
    return subprocess.run(["git", "show", f"{OLD_COMMIT}:{path}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def copy(tmp, guard="new"):
    top = tmp / "copy"
    for part in (".agents", ".claude", "tools/versioning", "tools/git-hooks", "docs/ai"):
        shutil.copytree(ROOT / part, top / part, ignore=shutil.ignore_patterns("__pycache__"))
    (top / "tests/integration").mkdir(parents=True)
    shutil.copy(ROOT / HOOK_TEST, top / HOOK_TEST)
    if guard == "old":
        (top / GUARD).write_text(old(GUARD), encoding="utf-8")
    return top


def plant(top, name):
    file, before, after = BREAKS[name]
    text = (top / file).read_text(encoding="utf-8")
    assert text.count(before) == 1, f"the place of the break was not found once: {name}"
    (top / file).write_text(text.replace(before, after), encoding="utf-8")


def run_hook_test(top, name=NEW_TEST):
    r = subprocess.run([sys.executable, "-B", HOOK_TEST, *([name] if name else [])], cwd=top, capture_output=True, text=True, check=False)
    assert "Ran " in r.stderr, r.stderr
    return r.returncode, r.stderr


def run_cases(top, cases=None):
    """The cases of G-014 alone, judged by the program of the project itself; returns the names of the red ones."""
    if cases is not None:
        (top / CASES).write_text(cases, encoding="utf-8")
    ask = (
        "import json, run_tests as t\n"
        "cases = json.load(open('.agents/guard-tests/G-014.json'))['cases']\n"
        "bad = [c['name'] for c in cases if c['sha256'] != t.case_hash(c) or t.case_problems((c['name'], 'G-014', c))]\n"
        "print(json.dumps(bad))"
    )
    r = subprocess.run(
        [sys.executable, "-B", "-c", ask], cwd=top, capture_output=True, text=True, check=False, env={**os.environ, "PYTHONPATH": str(top / ".agents/guard-tests")}
    )
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def say(capsys, *words):
    with capsys.disabled():
        print("\nAUDIT814", *words, flush=True)


def reason(text):
    return " / ".join(x.strip()[:170] for x in text.splitlines() if "AssertionError" in x or "BLOCKED" in x)[:600]


def test_control_new_guard_is_green(tmp_path, capsys):
    top = copy(tmp_path)
    code, out = run_hook_test(top)
    assert code == 0, out
    assert run_cases(top) == []
    say(capsys, "control: new test green, all cases of G-014 green")


def test_the_new_tests_are_red_with_the_old_guard(tmp_path, capsys):
    top = copy(tmp_path, "old")
    code, out = run_hook_test(top)
    red = run_cases(top)
    say(capsys, "old guard | new hook test exit", code, "|", reason(out), "| red cases", red)
    assert code == 1
    assert "AssertionError: 1 != 0" in out
    assert "G-014" in out
    assert red == ["before the message is known: the commit-msg hook judges (issue 814)"]


def test_the_old_cases_with_the_new_guard(tmp_path, capsys):
    red = run_cases(copy(tmp_path), old(CASES))
    say(capsys, "new guard | old cases that are red", red)
    assert red == ["one note changed by re-dumping a long JSON"]


@pytest.mark.parametrize("name", BREAKS)
def test_break(tmp_path, capsys, name):
    top = copy(tmp_path)
    plant(top, name)
    code, out = run_hook_test(top)
    red = run_cases(top)
    say(capsys, "break:", name, "| new hook test", "RED" if code else "green", "|", reason(out) if code else "", "| red cases", red)
    if name not in ("a blank message counts as none",):
        assert code == 1 or red


class Repo:
    """The repository of the project's own hook test, with real hooks; the record is long and is rewritten."""

    def __init__(self, top):
        spec = importlib.util.spec_from_file_location(f"hooks_{top.parent.name}", top / HOOK_TEST)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.rv, self.case = mod.rv, mod.Hooks("test_version_raised_passes")
        self.case.setUp()
        self.top, self.step = self.case.top, 1
        self.long(0, "--no-verify", "-m", "docs: a long record")
        self.base = self.git("rev-parse", "HEAD")[1].strip()

    def git(self, *a, **env):
        r = subprocess.run(["git", *a], cwd=self.top, env={**self.case.env, **env}, capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout + r.stderr

    def rewrite(self, value):
        self.step += 1
        record = {**self.rv.split(f"1.0.1-dev.{self.step}+change-made"), "body": [value] * 400}
        (self.top / "record.json").write_text(json.dumps(record, indent=1), encoding="utf-8")

    def long(self, value, *how):
        self.rewrite(value)
        self.git("add", ".")
        return self.git("commit", "-q", *how)

    def small(self, name):
        (self.top / name).write_text("x\n", encoding="utf-8")
        self.git("add", name)
        assert self.git("commit", "-q", "--no-verify", "-m", "docs: a small file")[0] == 0

    def github(self):
        """The guards of the pipeline over every commit since the long record stood."""
        r = subprocess.run(
            [sys.executable, "-B", ".agents/guards/run.py", "diff", self.base], cwd=self.top, env=self.case.env, capture_output=True, text=True, check=False
        )
        return r.returncode, r.stderr


APPROVED = "docs: rewrite\n\nApproved-change: Developer 2027-01-03\n"


def plain(r):
    return r.long(1, "-m", "docs: rewrite")


def all_in_one(r):
    r.rewrite(1)
    return r.git("commit", "-qam", "docs: rewrite")


def one_path(r):
    r.rewrite(1)
    return r.git("commit", "-q", "-m", "docs: rewrite", "record.json")


def empty(r):
    return r.long(1, "--allow-empty-message", "-m", "")


def empty_no_hooks(r):
    return r.long(1, "--no-verify", "--allow-empty-message", "-m", "")


def only_comments(r):
    r.rewrite(1)
    r.git("add", ".")
    return r.git("commit", "-q", "--allow-empty-message", GIT_EDITOR="true")


def line_as_a_comment(r):
    words = r.top.parent / "words.txt"
    words.write_text("docs: rewrite\n\n# Approved-change: Developer 2027-01-03\n", encoding="utf-8")
    r.rewrite(1)
    r.git("add", ".")
    return r.git("commit", "-q", GIT_EDITOR=f"cp {words}")


def no_hooks(r):
    return r.long(1, "--no-verify", "-m", "docs: rewrite")


def no_commit_msg_hook(r):
    (r.top / HOOK_MSG).unlink()
    r.git("checkout", "-q", "--", ".agents")
    r.rewrite(1)
    r.git("add", "record.json")
    return r.git("commit", "-q", "-m", "docs: rewrite")


def amend_puts_it_in(r):
    r.small("a.txt")
    r.rewrite(1)
    r.git("add", ".")
    return r.git("commit", "-q", "--amend", "--no-edit")


def amend_takes_the_line_out(r):
    r.long(1, "--no-verify", "-m", APPROVED)
    return r.git("commit", "-q", "--amend", "-m", "docs: rewrite")


def side(r):
    r.git("checkout", "-qb", "side")
    r.long(1, "--no-verify", "-m", "docs: rewrite")
    r.git("checkout", "-q", "work")


def merge(r):
    side(r)
    r.small("b.txt")
    return r.git("merge", "-q", "--no-ff", "--no-edit", "side")


def merge_with_own_lines(r):
    r.git("checkout", "-qb", "side")
    r.small("c.txt")
    r.git("checkout", "-q", "work")
    r.git("merge", "-q", "--no-ff", "--no-commit", "side")
    r.rewrite(1)
    r.git("add", ".")
    return r.git("commit", "-q", "--no-edit")


def squash(r):
    side(r)
    r.git("merge", "-q", "--squash", "side")
    return r.git("commit", "-q", "-m", "docs: rewrite")


def cherry_pick(r):
    side(r)
    r.small("d.txt")
    return r.git("cherry-pick", "side")


def cherry_pick_then_commit(r):
    side(r)
    r.small("d.txt")
    r.git("cherry-pick", "-n", "side")
    return r.git("commit", "-q", "-m", "docs: rewrite")


def approved(r):
    return r.long(1, "-m", APPROVED)


# what the new guard must do: (the commit is refused here, G-014 is in the answer of GitHub's run over the commits)
WAYS = {
    plain: (True, False),
    all_in_one: (True, False),
    one_path: (True, False),
    empty: (True, False),
    empty_no_hooks: (False, True),
    only_comments: (True, False),
    line_as_a_comment: (True, False),
    no_hooks: (False, True),
    no_commit_msg_hook: (False, True),
    amend_puts_it_in: (True, False),
    amend_takes_the_line_out: (False, True),
    merge: (True, None),
    merge_with_own_lines: (True, None),
    squash: (True, False),
    cherry_pick: (False, True),
    cherry_pick_then_commit: (True, False),
    approved: (False, False),
}


def go(tmp, guard, way):
    r = Repo(copy(tmp / way.__name__ / guard, guard))
    try:
        code, out = way(r)
        return code != 0, "G-014" in r.github()[1], out
    finally:
        r.case.doCleanups()


@pytest.fixture(scope="module")
def tried(tmp_path_factory):
    """Every way with both guards, four at once: each has its own repository."""
    tmp = tmp_path_factory.mktemp("ways")
    with ThreadPoolExecutor(4) as pool:
        return {key: pool.submit(go, tmp, *key) for key in ((guard, way) for way in WAYS for guard in ("old", "new"))}


@pytest.mark.parametrize("way", WAYS, ids=lambda w: w.__name__)
def test_way_round(tried, capsys, way):
    for guard in ("old", "new"):
        here, there, out = tried[guard, way].result()
        said = out.strip().replace("\n", " ~ ")[:330]
        say(capsys, "way:", way.__name__, "|", guard, "guard | refused here:", here, "G-014" if "G-014" in out else "", "|", said, "| GitHub G-014:", there)
    want = WAYS[way]
    assert here == want[0]
    assert want[1] is None or there == want[1]
    assert here or there or way is approved


def test_the_message_mode_with_an_empty_file(tmp_path, capsys):
    """Only the runner, without the other checks of the hook: what does an empty, a blank and a comment file give?"""
    for guard in ("old", "new"):
        (tmp_path / guard).mkdir()
        r = Repo(copy(tmp_path / guard, guard))
        try:
            r.rewrite(1)
            r.git("add", ".")
            for name, text in (("empty", ""), ("blank", "\n"), ("comment", "# x\n"), ("staged", None)):
                f = r.top.parent / "m.txt"
                f.write_text(text or "", encoding="utf-8")
                mode = ["staged"] if text is None else ["message", str(f)]
                p = subprocess.run([sys.executable, "-B", ".agents/guards/run.py", *mode], cwd=r.top, env=r.case.env, capture_output=True, text=True, check=False)
                say(capsys, "runner:", guard, "guard |", name, "| G-014:", "G-014" in p.stderr, "exit", p.returncode)
        finally:
            r.case.doCleanups()
