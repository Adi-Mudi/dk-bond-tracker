"""Every document has an owner, a day of its last reading and a version (docs/records.json)."""

import copy
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/records"))
import document_list as documents  # noqa: E402 - the folder stands in the path only now

BOOK = json.loads((ROOT / documents.LIST).read_text(encoding="utf-8"))
TODAY = datetime.datetime.now(documents.HOME).date()
ROWS = [
    ["docs/a.json", "developer", "2026-12-01", "in the file", ""],
    ["docs/b.md", "tech-lead", "2026-12-20", "1.0.0", "aaaa"],
]
NOW = {"docs/a.json": (documents.IN_FILE, "", "developer"), "docs/b.md": (None, "aaaa", None)}
DAY = datetime.date(2026, 12, 31)


DAYS = {"docs/a.json": "2026-12-01"}


def found(change=None, names=("docs/a.json", "docs/b.md"), now=NOW, days=DAYS):
    book = {**BOOK, "rows": copy.deepcopy(ROWS)}
    if change:
        change(book["rows"])
    return documents.problems(book, list(names), DAY, now.get, days.get)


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


def test_the_list_and_the_document_name_the_same_day():
    assert "changed on 2026-12-05, the list says 2026-12-01" in found(days={"docs/a.json": "2026-12-05"})[0]


def test_the_list_and_the_document_name_the_same_owner():
    assert "names the owner developer" in found(lambda rows: rows[0].__setitem__(1, "tech-lead"))[0]


@pytest.mark.parametrize(("name", "text", "owner"), [
    ("a.md", "# A\n\nOwner: the Developer · Version: 1", "developer"), ("a.md", "| Owner | the Developer (data owner) |", "developer"),
    ("a.md", "- **Owner:** Claude", "tech-lead"), ("a.md", "The owner taps Save.", None),
    ("a.json", '{"owner": "the Developer (contract owner)"}', "developer"), ("a.json", '{"owner": "Claude; signed by the Developer"}', "tech-lead"),
    ("a.json", "[]", None),
])
def test_the_owner_is_read_from_the_document(name, text, owner):
    assert documents.named_owner(name, text) == owner


ROWS_OF_90_DAYS = [
    ["docs/a.json", "developer", "2026-10-02", "in the file", ""], ["docs/b.md", "tech-lead", "2026-10-01", "1.0.0", "a"],
    ["docs/reviews/c.json", "tech-lead", "2026-01-01", "in the file", ""], ["docs/planning/locks/d.json", "tech-lead", "2026-01-01", "in the file", ""],
    ["docs/reviews/fe-design/tokens.proposed.json", "tech-lead", "2026-01-01", "in the file", ""],
]
OLD = ["docs/planning/locks/d.json", "docs/reviews/c.json", "docs/reviews/fe-design/tokens.proposed.json"]


def test_after_90_days_every_document_is_due_a_finished_record_too():
    book = {**BOOK, "rows": ROWS_OF_90_DAYS}
    assert [row[0] for row in documents.due(book, datetime.date(2026, 12, 31))] == [*OLD, "docs/b.md"]
    assert [row[0] for row in documents.due(book, datetime.date(2027, 1, 1))]== [*OLD, "docs/b.md", "docs/a.json"]


def test_every_late_document_has_its_own_line(tmp_path):
    documents.write_due(BOOK, datetime.date(2028, 1, 1), tmp_path / "due.txt")
    lines = [one.split("\t") for one in (tmp_path / "due.txt").read_text(encoding="utf-8").splitlines()]
    assert sorted(path for path, _, _ in lines) == sorted(row[0] for row in BOOK["rows"])
    assert not {"finished", "living"} & set(BOOK)   # no document is left out
    assert {account for _, account, _ in lines} == {"Adi-Mudi"}


def test_the_task_says_changed_until_somebody_read_the_document(tmp_path):
    documents.write_due({**BOOK, "read": ["docs/b.md"], "rows": ROWS_OF_90_DAYS}, datetime.date(2027, 1, 1), tmp_path / "due.txt")
    words = {one.split("\t")[0]: one for one in (tmp_path / "due.txt").read_text(encoding="utf-8").splitlines()}
    assert "(last read 2026-10-01," in words["docs/b.md"]
    assert "(last changed 2026-10-02," in words["docs/a.json"]


def test_new_words_raise_the_version_and_keep_the_day(monkeypatch):
    texts = {"docs/a.json": (documents.IN_FILE, "", None), "docs/b.md": (None, "bbbb", None), "docs/c.md": (None, "cccc", "developer")}
    monkeypatch.setattr(documents, "told", texts.get)
    rows = documents.written({**BOOK, "rows": ROWS}, sorted(texts), DAY)
    assert rows[1] == ["docs/b.md", "tech-lead", "2026-12-20", "1.0.1", "bbbb"]
    assert rows[2] == ["docs/c.md", "developer", "2026-12-31", "1.0.0", "cccc"]


def test_the_version_of_another_document_is_no_new_word():
    assert documents.checksum("from x 1.2.0-dev.3+new-words") == documents.checksum("from x 1.3.0+other-words\r\n".rstrip())
    assert documents.checksum("one") != documents.checksum("two")


JOB = yaml.safe_load((ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8"))["jobs"]["read-again"]
GITHUB = """#!/usr/bin/env python3
import json, os, sys
home = os.environ["RUNNER_TEMP"]
issues = json.load(open(home + "/issues.json"))
said = sys.argv[1:]
value = lambda name: said[said.index(name) + 1]
if said[1] == "list":
    assert int(value("--limit")) >= 2 * len(issues)
    print("".join(f"{number}\\t{title}\\n" for number, title in issues.items() if title.startswith("Read again: ")), end="")
elif said[1] == "create":
    assert value("--assignee") and value("--body")
    issues[str(len(issues) + 1000)] = value("--title")
elif said[1] == "close":
    del issues[said[2]]
json.dump(issues, open(home + "/issues.json", "w"))
"""


@pytest.fixture
def github(tmp_path):
    """A false GitHub that keeps its issues in a file; run(paths that are due, most texts of one run) gives the exit code."""
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/gh").write_text(GITHUB, encoding="utf-8")
    (tmp_path / "bin/gh").chmod(0o755)
    issues = tmp_path / "issues.json"
    issues.write_text('{"7": "Another issue"}', encoding="utf-8")

    def run(paths, most=400):
        (tmp_path / "due.txt").write_text("".join(f"{one}\tAdi-Mudi\twords\n" for one in paths), encoding="utf-8")
        env = {"PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path), "GITHUB_REPOSITORY": "o/r", "MOST": str(most), "PAUSE": "0",
               "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.txt")}
        done = subprocess.run(["bash", "-e", "-c", JOB["steps"][-1]["run"]], env=env, capture_output=True, text=True, check=False)
        return done.returncode, sorted(json.loads(issues.read_text(encoding="utf-8")).values())

    return run


def titles(*paths):
    return sorted(["Another issue", *(f"Read again: {one}" for one in paths)])


def test_one_task_for_each_document_and_never_a_second_one(github):
    assert github(["docs/a.json", "docs/a.json.md"]) == (0, titles("docs/a.json", "docs/a.json.md"))
    assert github(["docs/a.json", "docs/a.json.md"]) == (0, titles("docs/a.json", "docs/a.json.md"))


def test_a_task_closes_when_its_document_was_read_and_no_other_issue_does(github):
    github(["docs/a.json", "docs/b.md"])
    assert github(["docs/b.md"]) == (0, titles("docs/b.md"))
    assert github([]) == (0, titles())


def test_a_run_that_cannot_make_all_is_red_and_the_next_one_goes_on(github):
    paths = [f"docs/{number}.json" for number in range(5)]
    assert github(paths, most=2) == (1, titles(*paths[:2]))
    assert github(paths, most=2) == (1, titles(*paths[:4]))
    assert github(paths, most=2) == (0, titles(*paths))


def test_the_job_keeps_the_limits_of_github():
    most, pause = (int(JOB["steps"][-1]["env"][name]) for name in ("MOST", "PAUSE"))
    assert most < 500
    assert pause * 80 > 60 * 1   # GitHub takes 80 new texts in a minute
    assert most * (pause + 3) < JOB["timeout-minutes"] * 60


def test_a_reading_is_written_down(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    (tmp_path / documents.LIST).write_text(documents.dump({**BOOK, "rows": ROWS}), encoding="utf-8")
    monkeypatch.setattr(documents, "ROOT", tmp_path)
    assert documents.main(["--read", "docs/b.md"]) == 0
    new = json.loads((tmp_path / documents.LIST).read_text(encoding="utf-8"))
    assert new["read"] == ["docs/b.md"]
    assert [row[2] for row in new["rows"]] == ["2026-12-01", TODAY.isoformat()]
