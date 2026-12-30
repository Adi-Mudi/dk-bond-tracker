"""Every part of other people has marks by fixed limits, and a bad mark has its reason: planted mistakes must be found."""

import copy
import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("gen_library_marks", ROOT / "tools/stack/gen_library_marks.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


@pytest.fixture
def files():
    return [copy.deepcopy(tool.load(name)) for name in (tool.REGISTER, tool.HAND, tool.OUT)]


def test_the_real_files_have_no_problem(files):
    assert tool.problems(*files) == []
    assert "gen_library_marks.py --check" in (ROOT / "Makefile").read_text(encoding="utf-8")


def new_part(register, hand, given):
    register["components"].append({**register["components"][0], "id": "ST-99", "name": "leftpad"})


def raised(register, hand, given):
    next(c for c in register["components"] if c["id"] == "ST-07")["version"] = "9.9.9"


def no_risk(register, hand, given):
    del hand["parts"]["ST-08"]["risk"]


def prettier(register, hand, given):
    given["parts"]["ST-08"]["marks"]["security"] = 5


def no_unsafe(register, hand, given):
    hand["parts"]["ST-10"]["unsafe"] = " "


def gone(register, hand, given):
    register["components"] = [c for c in register["components"] if c["id"] != "ST-64"]


def closed(register, hand, given):
    given["parts"]["ST-07"]["source"]["archived"] = True


@pytest.mark.parametrize(
    ("plant", "words"),
    [
        (new_part, "ST-99 leftpad: no marks"),
        (raised, "the marks are for 3.1.3, we use 9.9.9"),
        (no_risk, "ST-08 waitress: bad marks for security, rhythm, and no line"),
        (prettier, "ST-08 waitress: the marks do not fit"),
        (no_unsafe, "ST-10 httpx: unsafe is empty"),
        (gone, "ST-64: is not in the register"),
        (closed, "ST-07 flask: bad marks for closed by its makers"),
    ],
)
def test_a_planted_mistake_is_found(files, plant, words):
    plant(*files)
    assert any(words in one for one in tool.problems(*files)), tool.problems(*files)


def test_the_limits():
    assert [tool.step("answers", d) for d in (14, 15, 60, 61, 121)] == [5, 4, 3, 2, 1]
    assert [tool.step("rhythm", d) for d in (180, 181, 730, 731)] == [5, 4, 2, 1]


def test_an_answer_comes_from_another_person_and_not_from_a_program():
    def said(day, who, kind="User"):
        return {"createdAt": f"2027-01-{day:02}T00:00:00Z", "author": {"login": who, "__typename": kind}}

    now = datetime(2027, 1, 31, tzinfo=UTC)
    item = {**said(1, "asker"), "comments": {"nodes": [said(2, "asker"), said(3, "robot", "Bot"), said(5, "helper")]}}
    assert tool.first_answer(item, now) == 4
    item["comments"]["nodes"].pop()
    assert tool.first_answer(item, now) > 1000


def test_the_package_tree_comes_from_the_lock_file():
    marks = json.loads((ROOT / tool.OUT).read_text(encoding="utf-8"))["parts"]
    assert marks["ST-07"]["brings"] == 6
