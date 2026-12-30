"""Every record keeps its form, and a page is the one of its record (tools/records/)."""

import copy
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/records"))
import check_forms  # noqa: E402 - the folder stands in the path only now
import page_record  # noqa: E402
import record_text as rt  # noqa: E402

BOOK = json.loads((ROOT / check_forms.FORMS).read_text(encoding="utf-8"))
FORMS = check_forms.Forms(BOOK)
GUIDE = "docs/user/how-to/save-a-bond-to-the-watchlist.json"
PAGE = "docs/planning/pre-implementation-flowchart.json"


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def test_every_record_keeps_its_form(capsys):
    assert check_forms.main([]) == 0, capsys.readouterr().out


@pytest.mark.parametrize("name", ["docs/reviews/new/notes.json", "docs/planning/new.json", "design/db/new.json", "tests/fixtures/new.json"])
@pytest.mark.parametrize("data", [{}, {"a": 1}, []])
def test_a_record_without_a_form_is_refused(name, data):
    assert "has no form" in FORMS.problems(name, data)[0]


@pytest.mark.parametrize(("name", "field"), [
    ("docs/reviews/post-v1/checkpoints.json", "updatedOn"), ("docs/planning/app-navigation.json", "owner"), ("tools/records/formats.json", "designs"),
    ("docs/planning/problem.json", "owner"), (PAGE, "style"), ("docs/records.json", "rows"),
])
def test_a_missing_field_is_found(name, field):
    data = load(name)
    assert FORMS.problems(name, data) == []
    del data[field]
    assert field in FORMS.problems(name, data)[0]


def test_a_wrong_field_inside_a_row_is_found():
    data = load("docs/reviews/post-v1/checkpoints.json")
    rows = next(value for value in data.values() if isinstance(value, list) and value and isinstance(value[0], dict))
    rows[0].clear()
    assert FORMS.problems("docs/reviews/post-v1/checkpoints.json", data)


def test_a_schema_that_does_not_exist_is_found():
    assert "does not exist" in FORMS.problems("docs/a.json", {"$schema": "tools/records/none.json"})[0]


def test_a_table_that_stands_as_lines_is_refused():
    data = load(GUIDE)
    data["blocks"].append({"lines": ["| a | b |", "|---|---|", "| 1 | 2 | 3 |"]})
    assert "not as rows" in FORMS.problems(GUIDE, data)[0]


def test_the_test_cases_of_the_watchlist_stand_in_their_columns():
    rows = [row for block in load("docs/specs/FEAT-242.json")["blocks"] for row in block.get("rows", []) if re.fullmatch(r"FEAT-242\.TC-\d+", str(row[0]))]
    cases = {row[0]: row for row in rows if len(row) == 9}
    assert cases["FEAT-242.TC-51"][6:] == ["integration", "feature, regression · automated", "critical"]
    assert cases["FEAT-242.TC-52"][6:] == ["integration", "feature · automated", "critical"]


def test_every_page_is_the_one_of_its_record(tmp_path, monkeypatch, capsys):
    assert page_record.build(True) == 0, capsys.readouterr().out
    assert len(list(page_record.records())) == 6
    (tmp_path / "docs/planning").mkdir(parents=True)
    for name in (PAGE, PAGE.replace(".json", ".html")):
        (tmp_path / name).write_bytes((ROOT / name).read_bytes())
    monkeypatch.setattr(page_record, "ROOT", tmp_path)
    assert page_record.build(True) == 0
    record = json.loads((tmp_path / PAGE).read_text(encoding="utf-8"))
    record["title"] += " changed"
    (tmp_path / PAGE).write_text(json.dumps(record), encoding="utf-8")
    assert page_record.build(True) == 1
    assert page_record.build(False) == 0
    assert page_record.build(True) == 0


def test_a_drawing_and_every_word_come_back():
    source = """<html><head><title>T</title></head><body><p>one <b>two</b> &lt;3</p>
<svg viewBox="0 0 1 1">
  <text>in the drawing</text></svg><table><tr><th>a</th></tr><tr><td class="x">1 &amp; 2</td></tr></table><div>loose <i>words</i><ul><li>x</li></ul></div></body></html>"""
    body = page_record.body_of(source)[1]
    after = page_record.page({"title": "T", "style": ["<style></style>"], "blocks": page_record.blocks(body[2])}, "x.json")
    again = page_record.body_of(after)[1]
    assert page_record.same_form(body[2]) == page_record.same_form(again[2])
    assert page_record.words_of(body[2]) == page_record.words_of(again[2])
    assert '<svg viewBox="0 0 1 1">\n  <text>in the drawing</text></svg>' in after


def test_a_record_names_the_owner_that_its_text_names():
    data = copy.deepcopy(load("observability/runbooks/source-down.json"))
    assert data["owner"] == rt.DEVELOPER == rt.owner_in(rt.text_of(data))
