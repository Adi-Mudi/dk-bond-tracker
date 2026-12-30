"""The options we did not choose have the same facts as our parts: planted gaps must be found (kit: Adding a Library 2, 3, 5)."""

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/stack"))
spec = importlib.util.spec_from_file_location("gen_library_options", ROOT / "tools/stack/gen_library_options.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
marks = tool.marks


@pytest.fixture
def files():
    names = {"register": marks.REGISTER, "matrix": tool.MATRIX, "hand": tool.HAND, "facts": tool.OUT, "used": marks.OUT}
    return {key: copy.deepcopy(marks.load(name)) for key, name in names.items()}


def area(files, number):
    return next(a for a in files["matrix"]["areas"] if a["adr"] == number)


def row(files, number, option):
    return files["facts"]["areas"][number][option][0]


def test_the_real_files_have_no_problem(files):
    assert tool.problems(**files) == []
    assert "gen_library_options.py --check" in (ROOT / "Makefile").read_text(encoding="utf-8")


def new_choice(files):
    files["matrix"]["areas"].append({**area(files, "0006"), "adr": "0099"})


def no_need(files):
    files["hand"]["areas"]["0009"]["needs"]["offline"] = " "


def no_built_in(files):
    files["hand"]["areas"]["0009"]["built_in"] = ""


def two_options(files):
    for options in (area(files, "0007")["options"], files["hand"]["areas"]["0007"]["options"]):
        del options["Gunicorn 27.0.1"]


def later_one_gone(files):
    del files["hand"]["areas"]["0011"]["options"]["Navigator (built into Flutter)"]


def unknown_option(files):
    area(files, "0009")["options"]["pycurl 7"] = [5, 5, 5, 5, 5]


def no_facts(files):
    del files["facts"]["areas"]["0009"]["Requests 2.34.2"]


def no_maker(files):
    row(files, "0009", "Requests 2.34.2")["package"]["publisher"] = None


def other_package(files):
    row(files, "0009", "Requests 2.34.2")["package"]["names_our_source"] = False


def not_counted(files):
    row(files, "0009", "Requests 2.34.2")["brings"] = None


def no_way_of_calling(files):
    del files["hand"]["areas"]["0009"]["options"]["Requests 2.34.2"]["api"]


def other_fit(files):
    files["hand"]["areas"]["0009"]["options"]["Requests 2.34.2"]["fit"] = 1


def low_score(files):
    area(files, "0009")["risk"] = "none new"


def one_person(files):
    area(files, "0013")["risk"] = "none new"


def no_limit(files):
    del files["matrix"]["limits"]


def better_one(files):
    del files["hand"]["areas"]["0009"]["kept"]


def old_reason(files):
    files["hand"]["areas"]["0006"]["kept"] = {"Bottle 0.13.5": "it was better at some time in the past"}


def never_compared(files):
    files["register"]["components"].append({**files["register"]["components"][0], "id": "ST-99", "name": "leftpad"})


@pytest.mark.parametrize(
    ("plant", "words"),
    [
        (new_choice, "ADR-0099: no needs and options"),
        (no_need, "ADR-0009: the need offline is empty"),
        (no_built_in, "ADR-0009: nothing says what we already have"),
        (two_options, "ADR-0007: fewer than 3 options"),
        (later_one_gone, "ADR-0011: fewer than 3 options"),
        (unknown_option, "ADR-0009: pycurl 7 stands in one of the two lists only"),
        (no_facts, "ADR-0009 Requests 2.34.2: no facts of requests (PyPI)"),
        (no_maker, "ADR-0009 Requests 2.34.2: requests has no publisher"),
        (other_package, "is it the right package?"),
        (not_counted, "nobody counted what requests brings"),
        (no_way_of_calling, "ADR-0009 Requests 2.34.2: no mark and line for its way of calling"),
        (other_fit, "ADR-0009 Requests 2.34.2: fit is not the one of the matrix"),
        (low_score, "the risk does not name the safety score of httpx (4.4 of 10)"),
        (one_person, "the risk does not say that one person keeps flutter_secure_storage"),
        (no_limit, "no limit for the safety score"),
        (better_one, "ADR-0009: the facts speak for Requests 2.34.2, and nothing says why we keep ours"),
        (old_reason, "ADR-0006: the line kept for Bottle 0.13.5 is not needed any more"),
        (never_compared, "ST-99 leftpad: needs either an area in the matrix or a line"),
    ],
)
def test_a_planted_gap_is_found(files, plant, words):
    plant(files)
    found = tool.problems(**files)
    assert any(words in one for one in found), found


def test_a_part_that_we_use_elsewhere_is_judged_for_this_job(files):
    """Werkzeug fits its own job fully, but as a server for real work its makers forbid it."""
    listed = files["hand"]["areas"]["0007"]["options"]["Werkzeug development server"]
    own = [files["used"]["parts"]["ST-57"]]
    assert own[0]["marks"]["fit"] == 5
    assert tool.as_option(own, listed)["fit"] == 3


def test_the_decision_shows_the_facts():
    page = json.loads((ROOT / "docs/adr/0009-back-end-http-client.json").read_text(encoding="utf-8"))
    assert page["needs"].keys() == set(tool.NEEDS)
    assert page["what_we_already_have"]
    later = page["looked_at_later"]["options"]
    assert all(o.get("packages") or o.get("no_public_facts") for o in [*page["considered_options"], *later])


def test_a_later_look_does_not_rewrite_a_decision(files):
    """An option of 2026-12-31 stands beside the decision of 2026-12-21, never inside it."""
    page = json.loads((ROOT / "docs/adr/0011-routing.json").read_text(encoding="utf-8"))
    assert [o["option"] for o in page["considered_options"]] == list(area(files, "0011")["options"])
    assert [o["option"] for o in page["looked_at_later"]["options"]] == list(tool.later(files["hand"]["areas"]["0011"]))


def test_the_register_says_how_often_new_versions_come(files):
    for part in files["register"]["components"]:
        if part["id"] in files["used"]["parts"]:
            assert part["upkeep"].keys() == {"rhythm", "support", "last_big_versions"}, part["id"]
    files["register"]["components"][0]["upkeep"] = None
    assert any(
        "the register has no or old lines" in one
        for one in marks.problems(files["register"], marks.load(marks.HAND), files["used"])
    )


def test_a_big_step_brings_its_hours():
    changes = {
        "changes": [
            {"package": "x", "kind": "raised", "to": "3.0.0", "hours": 5},
            {"package": "x", "kind": "raised", "to": "2.0.0"},
        ]
    }
    found = {
        "releases_in_24_months": 10,
        "majors": [{"version": "3.0.0", "date": "2026-12-01"}, {"version": "2.0.0", "date": "2025-12-01"}],
    }
    told = marks.upkeep(found, marks.our_work(changes, "x"))
    assert [one["our_work"] for one in told["last_big_versions"]] == ["5 hours", "none: it was there before we began"]
    assert told["rhythm"] == "10 releases in 24 months, about one in 73 days"


def test_the_first_release_of_each_big_version():
    dated = {
        "3.1.0": "2026-05-01",
        "3.0.0": "2026-01-01",
        "2.9.0": "2025-01-01",
        "0.4.1": "2024-02-01",
        "0.4.0": "2024-01-01",
    }
    assert [one["version"] for one in marks.majors(dated)] == ["3.0.0", "2.9.0", "0.4.0"]
