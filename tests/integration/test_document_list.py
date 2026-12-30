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


def test_after_90_days_a_living_document_is_due_and_a_finished_one_never():
    book = {**BOOK, "rows": ROWS_OF_90_DAYS}
    late = documents.due(book, datetime.date(2026, 12, 31))
    assert {folder: [path for path, *_ in rows] for folder, rows in late.items()} == {
        "docs/": ["docs/b.md"], "docs/reviews/fe-design/": ["docs/reviews/fe-design/tokens.proposed.json"]}
    assert [path for path, *_ in documents.due(book, datetime.date(2027, 1, 1))["docs/"]] == ["docs/b.md", "docs/a.json"]


def test_every_late_document_stands_in_the_one_task_of_its_folder(tmp_path):
    day = datetime.date(2028, 1, 1)
    documents.write_due(BOOK, day, tmp_path)
    tasks = [one.split("\t") for one in (tmp_path / "tasks.txt").read_text(encoding="utf-8").splitlines()]
    assert len({title for _, _, title in tasks}) == len(tasks)
    written = "".join((tmp_path / file).read_text(encoding="utf-8") for file, _, _ in tasks)
    living = [row[0] for row in BOOK["rows"] if not documents.is_finished(BOOK, row[0])]
    assert written.count("- [ ] ") == len(living)
    assert all(f"`{path}`" in written for path in living)
    assert max((tmp_path / file).stat().st_size for file, _, _ in tasks) < 60_000   # GitHub takes 65536 letters


def test_new_words_raise_the_version_and_keep_the_day(monkeypatch):
    texts = {"docs/a.json": (documents.IN_FILE, "", None), "docs/b.md": (None, "bbbb", None), "docs/c.md": (None, "cccc", "developer")}
    monkeypatch.setattr(documents, "told", texts.get)
    rows = documents.written({**BOOK, "rows": ROWS}, sorted(texts), DAY)
    assert rows[1] == ["docs/b.md", "tech-lead", "2026-12-20", "1.0.1", "bbbb"]
    assert rows[2] == ["docs/c.md", "developer", "2026-12-31", "1.0.0", "cccc"]


def test_the_version_of_another_document_is_no_new_word():
    assert documents.checksum("from x 1.2.0-dev.3+new-words") == documents.checksum("from x 1.3.0+other-words\r\n".rstrip())
    assert documents.checksum("one") != documents.checksum("two")


WEEKLY = yaml.safe_load((ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8"))["jobs"]["read-again"]["steps"][-1]["run"]
GH = """#!/bin/bash
[ "$2" = list ] && cat "$RUNNER_TEMP/github.txt"
echo "$2 $3 $*" >> "$RUNNER_TEMP/calls.txt"
"""


def test_the_weekly_job_keeps_one_open_task_for_each_folder(tmp_path):
    (tmp_path / "bin").mkdir()
    for name, text in {"gh": GH, "sleep": "#!/bin/bash\n"}.items():
        (tmp_path / "bin" / name).write_text(text, encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    (tmp_path / "github.txt").write_text("7\tRead again: docs/\n8\tRead again: docs/old/\n", encoding="utf-8")
    documents.write_due({**BOOK, "rows": ROWS_OF_90_DAYS}, DAY, tmp_path / "due")
    env = {"PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path), "GITHUB_REPOSITORY": "o/r"}
    subprocess.run(["bash", "-eo", "pipefail", "-c", WEEKLY], env=env, check=True)
    calls = [one.split(" ")[:2] for one in (tmp_path / "calls.txt").read_text(encoding="utf-8").splitlines()]
    assert calls == [["list", "--repo"], ["edit", "7"], ["create", "--repo"], ["close", "8"]]
