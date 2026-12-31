"""Every part in use has its signed page, written from the records: planted gaps must be found (kit: Adding a Library 14.1)."""

import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/stack"))
spec = importlib.util.spec_from_file_location("gen_part_pages", ROOT / "tools/stack/gen_part_pages.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
marks, changes = tool.marks, tool.changes


@pytest.fixture
def files():
    names = (marks.REGISTER, tool.others.MATRIX, tool.others.HAND, marks.OUT, changes.ANSWERS, changes.PAGES, tool.OUT, tool.TRIALS)
    return [copy.deepcopy(marks.load(name)) for name in names]


def told(files):
    register, answers, by_hand, stored = files[0], *files[4:7]
    return tool.problems(register, tool.pages(*files), stored, answers, by_hand, files[7])


def part(files, number):
    return next(c for c in files[0]["components"] if c["id"] == number)


def test_the_real_pages_have_no_problem(files):
    assert told(files) == []
    assert "gen_part_pages.py --check" in (ROOT / "Makefile").read_text(encoding="utf-8")


def new_part(files):
    files[0]["components"].append({**part(files, "ST-62"), "id": "ST-99", "name": "leftpad"})


def raised(files):
    part(files, "ST-62")["version"] = "2027.1.1"


def no_page(files):
    del files[6]["parts"]["certifi"]


def old_page(files):
    files[3]["parts"]["ST-62"]["newest_release"] = "2020-01-01"


def no_general_answer(files):
    del files[4]["kinds"]["tool"]["8.8"]


def nicer_trial(files):
    group = next(g for g in files[7]["groups"] if "ST-62" in g["parts"])
    next(o for o in group["options"] if o["option"] == group["chosen"])["start_ms"]["middle"] = 1


def inherited(files):
    del files[4]["kinds"]["app package"]["4.7"]["why"]


@pytest.mark.parametrize(
    ("plant", "words"),
    [
        (new_part, "leftpad: no page"),
        (raised, "certifi: the tech lead has not signed for 2027.1.1"),
        (no_page, "certifi: no page"),
        (old_page, "certifi: its page does not fit the records"),
        (no_general_answer, "certifi: point 8.8 has no answer"),
        (nicer_trial, "certifi: its page does not fit the records"),
        (inherited, "certifi: point 4.7 is open or has no reason"),
    ],
)
def test_a_planted_gap_is_found(files, plant, words):
    plant(files)
    found = told(files)
    assert any(words in one for one in found), found


def test_what_waits_for_old_parts_does_not_wait_for_a_new_one(files):
    files[4]["kinds"]["app package"]["waiting"] = {"6.2": "line 99: a trial of this part"}
    del files[4]["kinds"]["app package"]["6.2"], files[6]["parts"]["certifi"]["points"]["6.2"]
    book, points = files[4] | files[6], changes.kit_points()
    assert changes.page_gaps("certifi", "2026.11.20", book, points, in_use=True) == []
    assert any("point 6.2" in one for one in changes.page_gaps("certifi", "2026.11.20", book, points))


def test_a_part_of_two_choices_shows_the_one_that_brought_it_in(files):
    assert "0012-app-http-client" in files[6]["parts"]["http"]["points"]["7.1"]["why"]


def test_a_font_claims_no_daily_search(files):
    assert "searched" not in files[6]["parts"]["Inter"]["points"]["4.5"]["why"]


def test_no_part_of_the_app_says_that_it_is_never_in_the_app(files):
    kinds = files[4]["kinds"]
    for kind in ("app package", "frame", "font"):
        found = [
            point
            for point, one in changes.of_kind(kinds, kind).items()
            if "never inside the app" in one["why"] or "not in the app" in one["why"]
        ]
        assert found == [], kind
