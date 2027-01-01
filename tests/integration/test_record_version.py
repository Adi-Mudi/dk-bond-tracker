"""The version of a record in three fields: tools/versioning/record_version.py."""

import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
import check_versions
import record_version as rv
import release

WORDS = ("1.5.0-dev.1+gate-decisions-recorded", "1.5.0+gate-decisions-recorded", "0.1.0-dev.12+first-list")
GOOD = {"id": "a", "version": "1.5.0", "versionStage": "dev.1", "versionNote": "gate-decisions-recorded", "status": "in use"}


@pytest.mark.parametrize("word", WORDS)
def test_split_and_join_give_the_same_word(word):
    assert rv.joined(rv.split(word)) == word
    assert rv.NUMBER.fullmatch(rv.split(word)["version"])


@pytest.mark.parametrize("text", ['{\n "id": "a",\n "version": "1.0.0+a-b",\n "x": [1]\n}\n', '{"id": "a", "version": "1.0.0+a-b", "x": [1]}', '{"version":"1.0.0+a-b"}'])
def test_only_the_version_of_the_text_changes(text):
    for word in WORDS:
        new = rv.put(text, word)
        assert rv.read(new) == word
        assert rv.put(new, "1.0.0+a-b", three=False) == text
        assert rv.problems("a.json", json.loads(new)) == []


def test_a_version_deeper_inside_stays():
    text = '{"note": "say \\"version\\": \\"9\\"", "parts": [{"version": "2.0.0"}], "version": "1.0.0-dev.1+a-b"}'
    new = rv.put(text, "1.0.0+a-b")
    assert json.loads(new) == {**json.loads(text), "version": "1.0.0", "versionNote": "a-b"}


@pytest.mark.parametrize(("change", "words"), [
    ({"version": "1.5.0+gate-decisions-recorded"}, "the number only"),
    ({"version": "1.5.0-dev.1"}, "the number only"),
    ({"version": "gate-decisions-recorded"}, "the number only"),
    ({"version": "1.5"}, "the number only"),
    ({"versionStage": "gate-decisions-recorded"}, "only the counter"),
    ({"versionStage": "dev.0"}, "only the counter"),
    ({"versionStage": "beta.1"}, "only the counter"),
    ({"versionNote": "1.5.0"}, "names what changed"),
    ({"versionNote": ""}, "names what changed"),
    ({"versionNote": "dev.1"}, "names what changed"),
])
def test_words_in_the_wrong_field_are_refused(change, words):
    assert rv.problems("docs/a.json", GOOD) == []
    record = {**GOOD, **change}
    assert words in " ".join(rv.problems("docs/a.json", record))
    found = check_versions.check_one("docs/a.json", None, json.dumps(record))
    assert any(words in one for one in found)


def test_the_three_fields_stand_together():
    apart = {"version": "1.5.0", "id": "a", "versionNote": "gate-decisions-recorded"}
    assert "one after the other" in rv.problems("docs/a.json", apart)[0]


def test_the_locked_folders_keep_the_one_word():
    assert rv.problems("contracts/catalog.json", {"version": "1.0.0+a-b"}) == []
    assert rv.problems("docs/a.json", {"version": "1.0.0+a-b"})


def test_the_schema_of_the_kit_takes_the_number_and_refuses_the_word():
    schema = json.loads((ROOT / "tools/workshop-kit/master-files/record.schema.json").read_text(encoding="utf-8"))
    check = jsonschema.Draft202012Validator(schema)
    record = {**GOOD, "title": "A", "owner": "us", "updatedOn": "2026-12-31"}
    assert list(check.iter_errors(record)) == []
    assert list(check.iter_errors({**record, "version": "1.5.0-dev.1+gate-decisions-recorded"}))


def test_the_release_takes_only_the_stage_away():
    old = json.dumps(GOOD, indent=1)
    new = release.set_version(old, "docs/a.json", rv.read(old), "1.5.0+gate-decisions-recorded")
    assert json.loads(new) == {k: v for k, v in GOOD.items() if k != "versionStage"}


@pytest.mark.parametrize("more", [
    {"approvals": [{"role": "Developer", "name": "Adi-Mudi", "date": "2026-12-31"}]}, {"status": "approved"}, {"owner": "the Developer"},
])
def test_a_false_approval_without_a_new_version_is_refused(more):
    """Planted: nothing of the header may come without a new version, neither an approval nor a status nor an owner."""
    old = {k: v for k, v in GOOD.items() if k not in more}
    problems = check_versions.check_one("docs/a.json", json.dumps(old), json.dumps({**old, **more}))
    assert problems and "docs/a.json" in problems[0]
    raised = {**old, **more, "versionStage": "dev.2"}
    assert check_versions.check_history("docs/a.json", [rv.joined(old), rv.joined(old)])
    assert check_versions.check_history("docs/a.json", [rv.joined(old), rv.joined(raised)]) == []


def test_a_changed_record_without_its_words_is_refused():
    record = {k: v for k, v in GOOD.items() if k != "versionNote"}
    assert check_versions.check_one("docs/a.json", None, json.dumps(record))


def test_a_closed_form_of_the_kit_holds_the_number_alone():
    old = {"$schema": "tools/workshop-kit/master-files/audit-result.schema.json", "version": "0.1.1", "x": 1}
    assert rv.problems("docs/a.json", old) == []
    for version, good in (("0.1.1", False), ("0.1.2", True), ("0.1.2+a-new-word", False)):
        assert (check_versions.check_one("docs/a.json", json.dumps(old), json.dumps({**old, "version": version, "x": 2})) == []) == good


def test_the_day_of_the_change_is_put_at_the_record_itself():
    text = '{"parts": [{"updatedOn": "2026-01-01"}], "updatedOn": "2026-01-02"}'
    assert json.loads(rv.put_day(text, "2026-12-31")) == {"parts": [{"updatedOn": "2026-01-01"}], "updatedOn": "2026-12-31"}


@pytest.mark.parametrize(("versions", "good"), [
    (["0.1.1-dev.1+records-kept-as-json", "0.1.1"], True), (["0.1.1", "0.1.2"], True), (["0.1.1", "0.1.1"], False), (["0.1.2", "0.1.1"], False),
])
def test_the_number_of_a_closed_form_goes_up_on_a_branch(versions, good):
    assert (check_versions.check_history("docs/a.json", versions) == []) == good


def test_an_owner_says_signed_only_with_a_signature():
    false = {**GOOD, "owner": "Claude (tech lead); signed by the Developer"}
    assert "a signature stands in approvals" in rv.problems("docs/a.json", false)[0]
    assert rv.problems("docs/a.json", {**false, "approvals": [{"role": "Developer", "name": "Claude", "date": "2026-12-31"}]})
    assert rv.problems("docs/a.json", {**false, "approvals": [{"role": "Developer", "name": "Adi-Mudi", "date": "2026-12-31"}]}) == []
    assert rv.problems("docs/a.json", {**GOOD, "owner": "Claude (tech lead)"}) == []


@pytest.mark.parametrize(("steps", "given", "good"), [
    (["1.0.1-dev.6", "1.0.2-dev.1", "1.0.2-dev.2"], ["1.0.1"], True),
    (["1.0.1-dev.6", "1.0.2-dev.1", "1.0.3-dev.1"], ["1.0.1", "1.0.2"], True),  # two releases in turn
    (["1.0.1-dev.6", "1.1.1-dev.1"], ["1.1.0"], True),  # another branch raised the minor number
    (["1.0.1-dev.6", "1.0.2-dev.3"], ["1.0.1", "1.0.2-dev.1"], True),  # feat holds the next number already
    (["1.0.1-dev.6", "1.0.2-dev.1"], [], False),  # not taken
    (["1.0.1-dev.6", "1.0.2-dev.1"], ["1.0.0"], False),
    (["0.1.0-dev.3", "0.9.0-dev.1"], ["0.1.0"], False),  # a wider jump: 0.2.0 is the next free one
    (["1.0.1-dev.6", "1.0.3-dev.1"], ["1.0.1"], False),
    (["1.0.1-dev.6", "1.0.2-dev.7"], ["1.0.1"], False),  # a new number begins with dev.1
    (["1.0.1-dev.6", "1.1.0-dev.1"], ["1.0.1"], False),  # another kind of raise
    (["1.0.2-dev.1", "1.0.1-dev.2"], ["1.0.1-dev.1"], False),  # a step back
])
def test_a_taken_number_moves_only_to_the_next_free_one(steps, given, good):
    versions, there = ([one + "+roles-named-again" for one in some] for some in (steps, given))
    assert (check_versions.check_history("docs/a.json", versions, there) == []) == good


@pytest.mark.parametrize(("version", "moves"), [
    ("1.0.1-dev.6+roles-named-again", "1.0.2-dev.1"), ("1.1.0-dev.2+roles-named-again", None), ("1.0.1+roles-named-again", None),
    ("1.0.0-dev.1+roles-named-again", "2.0.0-dev.1"),
])
def test_a_number_that_a_release_holds_is_refused(version, moves):
    """What the check names is the number that the release itself would take."""
    text = json.dumps({**rv.split(version), "x": 1})
    found = check_versions.taken_problem("docs/a.json", text, (1, 0, 1), None)
    assert (found == []) == (moves is None)
    assert moves is None or moves in found[0]
    assert check_versions.taken_problem("docs/a.json", text, None, None) == []


class Branches:
    """A small project: feat with its releases, and the branch late beside it. The check itself looks at them."""

    def __init__(self, folder):
        self.folder, self.tags, self.words = folder, [], 0
        self.git("init", "-qb", "feat")
        self.release("1.0.0")
        self.git("branch", "late")

    def git(self, *words):
        who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *who, *words], cwd=self.folder, check=True, capture_output=True)

    def write(self, version, message="docs: one more change of the record", how=()):
        self.words += 1
        record = {"id": "a", **rv.split(f"{version}+roles-named-again"), "x": self.words}
        (self.folder / "a.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", *how, "-m", message)

    def release(self, version):
        """feat gets this version of the record, and a new line in the list of the versions."""
        self.tags.insert(0, f"## [0.1.{len(self.tags)}] - 2027-01-01 — 0.1.{len(self.tags)}+one-more-release\n")
        (self.folder / "CHANGELOG.md").write_text("# Changelog\n\n" + "\n".join(self.tags), encoding="utf-8")
        self.write(version, "chore(release): one more release")

    def on_feat(self, *steps):
        self.git("checkout", "-q", "feat")
        for version in steps:
            self.write(version) if "dev" in version else self.release(version)
        self.git("checkout", "-q", "late")

    def take_feat_in(self, version=None):
        """The clash of the record is solved with this version; without one the branch keeps its own."""
        self.git("merge", "-q", "--no-commit", "-s", "ours", "feat")
        self.git("checkout", "feat", "--", "CHANGELOG.md")
        self.git("commit", "-qm", "chore: take the newest feat in")
        if version:
            self.write(version, "chore: take the newest feat in", ["--amend"])

    def said(self):
        words = [sys.executable, "-B", str(ROOT / "tools/versioning/check_versions.py"), "--base", "feat"]
        done = subprocess.run(words, cwd=self.folder, capture_output=True, text=True, check=False)
        found = [line for line in done.stdout.splitlines() if "ERROR" in line or "::error::" in line]
        assert (done.returncode == 0) == (not found), done.stdout + done.stderr
        return found


@pytest.mark.parametrize("in_the_merge", [False, True])
def test_a_branch_moves_its_taken_number_and_goes_on(tmp_path, in_the_merge):
    """Planted: late and another branch both write 1.0.1; the other one is released first."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat("1.0.1")
    assert its.said() == []  # the release is not in this branch yet
    its.take_feat_in("1.0.2-dev.1" if in_the_merge else None)
    if not in_the_merge:
        assert "1.0.1 is taken" in its.said()[0]
        assert "1.0.2-dev.1" in its.said()[0]
        its.write("1.0.2-dev.1")
    for stage in (2, 3):
        its.write(f"1.0.2-dev.{stage}")
        assert its.said() == []
    for more in ("1.0.2", "1.0.3"):  # two and three releases in turn; an old right move stays right
        its.on_feat(more)
        assert its.said() == []
        its.take_feat_in()
        assert f"{more} is taken" in its.said()[0]
        its.write(f"{more[:-1]}{int(more[-1]) + 1}-dev.1")
        assert its.said() == []
    its.on_feat("1.1.0")
    assert its.said() == []


@pytest.mark.parametrize("in_the_merge", [False, True])
def test_a_jump_over_free_numbers_is_refused(tmp_path, in_the_merge):
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat("1.0.1")
    its.take_feat_in("1.0.9-dev.1" if in_the_merge else None)
    if not in_the_merge:
        its.write("1.0.9-dev.1")
    assert "raise it once" in its.said()[0]


@pytest.mark.parametrize("in_the_merge", [False, True])
@pytest.mark.parametrize("there", ["1.0.2", "1.1.0"])
def test_a_branch_goes_on_with_the_number_that_feat_holds_already(tmp_path, there, in_the_merge):
    """A third branch landed with a higher number that no release has yet (the auditor's first case)."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat("1.0.1", f"{there}-dev.1")
    its.take_feat_in(f"{there}-dev.2" if in_the_merge else None)
    if not in_the_merge:
        assert f"{there}-dev.2" in its.said()[0]
        its.write(f"{there}-dev.2")
    its.write(f"{there}-dev.3")
    assert its.said() == []
    its.on_feat(there)
    assert its.said() == []


@pytest.mark.parametrize("later", ["1.0.2", "1.1.0"])
def test_a_branch_that_began_with_a_taken_number_moves_it(tmp_path, later):
    """feat held a taken number when the branch began (the auditor's second case); a later release changes nothing."""
    its = Branches(tmp_path)
    its.on_feat("1.0.1", "1.0.1-dev.6")
    its.git("merge", "-q", "--ff-only", "feat")
    its.write("1.0.1-dev.7")
    assert "1.0.2-dev.1" in its.said()[0]
    its.write("1.0.2-dev.1")
    assert its.said() == []
    its.on_feat(later)
    assert its.said() == []


@pytest.mark.parametrize(("there", "free"), [("1.1.0", "1.2.0"), ("2.0.0", "3.0.0")])
def test_a_higher_kind_of_number_taken_in_a_merge_is_a_step_too(tmp_path, there, free):
    """Planted: the only commit with 1.1.0-dev.2 is the merge; then 1.1.0 is released (history 4002 of the auditor)."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat(f"{there}-dev.1")
    its.take_feat_in(f"{there}-dev.2")
    assert its.said() == []
    its.on_feat(there)
    its.take_feat_in()
    assert f"{free}-dev.1" in its.said()[0]
    its.write(f"{free}-dev.1")
    assert its.said() == []


def test_a_version_of_feat_taken_whole_is_no_step_of_the_branch(tmp_path):
    """The branch gave its own words up for those of feat; after the release it raises the number anew."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    for there in ("1.1.0-dev.1", "1.1.0"):
        its.on_feat(there)
        its.git("merge", "-q", "--no-commit", "-s", "ours", "feat")
        its.git("checkout", "feat", "--", "CHANGELOG.md", "a.json")
        its.git("commit", "-qm", "chore: take the newest feat in")
        assert its.said() == []
    its.write("1.1.1-dev.1")
    assert its.said() == []
