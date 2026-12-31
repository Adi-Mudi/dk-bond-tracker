"""A record is a JSON file; every other format needs its reason in tools/records/formats.json."""

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/records"))
import check_formats as formats  # noqa: E402 - the folder stands in the path only now

BOOK = json.loads((ROOT / formats.LIST).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def names():
    return formats.files()


def test_the_project_keeps_the_formats(names):
    assert formats.problems(BOOK, names) == []


@pytest.mark.parametrize("name", [
    "docs/reviews/new.md", "docs/reviews/new.csv", "docs/planning/new.yaml", "design/db/new.txt", "docs/new.docx", "design/new.xlsx",
    "docs/planning/new.html", "docs/reviews/NEW.MD", "observability/runbooks/new.md", "contracts/new.yaml", "notes.md",
    "design/frontend/stitch/confirmed/goals/new.md", "docs/user/how-to/deeper/new.html", "tools/records/new.toml",
    "docs/reviews/x/NOTES", "docs/reviews/x/notes.xml", "design/db/run.log", "docs/new.org", "docs/new.pptx", "docs/new.md.bak", "observability/new.txt",
    "docs/planning/design-status-2.html", "design/frontend/stitch/confirmed/goals/NOTES",
])
def test_a_new_record_in_another_format_is_refused(names, name):
    assert [name in one for one in formats.problems(BOOK, [*names, name])] == [True]


@pytest.mark.parametrize("name", ["docs/new/README.md", ".agents/skills/new/SKILL.md", ".github/workflows/new.yml", "docs/new.json"])
def test_a_platform_file_and_a_file_of_a_tool_may_stay(names, name):
    assert formats.problems(BOOK, [*names, name]) == []


def test_a_line_that_fits_no_file_goes(names):
    book = copy.deepcopy(BOOK)
    book["designs"][0]["paths"].append("design/gone.html")
    book["open_exception"]["files"].append("gone.md")
    assert len(formats.problems(book, names)) == 2


def test_a_hidden_new_file_in_docs_is_seen():
    planted = ROOT / "docs/planted-by-a-test.md"
    planted.write_text("x", encoding="utf-8")
    try:
        assert planted.relative_to(ROOT).as_posix() in formats.files()
    finally:
        planted.unlink()


def test_the_store_of_python_is_no_record():
    store = ROOT / "docs/reviews/requirements/__pycache__"
    mine = not store.exists()
    store.mkdir(exist_ok=True)
    planted = store / "planted-by-a-test.pyc"
    planted.write_bytes(b"x")
    try:
        assert not [one for one in formats.files() if "__pycache__" in one]
    finally:
        planted.unlink()
        if mine:
            store.rmdir()
