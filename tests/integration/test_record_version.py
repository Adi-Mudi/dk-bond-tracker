"""The version of a record in three fields: tools/versioning/record_version.py."""

import json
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
