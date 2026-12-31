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
    del hand["parts"]["ST-11"]["risk"]


def prettier(register, hand, given):
    given["parts"]["ST-11"]["marks"]["security"] = 5


def no_unsafe(register, hand, given):
    hand["parts"]["ST-11"]["unsafe"] = " "


def gone(register, hand, given):
    register["components"] = [c for c in register["components"] if c["id"] != "ST-64"]


def closed(register, hand, given):
    given["parts"]["ST-07"]["source"]["archived"] = True


def empty_fact(register, hand, given):
    given["parts"]["ST-07"]["source"]["questions_read"] = None


def no_score_unsaid(register, hand, given):
    hand["parts"]["ST-48"]["risk"] = "none for security: it only groups faults"


def build_tool_without_upkeep(register, hand, given):
    del next(c for c in register["components"] if c["id"] == "ST-21")["upkeep"]


def newer_one_called_none(register, hand, given):
    part = next(c for c in register["components"] if c["id"] == "ST-06")
    part["upkeep"]["last_big_versions"][0]["our_work"] = "none: it was there before we began"


def app_part(register, hand, given):
    register["components"].append({**register["components"][0], "id": "ST-98", "name": "chart", "scope": "app"})


def silent_reader(register, hand, given):
    hand["on_the_page"]["ST-14"]["screen_reader"] = " "


def no_source(register, hand, given):
    hand["on_the_page"]["ST-46"]["sources"] = []


def no_day(register, hand, given):
    hand["on_the_page"]["ST-46"]["read_on"] = "today"


def older(register, hand, given):
    hand["on_the_page"]["ST-01"]["version"] = "3.0.0"


def no_reason(register, hand, given):
    hand["draws_nothing"]["ST-12"] = ""


@pytest.mark.parametrize(
    ("plant", "words"),
    [
        (app_part, "ST-98 chart: neither in on_the_page"),
        (silent_reader, "ST-14: screen_reader is empty"),
        (no_source, "ST-46: no source"),
        (no_day, "ST-46: no day of the reading"),
        (older, "ST-01 Flutter SDK: on_the_page was read for 3.0.0"),
        (no_reason, "ST-12: no reason why it draws nothing"),
        (empty_fact, "ST-07: flask has no questions_read, and nothing says why"),
        (no_score_unsaid, "ST-48 crypto: the OpenSSF has no result for it"),
        (build_tool_without_upkeep, "ST-21: the register has no or old lines"),
        (newer_one_called_none, "ST-06 CPython: the register has no or old lines"),
        (new_part, "ST-99 leftpad: no marks"),
        (raised, "the marks are for 3.1.3, we use 9.9.9"),
        (no_risk, "ST-11 SQLite: bad marks for security, exit, and no line"),
        (prettier, "ST-11 SQLite: the marks do not fit"),
        (no_unsafe, "ST-11 SQLite: unsafe is empty"),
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


def test_the_page_of_an_android_part_is_a_file_that_google_gives_out(monkeypatch):
    opened = []

    class Answer:
        def __init__(self):
            self.headers = {"Last-Modified": "Wed, 25 Nov 2026 10:00:00 GMT"}

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    monkeypatch.setattr(tool, "text_of", lambda address: opened.append(address) or "<version>9.5.3</version>")
    monkeypatch.setattr(tool.urllib.request, "urlopen", lambda *_, **__: Answer())
    told = tool.of_google_maven("com.example:part", datetime(2026, 12, 31, tzinfo=UTC))
    assert opened == [told["page"]] == ["https://dl.google.com/android/maven2/com/example/part/maven-metadata.xml"]


def test_the_package_tree_comes_from_the_lock_file():
    marks = json.loads((ROOT / tool.OUT).read_text(encoding="utf-8"))["parts"]
    assert marks["ST-07"]["brings"] == 6
