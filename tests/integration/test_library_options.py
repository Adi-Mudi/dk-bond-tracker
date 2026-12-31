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
    files["hand"]["areas"]["0067"]["needs"]["offline"] = " "


def no_built_in(files):
    files["hand"]["areas"]["0067"]["built_in"] = ""


def two_options(files):
    for options in (area(files, "0058")["options"], files["hand"]["areas"]["0058"]["options"]):
        for name in list(options)[2:]:
            del options[name]


def later_one_gone(files):
    del files["hand"]["areas"]["0011"]["options"]["Navigator (built into Flutter)"]


def unknown_option(files):
    area(files, "0067")["options"]["pycurl 7"] = [5, 5, 5, 5, 5]


def no_facts(files):
    del files["facts"]["areas"]["0067"]["HTTPX 0.29.0 (the decision until now)"]


def no_maker(files):
    row(files, "0067", "HTTPX 0.29.0 (the decision until now)")["package"]["publisher"] = None


def other_package(files):
    row(files, "0067", "HTTPX 0.29.0 (the decision until now)")["package"]["names_our_source"] = False


def not_counted(files):
    row(files, "0067", "HTTPX 0.29.0 (the decision until now)")["brings"] = None


def no_way_of_calling(files):
    del files["hand"]["areas"]["0067"]["options"]["HTTPX 0.29.0 (the decision until now)"]["api"]


def other_fit(files):
    files["hand"]["areas"]["0067"]["options"]["HTTPX 0.29.0 (the decision until now)"]["fit"] = 1


def low_score(files):
    area(files, "0055")["risk"] = "none new"


def one_person(files):
    area(files, "0013")["risk"] = "none new"


def no_limit(files):
    del files["matrix"]["limits"]


def better_one(files):
    del files["hand"]["areas"]["0067"]["kept"]


def old_reason(files):
    files["hand"]["areas"]["0006"]["kept"] = {"Bottle 0.13.5": "it was better at some time in the past"}


def dio(files):
    return row(files, "0012", next(n for n in files["hand"]["areas"]["0012"]["options"] if n.startswith("dio")))


def facts_replaced_by_a_word(files):
    name = next(n for n in files["hand"]["areas"]["0012"]["options"] if n.startswith("dio"))
    del files["facts"]["areas"]["0012"][name]
    one = files["hand"]["areas"]["0012"]["options"][name]
    del one["parts"]
    one |= {"own": "our own code: no maker", "link": "https://example.org"}


def a_word_that_says_nothing(files):
    files["hand"]["areas"]["0012"]["options"]["HttpClient (built into Dart)"]["own"] = "x"


def no_answer_time(files):
    dio(files)["source"]["answer_days"] = None


def no_points(files):
    dio(files)["package"]["points"] = None


def no_tests(files):
    dio(files)["source"] |= {"tests": None, "change_list": None}


def no_keeper(files):
    dio(files)["source"]["run_by"] = None


def no_score_and_no_reason(files):
    dio(files)["empty"].pop("scorecard")


def no_security_page(files):
    del dio(files)["source"]["security_page"]


def facts_of_an_older_version(files):
    dio(files)["version"] = "1.0.0"


def two_years_old(files):
    files["facts"]["read_on"] = "2024-01-01"


def nobody_knows_it(files):
    del files["hand"]["areas"]["0067"]["options"]["HTTPX 0.29.0 (the decision until now)"]["known"]


def no_days(files):
    del files["hand"]["areas"]["0067"]["options"]["HTTPX 0.29.0 (the decision until now)"]["exit_days"]


def six_options(files):
    listed = files["hand"]["areas"]["0012"]["options"]
    for n in range(3):
        listed[f"own way {n}"] = {**listed["HttpClient (built into Dart)"], "scores": [1, 1, 1, 1, 1], "fit": 1}


def score_got_lost(files):
    files["used"]["parts"]["ST-15"]["source"]["scorecard"] = None


def never_compared(files):
    files["register"]["components"].append({**files["register"]["components"][0], "id": "ST-99", "name": "leftpad"})


@pytest.mark.parametrize(
    ("plant", "words"),
    [
        (new_choice, "ADR-0099: no needs and options"),
        (no_need, "ADR-0067: the need offline is empty"),
        (no_built_in, "ADR-0067: nothing says what we already have"),
        (two_options, "ADR-0058: fewer than 3 options"),
        (later_one_gone, "ADR-0011: fewer than 3 options"),
        (unknown_option, "ADR-0067: pycurl 7 stands in one of the two lists only"),
        (no_facts, "ADR-0067 HTTPX 0.29.0 (the decision until now): no facts of httpx (PyPI)"),
        (no_maker, "ADR-0067 HTTPX 0.29.0 (the decision until now): httpx has no publisher"),
        (other_package, "is it the right package?"),
        (not_counted, "nobody counted what httpx brings"),
        (no_way_of_calling, "ADR-0067 HTTPX 0.29.0 (the decision until now): no mark and line for its way of calling"),
        (other_fit, "ADR-0067 HTTPX 0.29.0 (the decision until now): fit is not the one of the matrix"),
        (low_score, "the risk does not name the safety score of SQLite (4.5 of 10)"),
        (one_person, "the risk does not say that one person keeps flutter_secure_storage"),
        (no_limit, "no limit for the safety score"),
        (better_one, "ADR-0067: the facts speak for HTTPX 0.29.0 (the decision until now), and nothing says why we keep ours"),
        (old_reason, "ADR-0006: the line kept for Bottle 0.13.5 is not needed any more"),
        (facts_replaced_by_a_word, "own does not do"),
        (a_word_that_says_nothing, "own does not begin with"),
        (no_answer_time, "dio has no answer_days, and nothing says why"),
        (no_points, "dio has no points"),
        (no_tests, "dio has no tests"),
        (no_keeper, "dio has no run_by"),
        (no_score_and_no_reason, "dio has no scorecard, and nothing says why"),
        (no_security_page, "dio has no security_page"),
        (facts_of_an_older_version, "the facts of dio are of 1.0.0, before the version of the option"),
        (two_years_old, "was read on 2024-01-01"),
        (nobody_knows_it, "ADR-0067 HTTPX 0.29.0 (the decision until now): known is no mark from 1 to 5"),
        (no_days, "nobody said how many days replace it"),
        (six_options, "ADR-0012: more than 5 options"),
        (score_got_lost, "http has no safety score, and its risk line"),
        (never_compared, "ST-99 leftpad: needs either an area in the matrix or a line"),
    ],
)
def test_a_planted_gap_is_found(files, plant, words):
    plant(files)
    found = tool.problems(**files)
    assert any(words in one for one in found), found


def test_a_part_that_we_use_elsewhere_is_judged_for_this_job(files):
    """Werkzeug fits its own job fully, but as a server for real work its makers forbid it."""
    listed = files["hand"]["areas"]["0058"]["options"]["Werkzeug development server"]
    own = [files["used"]["parts"]["ST-57"]]
    assert own[0]["marks"]["fit"] == 5
    assert tool.as_option(own, listed)["fit"] == 3


def test_the_decision_shows_the_facts():
    page = json.loads((ROOT / "docs/adr/0011-routing.json").read_text(encoding="utf-8"))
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
        "version": "3.1.0",
        "releases_in_24_months": 10,
        "majors": [{"version": v, "date": "2026-12-01"} for v in ("v4.0.0", "3.0.0", "2.0.0")],
    }
    told = marks.upkeep(found, marks.our_work(changes, "x"))
    assert [one["our_work"] for one in told["last_big_versions"]] == [
        "not done yet: we use 3.1.0",
        "5 hours",
        "none: it was there before we began",
    ]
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


@pytest.mark.parametrize(
    ("big", "ours", "newer"),
    [
        ("3.14", "3.13", True),
        ("r29", "28.2.13676358", True),
        ("lychee-v0.25.0", "0.24.2", True),
        ("27", "21", True),
        ("3.0.0", "3", False),
        ("0.8.0", "0.8.1", False),
    ],
)
def test_a_big_version_newer_than_ours_is_work_that_waits(big, ours, newer):
    assert marks.step_work(big, ours, {}).startswith("not done yet" if newer else "none:")


def test_the_facts_of_a_project_at_sourceforge(monkeypatch):
    now = marks.datetime(2026, 12, 31, tzinfo=marks.UTC)
    day = "2026-10-01 10:00:00"
    answers = {
        "https://sourceforge.net/rest/p/x/": {
            "status": "active",
            "developers": [{"username": "a"}],
            "external_homepage": "",
        },
        "https://sourceforge.net/rest/p/x/tickets/?limit=60": {"tickets": [{"ticket_num": n} for n in (3, 2, 1)]},
    }
    for number, made, posts in (
        (3, "2026-12-30 10:00:00", []),
        (2, day, [{"author": "a", "timestamp": "2026-10-05 10:00:00"}]),
        (1, "2024-01-01 10:00:00", []),
    ):
        ticket = {"created_date": made, "reported_by": "b", "discussion_thread": {"posts": posts}}
        answers[f"https://sourceforge.net/rest/p/x/tickets/{number}"] = {"ticket": ticket}
    monkeypatch.setattr(marks, "fetch", answers.get)
    monkeypatch.setattr(marks, "text_of", lambda _: '<a href="CHANGES"> <a href="_test"> <a href="/about">')
    found = marks.of_sourceforge("x", now)
    assert (found["answer_days"], found["questions_read"], found["run_by"]) == (4.0, 1, "one person")
    assert (found["change_list"], found["tests"], found["example"], found["security_page"]) == (
        True,
        True,
        False,
        False,
    )


def test_no_decision_names_a_helper_who_was_not_asked(files):
    """OpenCode was last asked on 2026-12-22; a later decision may not say that it was consulted."""
    for a in files["matrix"]["areas"]:
        page = json.loads((ROOT / f"docs/adr/{a['adr']}-{a['slug']}.json").read_text(encoding="utf-8"))
        asked = a.get("date", files["matrix"]["date"]) <= "2026-12-22"
        assert ("OpenCode" in page["consulted"]) == asked, a["adr"]


def test_the_fixed_tools_have_a_score_and_a_closed_service_says_what_cannot_be_proved(files):
    compared = {i for a in files["matrix"]["areas"] for i in a["component"].split(", ")}
    assert compared >= {"ST-01", "ST-02", "ST-03", "ST-04"}
    assert set(files["hand"]["not_compared"]) == {"ST-24"}
    stitch = files["hand"]["areas"]["0061"]["options"]["Stitch"]
    assert "no public code" in stitch["own"]
    assert "ST-03" not in files["used"]["parts"]


def test_the_facts_of_an_option_that_google_gives_out(monkeypatch):
    now = marks.datetime(2026, 12, 31, tzinfo=marks.UTC)
    given = {
        "page": "x",
        "newest_version": "1.9.0",
        "newest_release": "2026-12-01",
        "majors": [],
        "releases_in_24_months": 9,
    }
    seen = {"name": "a:b", "source": {}, "newest_version": None, "newest_release": None, "marks": {"rhythm": 1}}
    monkeypatch.setattr(marks, "one", lambda *_: seen)
    monkeypatch.setattr(marks, "of_google_maven", lambda *_: given)
    monkeypatch.setattr(marks, "marks", lambda row, *_: {"rhythm": row["releases_in_24_months"]})
    monkeypatch.setattr(marks, "why_empty", lambda _: {})
    part = {"registry": "Google Maven", "name": "a:b", "source": "x/y"}
    found = tool.facts_of(part, {"fit": 4, "known": 4, "exit_days": 1}, now)
    assert (found["version"], found["newest_release"], found["marks"]) == ("1.9.0", "2026-12-01", {"rhythm": 9})
