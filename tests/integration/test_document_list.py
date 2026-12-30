"""Every document has an owner, a day of its last reading and a version (docs/records.json)."""

import copy
import datetime
import json
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/records"))
import document_list as documents  # noqa: E402 - the folder stands in the path only now

BOOK = json.loads((ROOT / documents.LIST).read_text(encoding="utf-8"))
TODAY = datetime.datetime.now(documents.HOME).date()
ROWS = [
    ["docs/a.json", "developer", "2026-12-01", "in the file", ""],
    ["docs/b.md", "tech-lead", "2026-12-20", "1.0.0", "aaaa"],
]
NOW = {"docs/a.json": (documents.IN_FILE, ""), "docs/b.md": (None, "aaaa")}
DAY = datetime.date(2026, 12, 31)


def found(change=None, names=("docs/a.json", "docs/b.md"), now=NOW):
    book = {**BOOK, "rows": copy.deepcopy(ROWS)}
    if change:
        change(book["rows"])
    return documents.problems(book, list(names), DAY, now.get)


def test_the_list_of_the_project_is_complete_and_true():
    jsonschema.validate(BOOK, json.loads((ROOT / "tools/records/records.schema.json").read_text(encoding="utf-8")))
    assert documents.problems(BOOK, documents.documents(), TODAY) == []
    assert (ROOT / documents.LIST).read_text(encoding="utf-8") == documents.dump(BOOK)


def test_a_good_list_passes():
    assert found() == []


@pytest.mark.parametrize(("place", "value", "words"), [
    (1, "nobody", "is not known"), (1, "", "is not known"), (2, "2027-01-01", "no day"), (2, "2026-13-01", "no day"), (2, "", "no day"),
    (2, "20261220", "no day"), (3, "", "version"), (3, "in the file", "version"), (4, "bbbb", "its version did not"),
])
def test_a_wrong_row_is_found(place, value, words):
    gaps = found(lambda rows: rows[1].__setitem__(place, value))
    assert len(gaps) == 1
    assert words in gaps[0]


def test_a_missing_a_gone_and_a_double_row_are_found():
    assert "is not in the list" in found(names=("docs/a.json", "docs/b.md", "docs/new.json"))[0]
    assert "does not exist" in found(names=("docs/a.json",))[0]
    assert "stands twice" in found(lambda rows: rows.append(rows[0]))[0]


def test_after_90_days_a_living_document_is_due_and_a_finished_one_never():
    rows = [["docs/a.json", "developer", "2026-10-02", "in the file", ""], ["docs/b.md", "tech-lead", "2026-10-01", "1.0.0", "a"],
            ["docs/reviews/c.json", "tech-lead", "2026-01-01", "in the file", ""], ["docs/planning/locks/d.json", "tech-lead", "2026-01-01", "in the file", ""]]
    assert documents.due({**BOOK, "rows": rows}, datetime.date(2026, 12, 31)) == [("docs/b.md", "Adi-Mudi")]
    assert documents.due({**BOOK, "rows": rows}, datetime.date(2027, 1, 1))[1] == ("docs/a.json", "Adi-Mudi")


def test_new_words_raise_the_version_and_keep_the_day(monkeypatch):
    texts = {"docs/a.json": (documents.IN_FILE, ""), "docs/b.md": (None, "bbbb"), "docs/c.md": (None, "cccc")}
    monkeypatch.setattr(documents, "told", texts.get)
    rows = documents.written({**BOOK, "rows": ROWS}, sorted(texts), DAY)
    assert rows[1] == ["docs/b.md", "tech-lead", "2026-12-20", "1.0.1", "bbbb"]
    assert rows[2] == ["docs/c.md", "tech-lead", "2026-12-31", "1.0.0", "cccc"]


def test_the_version_of_another_document_is_no_new_word():
    assert documents.checksum("from x 1.2.0-dev.3+new-words") == documents.checksum("from x 1.3.0+other-words\r\n".rstrip())
    assert documents.checksum("one") != documents.checksum("two")


def test_the_weekly_job_opens_one_issue_for_each():
    text = (ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8")
    assert "document_list.py --due" in text
    assert '--title "Read again: $path" --assignee "$account"' in text
